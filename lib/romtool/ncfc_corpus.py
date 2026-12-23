"""WO90351 NCFC (Nissan Calibration Fingerprint Corpus) unified index & matcher.

Provides:
1. Backward-compatible `match_axis_isolation_to_ncfc` and `load_ncfc_index`
   used by `lib/romtool/axis_isolation.py`.
2. Partitioned, source-hash-pinned `audit_ncfc_sources` and
   `build_ncfc_unified_index` over existing repository artifacts without
   collapsing denominators or admitting the EM43A 0x0C0000 mirror fixture.
3. Multi-layer `match_target_to_ncfc` matching exact payload, geometry+axis,
   value-pattern similarity, cross-ROM CFG homology, and expected-set
   accounting. Always reads target bytes/values strictly from the target ROM
   and never sets `is_target_proof=True` or `semantic_equivalence_asserted=True`.
"""

from __future__ import annotations

import csv
import gzip
import hashlib
import json
import math
import re
import struct
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from lib.romtool.nissan_template_library import load_nissan_template_library


NCFC_SCHEMA = "nissan-calibration-fingerprint-corpus/v1"
NCFC_SOURCE_AUDIT_SCHEMA = "nissan-ncfc-source-audit/v1"
NCFC_MATCH_REPORT_SCHEMA = "nissan-ncfc-match-report/v1"

# Explicit EM43A scanner-calibration isolation constants (WO90351 §2 / §8.9).
EM43A_UPREV_ROM_SHA256 = "a5df3efd5425442362184664be3daeb107d66509bd4b6a3019d0127270b361ca"
EM43A_UPREV_FID = "6CMCAZNP2"
EM43A_MIRROR_PAGE_BASE = 0x0C0000
EM43A_QUARANTINED_ROM_SHAS = frozenset({EM43A_UPREV_ROM_SHA256})
EM43A_QUARANTINED_FIDS = frozenset({EM43A_UPREV_FID, "EM43A"})

_STORAGE_SPECS: Dict[str, Tuple[str, str, int, bool]] = {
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


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _norm_addr_hex(raw: Any) -> str:
    text = str(raw or "").strip()
    if not text:
        return ""
    try:
        val = int(text, 0)
    except ValueError:
        m = re.search(r"0x[0-9A-Fa-f]+", text)
        if not m:
            return text.upper()
        val = int(m.group(0), 16)
    return f"0x{val:05X}"


def _int_or_none(raw: Any) -> Optional[int]:
    if raw is None:
        return None
    text = str(raw).strip()
    if not text:
        return None
    try:
        return int(text, 0)
    except ValueError:
        try:
            return int(float(text))
        except ValueError:
            return None


def _norm_storage_type(raw: Any) -> str:
    key = str(raw or "").strip().lower()
    spec = _STORAGE_SPECS.get(key)
    return spec[0] if spec else (key or "uint16")


def _canonical_value(value: Any) -> str:
    text = str(value).strip()
    try:
        number = Decimal(text)
    except (InvalidOperation, ValueError):
        return text.casefold()
    if not number.is_finite():
        return text.casefold()
    if number == 0:
        return "0"
    return format(number.normalize(), "f")


def _processor_family(raw: Any) -> str:
    s = re.sub(r"[^A-Z0-9]", "", str(raw or "").upper())
    for fam in ("SH7058", "SH7055", "SH7051", "SH7054"):
        if s.startswith(fam) or fam in s:
            return fam
    return ""


def _split_geom(geom: str) -> Tuple[Optional[int], Optional[int], str]:
    m = re.match(r"^\s*(\d+)\s*[xX]\s*(\d+)\s+([A-Za-z0-9_]+)\s*$", str(geom or ""))
    if not m:
        return None, None, ""
    return int(m.group(1)), int(m.group(2)), _norm_storage_type(m.group(3))


# ---------------------------------------------------------------------------
# 1. Backward-compatible Axis Isolation bridge (WO90351 + WO90344)
# ---------------------------------------------------------------------------

def match_axis_isolation_to_ncfc(
    records: Sequence[Mapping[str, Any]],
    *,
    static_axis_templates: Sequence[Mapping[str, Any]] = (),
) -> List[dict[str, Any]]:
    """Enrich Axis Isolation Records with non-promoting NCFC static-axis matches."""
    by_sha: Dict[str, List[Mapping[str, Any]]] = defaultdict(list)
    by_count: Dict[int, List[Mapping[str, Any]]] = defaultdict(list)

    for tpl in static_axis_templates or ():
        sha = str(tpl.get("payload_sha256") or "").lower()
        if sha:
            by_sha[sha].append(tpl)
        cnt = tpl.get("count")
        if cnt is not None:
            by_count[int(cnt)].append(tpl)

    enriched: List[dict[str, Any]] = []
    for rec in records:
        out = dict(rec)
        raw_vec = rec.get("raw_vector") or {}
        sha = str(raw_vec.get("payload_sha256") or "").lower()
        cnt = raw_vec.get("count")

        matches: List[dict[str, Any]] = []
        if sha and sha in by_sha:
            for tpl in by_sha[sha]:
                matches.append({
                    "template_id": tpl.get("template_id") or tpl.get("axis_name"),
                    "match_layer": "exact_payload",
                    "distinct_image_count": int(tpl.get("distinct_image_count") or 1),
                    "is_target_proof": False,
                    "semantic_equivalence_asserted": False,
                })
        elif cnt is not None and int(cnt) in by_count:
            for tpl in by_count[int(cnt)][:5]:
                matches.append({
                    "template_id": tpl.get("template_id") or tpl.get("axis_name"),
                    "match_layer": "geometry_count_only",
                    "distinct_image_count": int(tpl.get("distinct_image_count") or 1),
                    "is_target_proof": False,
                    "semantic_equivalence_asserted": False,
                })

        xrom = dict(rec.get("cross_rom_identity") or {})
        xrom["ncfc_matches"] = matches
        out["cross_rom_identity"] = xrom

        if matches:
            conf = dict(rec.get("confidence") or {})
            base_sem = float(conf.get("semantic_meaning") or 0.0)
            bonus = 0.25 if matches[0]["match_layer"] == "exact_payload" else 0.10
            conf["semantic_meaning"] = round(min(1.0, base_sem + bonus), 4)
            out["confidence"] = conf

        enriched.append(out)

    return enriched


def load_ncfc_index(index_path: Any) -> List[dict[str, Any]]:
    """Load a pinned NCFC static-axis JSON index if present."""
    path = Path(index_path)
    if not path.is_file():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, list):
        return data
    return list(data.get("static_axis_templates") or data.get("templates") or [])


# ---------------------------------------------------------------------------
# 2. EM43A Quarantine & Contamination Guard
# ---------------------------------------------------------------------------

def is_em43a_contaminated(record: Mapping[str, Any]) -> bool:
    """Return True if a donor record references the EM43A UpRev mirror fixture."""
    for key in (
        "rom_sha256",
        "source_rom_sha256",
        "decoded_rom_sha256",
        "decoded_sha256",
        "linked_decoded_rom_sha256",
        "counterpart_decoded_rom_sha256",
    ):
        val = str(record.get(key) or "").strip().lower()
        if val in EM43A_QUARANTINED_ROM_SHAS:
            return True

    for key in ("fid", "primary_fid", "rom_fid", "fid_raw", "rom_id", "linked_fid", "counterpart_fid"):
        val = str(record.get(key) or "").strip().upper()
        if val in EM43A_QUARANTINED_FIDS or "EM43A" in val:
            return True

    for key in ("source_path", "source_paths", "source_file", "rom_source_path", "linked_source_path", "counterpart_source_path"):
        val = str(record.get(key) or "").upper()
        if "EM43A" in val or "6CMCAZNP2" in val:
            return True

    addr_space = str(record.get("address_space") or "").lower()
    src_class = str(record.get("source_class") or "").lower()
    if any(tok in addr_space or tok in src_class for tok in ("uprev_mirror", "em43a_mirror", "mirror_page")):
        return True

    return False


def filter_ncfc_donor_records(records: Sequence[Mapping[str, Any]]) -> Tuple[List[dict[str, Any]], int]:
    """Filter out any EM43A/UpRev-mirror-contaminated donor records."""
    clean: List[dict[str, Any]] = []
    blocked = 0
    for rec in records:
        if is_em43a_contaminated(rec):
            blocked += 1
        else:
            clean.append(dict(rec))
    return clean, blocked


# ---------------------------------------------------------------------------
# 3. Source Partition Audit (WO90351 §§ 6, 12)
# ---------------------------------------------------------------------------

def _inspect_tsv_partition(
    path: Path,
    *,
    gzipped: bool = False,
    image_col: Optional[str] = None,
    count_rows: bool = True,
) -> dict[str, Any]:
    if not path.is_file():
        return {
            "path": str(path),
            "present": False,
            "bytes": 0,
            "sha256": None,
            "columns": [],
            "row_count": 0,
            "unique_image_count": 0,
        }
    size_bytes = path.stat().st_size
    sha = _sha256_file(path)
    cols: List[str] = []
    row_count = 0
    images: set[str] = set()
    opener = gzip.open if gzipped else open
    with opener(path, "rt", encoding="utf-8", errors="replace", newline="") as fh:
        reader = csv.reader(fh, delimiter="\t")
        cols = next(reader, [])
        if count_rows:
            img_idx = cols.index(image_col) if image_col and image_col in cols else None
            for row in reader:
                row_count += 1
                if img_idx is not None and img_idx < len(row):
                    v = row[img_idx].strip().lower()
                    if v:
                        images.add(v)
    return {
        "path": str(path),
        "present": True,
        "bytes": size_bytes,
        "sha256": sha,
        "columns": cols,
        "row_count": row_count if count_rows else None,
        "unique_image_count": len(images) if (count_rows and image_col) else None,
    }


def audit_ncfc_sources(repo_root: Path | str, *, count_rows: bool = True) -> dict[str, Any]:
    """Audit all NCFC source partitions separately without merging denominators."""
    root = Path(repo_root).resolve()
    fam_dir = root / "EVIDENCE" / "NISSAN_ROM_FAMILY_INDEX"
    tpl_dir = root / "EVIDENCE" / "NISSAN_TEMPLATE_LIBRARY_V0_1"
    tpl_manifest_path = tpl_dir / "output" / "nissan_template_library_manifest_v0_1.json"

    partitions: Dict[str, Any] = {}
    skipped: List[dict[str, Any]] = []

    # (a) Strict labelled template library
    if tpl_manifest_path.is_file():
        m_bytes = tpl_manifest_path.read_bytes()
        m_doc = json.loads(m_bytes.decode("utf-8"))
        partitions["strict_template_library"] = {
            "path": str(tpl_manifest_path),
            "present": True,
            "bytes": len(m_bytes),
            "sha256": _sha256_bytes(m_bytes),
            "schema": m_doc.get("schema"),
            "counts": dict(m_doc.get("counts") or {}),
            "denominator_note": "43 strictly labelled ROMs, 782 table families, 1,410 strict payload exemplars, 101 axis templates",
        }
    else:
        partitions["strict_template_library"] = {"path": str(tpl_manifest_path), "present": False}
        skipped.append({"partition": "strict_template_library", "reason": "manifest_missing", "path": str(tpl_manifest_path)})

    # (b) Frozen calibration snapshot (2026-12-02)
    snap_path = fam_dir / "nissan_rom_full_geometry_table_objects_calibration_snapshot_2026-12-02.tsv.gz"
    snap_manifest_path = fam_dir / "nissan_rom_full_geometry_table_objects_calibration_snapshot_2026-12-02.manifest.json"
    snap_info = _inspect_tsv_partition(snap_path, gzipped=True, image_col="rom_sha256", count_rows=count_rows)
    snap_info["denominator_note"] = "Frozen 2026-12-02 calibration-lineage denominator (155,276 rows / 541 images)"
    if snap_manifest_path.is_file():
        sm = json.loads(snap_manifest_path.read_text(encoding="utf-8"))
        snap_info["manifest_sha256"] = _sha256_file(snap_manifest_path)
        snap_info["manifest_snapshot_rows"] = (sm.get("snapshot") or {}).get("rows")
        snap_info["manifest_snapshot_unique_images"] = (sm.get("snapshot") or {}).get("unique_images")
    partitions["frozen_calibration_snapshot"] = snap_info

    # (c) Live full-geometry export + reconciliation vs historical delta audit
    live_fg_path = fam_dir / "nissan_rom_full_geometry_table_objects.tsv.gz"
    live_info = _inspect_tsv_partition(live_fg_path, gzipped=True, image_col="rom_sha256", count_rows=count_rows)
    live_info["delta_reconciliation"] = {
        "historical_source_map_pin": {"rows": 155559, "unique_images": 541, "sha256": "d1fa12f0fe05bcd25e5b8c316ad2fee464fd3b948282b8cd7633e4011ea3ceb1"},
        "delta_audit_v1_reported_profiles": 542,
        "observed_on_disk": {
            "rows": live_info["row_count"],
            "unique_images": live_info["unique_image_count"],
            "sha256": live_info["sha256"],
        },
        "note": "Kept separate from frozen calibration snapshot; never collapsed with snapshot or template-library denominators.",
    }
    partitions["live_full_geometry_export"] = live_info

    # (d) XML payload crosswalk (prefer .tsv.gz, fallback to .tsv)
    xw_gz = fam_dir / "nissan_xml_table_payload_crosswalk.tsv.gz"
    xw_tsv = fam_dir / "nissan_xml_table_payload_crosswalk.tsv"
    fam_manifest_path = fam_dir / "nissan_rom_family_index_manifest.json"
    xw_manifest_pin: Dict[str, Any] = {}
    if fam_manifest_path.is_file():
        try:
            fam_manifest = json.loads(fam_manifest_path.read_text(encoding="utf-8"))
            fam_summary = fam_manifest.get("summary") or {}
            xw_export = fam_summary.get("xml_table_payload_crosswalk_export") or {}
            if xw_export or fam_summary.get("xml_table_payload_crosswalk_rows"):
                xw_manifest_pin = {
                    "rows": fam_summary.get("xml_table_payload_crosswalk_rows"),
                    "bytes": xw_export.get("bytes"),
                    "sha256": xw_export.get("sha256"),
                }
        except Exception:
            xw_manifest_pin = {}

    if xw_gz.is_file():
        xw_info = _inspect_tsv_partition(xw_gz, gzipped=True, image_col="linked_decoded_rom_sha256", count_rows=count_rows)
        xw_info["source_variant"] = "full_gz"
        if xw_manifest_pin:
            xw_info["manifest_pin"] = xw_manifest_pin
    elif xw_tsv.is_file():
        xw_info = _inspect_tsv_partition(xw_tsv, gzipped=False, image_col="counterpart_decoded_rom_sha256", count_rows=count_rows)
        xw_info["source_variant"] = "subset_tsv"
        if xw_manifest_pin:
            xw_info["manifest_pin"] = xw_manifest_pin
        exp_rows = xw_manifest_pin.get("rows") or 455481
        xw_info["denominator_note"] = (
            f"Full nissan_xml_table_payload_crosswalk.tsv.gz ({exp_rows:,} rows pinned on main) is absent from this "
            "workspace snapshot; using checked-in 7,926-row nissan_xml_table_payload_crosswalk.tsv subset partition."
        )
        skipped.append({
            "partition": "xml_payload_crosswalk_full_gz",
            "reason": "absent_in_workspace_snapshot",
            "path": str(xw_gz),
            "fallback": str(xw_tsv),
            "manifest_pin": xw_manifest_pin or None,
        })
    else:
        xw_info = {"path": str(xw_tsv), "present": False}
        skipped.append({"partition": "xml_payload_crosswalk", "reason": "absent_in_workspace", "path": str(xw_tsv)})
    partitions["xml_payload_crosswalk"] = xw_info

    # (e) ROM image index
    img_idx_path = fam_dir / "nissan_rom_image_index.tsv"
    img_info = _inspect_tsv_partition(img_idx_path, gzipped=False, image_col="decoded_rom_sha256", count_rows=count_rows)
    img_info["denominator_note"] = "Distinguishes SUMMARY_ONLY records from full-geometry structural profiles."
    partitions["rom_image_index"] = img_info

    # (f) MR18/MR20 cross-ROM linked CFG context
    cfg_path = root / "EVIDENCE" / "MR18_MR20_V22_LINKED_CFG_CONTEXT_V1.tsv"
    cfg_info = _inspect_tsv_partition(cfg_path, gzipped=False, image_col="decoded_sha256", count_rows=count_rows)
    partitions["mr18_mr20_linked_cfg"] = cfg_info

    # (g) EL19A corpus leads scanner join
    leads_path = root / "EVIDENCE" / "EL19A_CORPUS_LEADS_SCANNER_JOIN_V2.tsv"
    leads_info = _inspect_tsv_partition(leads_path, gzipped=False, image_col=None, count_rows=count_rows)
    partitions["el19a_corpus_leads_join"] = leads_info

    # (h) EL19A expected-positive benchmark package (VERSA f501.bin / FID 8CMCKRN5;
    #     note legacy "EL91A" references in WO90358 were a typo for EL19A)
    versa_path = root / "VERSA f501.bin"
    v22_path = root / "CALIBRATIONS" / "EL19A_SH7058_tunable_v22.xml"
    axis_ref_path = root / "EVIDENCE" / "EL19A_F501_AXIS_POSITIVE_REFERENCE_V1.jsonl"
    v22_inv_path = root / "EVIDENCE" / "EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv"
    partitions["el19a_expected_positive_benchmark"] = {
        "present": versa_path.is_file() and v22_path.is_file(),
        "target_fid": "8CMCKRN5",
        "typo_note": "Clarified that legacy 'EL91A' text in WO90358 refers to existing EL19A (VERSA f501.bin).",
        "rom_path": str(versa_path),
        "rom_sha256": _sha256_file(versa_path) if versa_path.is_file() else None,
        "v22_xml_path": str(v22_path),
        "v22_xml_sha256": _sha256_file(v22_path) if v22_path.is_file() else None,
        "axis_positive_reference_present": axis_ref_path.is_file(),
        "v22_inventory_present": v22_inv_path.is_file(),
    }

    skipped.append({
        "partition": "EM43A_uprev_mirror_fixture",
        "reason": "QUARANTINED_FIXTURE_ONLY_NEVER_SEEDS_NCFC",
        "quarantined_fids": sorted(EM43A_QUARANTINED_FIDS),
        "quarantined_rom_shas": sorted(EM43A_QUARANTINED_ROM_SHAS),
    })

    return {
        "schema": NCFC_SOURCE_AUDIT_SCHEMA,
        "repo_root": str(root),
        "partitions": partitions,
        "skipped_or_deferred_sources": skipped,
        "em43a_quarantine_rule": {
            "enforced": True,
            "mirror_page_base": f"0x{EM43A_MIRROR_PAGE_BASE:06X}",
            "quarantined_rom_shas": sorted(EM43A_QUARANTINED_ROM_SHAS),
            "quarantined_fids": sorted(EM43A_QUARANTINED_FIDS),
        },
        "denominators_collapsed": False,
    }


# ---------------------------------------------------------------------------
# 4. Target-Only Value Decoding & Pattern Fingerprinting
# ---------------------------------------------------------------------------

def _normalize_curve_16(values: Sequence[int]) -> Optional[List[int]]:
    if not values or len(values) < 4:
        return None
    lo, hi = min(values), max(values)
    if lo == hi:
        return None
    span = float(hi - lo)
    n = len(values)
    out: List[int] = []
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


def compute_value_pattern_fingerprint(values: Sequence[int]) -> dict[str, Any]:
    """Summarize raw decoded cell values without modifying or transferring donor semantics."""
    if not values:
        return {
            "count": 0,
            "min": None,
            "max": None,
            "distinct_count": 0,
            "monotonicity": "empty",
            "curve_16": None,
            "is_constant_or_sentinel": True,
            "plateau_ratio": 1.0,
        }
    n = len(values)
    lo, hi = min(values), max(values)
    distinct = len(set(values))
    plateaus = sum(1 for a, b in zip(values, values[1:]) if a == b)
    plateau_ratio = round(plateaus / max(1, n - 1), 4)
    sentinel_vals = {0x00, 0xFF, 0xFFFF, 0x7FFF}
    is_const_or_sentinel = distinct <= 1 or (distinct == 2 and set(values).issubset(sentinel_vals))
    return {
        "count": n,
        "min": int(lo),
        "max": int(hi),
        "distinct_count": distinct,
        "monotonicity": _monotonicity(values),
        "curve_16": _normalize_curve_16(values),
        "is_constant_or_sentinel": is_const_or_sentinel,
        "plateau_ratio": plateau_ratio,
    }


def decode_target_bytes(
    rom_bytes: bytes,
    address: int,
    dim1: int,
    dim2: int,
    element_type: str,
) -> Optional[dict[str, Any]]:
    """Decode target cell bytes strictly from `rom_bytes` (never donor payloads)."""
    norm_t = _norm_storage_type(element_type)
    spec = _STORAGE_SPECS.get(norm_t)
    if spec is None or address < 0 or dim1 <= 0 or dim2 <= 0:
        return None
    _, fmt_ch, width, signed = spec
    count = dim1 * dim2
    byte_length = count * width
    end = address + byte_length
    if end > len(rom_bytes):
        return None
    raw = rom_bytes[address:end]
    values = list(struct.unpack(f">{count}{fmt_ch[1]}", raw))
    return {
        "address": address,
        "address_hex": f"0x{address:05X}",
        "end_exclusive": end,
        "byte_length": byte_length,
        "element_type": norm_t,
        "width_bytes": width,
        "signed": signed,
        "dim1": dim1,
        "dim2": dim2,
        "payload_sha256": _sha256_bytes(raw),
        "values": values,
        "value_pattern": compute_value_pattern_fingerprint(values),
    }


# ---------------------------------------------------------------------------
# 5. Unified NCFC Index Builder (WO90351)
# ---------------------------------------------------------------------------

def build_ncfc_unified_index(
    repo_root: Path | str,
    *,
    count_rows: bool = True,
    load_full_geometry: bool = True,
    kb: Optional[Mapping[str, Any]] = None,
    extra_donor_motifs: Sequence[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    """Build the unified, partitioned NCFC v1 index over existing repository artifacts."""
    root = Path(repo_root).resolve()
    audit = audit_ncfc_sources(root, count_rows=count_rows)
    em43a_blocked_rows = 0

    # --- Partition A: strict labelled template library ---
    tpl_dir = root / "EVIDENCE" / "NISSAN_TEMPLATE_LIBRARY_V0_1"
    tpl_by_payload: Dict[str, List[dict[str, Any]]] = defaultdict(list)
    tpl_by_geometry: Dict[str, List[dict[str, Any]]] = defaultdict(list)
    expected_families_by_cohort: Dict[str, set[str]] = defaultdict(set)
    axis_templates_clean: List[dict[str, Any]] = []
    family_profiles: Dict[str, dict[str, Any]] = {}

    if (tpl_dir / "output" / "nissan_template_library_manifest_v0_1.json").is_file():
        tpl_lib = load_nissan_template_library(tpl_dir)
        family_profiles = dict(tpl_lib.get("family_profiles") or {})
        raw_exemplars = list(tpl_lib.get("payload_exemplars") or [])
        clean_exemplars, blocked = filter_ncfc_donor_records(raw_exemplars)
        em43a_blocked_rows += blocked

        # Group by (table_name, payload_sha256, dim1, dim2, element_type) keeping distinct ROM SHAs
        grouped_ex: Dict[Tuple[str, str, int, int, str], dict[str, Any]] = {}
        geom_seen: Dict[Tuple[str, str, int, int, str], dict[str, Any]] = {}
        for ex in clean_exemplars:
            proc = str(ex.get("processor_profile") or "")
            tname = str(ex.get("table_name") or "")
            rsha = str(ex.get("source_rom_sha256") or "").lower()
            psha = str(ex.get("payload_sha256") or "").lower()
            d1 = int(ex.get("dim1") or 0)
            d2 = int(ex.get("dim2") or 0)
            et = _norm_storage_type(ex.get("element_type"))
            if proc and tname:
                expected_families_by_cohort[proc].add(tname)

            pkey = (tname, psha, d1, d2, et)
            if pkey not in grouped_ex:
                grouped_ex[pkey] = {
                    "table_name": tname,
                    "table_category": ex.get("table_category") or "",
                    "table_type": ex.get("table_type") or "",
                    "payload_sha256": psha,
                    "dim1": d1,
                    "dim2": d2,
                    "element_type": et,
                    "processor_profiles": set(),
                    "source_rom_shas": set(),
                    "source_fids": set(),
                    "evidence_tiers": set(),
                    "scaling_units": ex.get("scaling_units") or "",
                    "scaling_expression": ex.get("scaling_expression") or "",
                }
            if proc:
                grouped_ex[pkey]["processor_profiles"].add(proc)
            if rsha:
                grouped_ex[pkey]["source_rom_shas"].add(rsha)
            if ex.get("rom_fid"):
                grouped_ex[pkey]["source_fids"].add(str(ex["rom_fid"]))
            if ex.get("evidence_tier"):
                grouped_ex[pkey]["evidence_tiers"].add(str(ex["evidence_tier"]))

            gkey = (proc, tname, d1, d2, et)
            if gkey not in geom_seen:
                geom_seen[gkey] = {
                    "table_name": tname,
                    "table_category": ex.get("table_category") or "",
                    "processor_profile": proc,
                    "dim1": d1,
                    "dim2": d2,
                    "element_type": et,
                    "source_rom_shas": set(),
                }
            if rsha:
                geom_seen[gkey]["source_rom_shas"].add(rsha)

        for entry in grouped_ex.values():
            psha = entry["payload_sha256"]
            tpl_by_payload[psha].append({
                "table_name": entry["table_name"],
                "table_category": entry["table_category"],
                "table_type": entry["table_type"],
                "payload_sha256": psha,
                "dim1": entry["dim1"],
                "dim2": entry["dim2"],
                "element_type": entry["element_type"],
                "processor_profiles": sorted(entry["processor_profiles"]),
                "source_rom_shas": sorted(entry["source_rom_shas"]),
                "distinct_image_count": len(entry["source_rom_shas"]),
                "source_fids": sorted(entry["source_fids"])[:10],
                "evidence_tiers": sorted(entry["evidence_tiers"]),
                "is_target_proof": False,
                "semantic_equivalence_asserted": False,
            })

        for entry in geom_seen.values():
            gstr = f"{entry['dim1']}x{entry['dim2']}:{entry['element_type']}"
            tpl_by_geometry[gstr].append({
                "table_name": entry["table_name"],
                "table_category": entry["table_category"],
                "processor_profile": entry["processor_profile"],
                "distinct_image_count": len(entry["source_rom_shas"]),
                "source_rom_shas": sorted(entry["source_rom_shas"]),
            })

        for ax in tpl_lib.get("axis_templates") or []:
            axis_templates_clean.append({
                "axis_template_id": ax.get("axis_template_id") or ax.get("template_id"),
                "axis_name": ax.get("axis_name") or "",
                "count": int(ax.get("count") or len(ax.get("canonical_values") or [])),
                "canonical_values": list(ax.get("canonical_values") or []),
                "values": list(ax.get("values") or []),
                "distinct_image_count": int(ax.get("distinct_image_count") or 1),
                "payload_sha256": str(ax.get("payload_sha256") or "").lower(),
            })

    # --- Partition B: Live full-geometry corpus ---
    fg_by_payload: Dict[str, dict[str, Any]] = {}
    fg_geom_counts: Dict[str, int] = defaultdict(int)
    fg_path = root / "EVIDENCE" / "NISSAN_ROM_FAMILY_INDEX" / "nissan_rom_full_geometry_table_objects.tsv.gz"
    if load_full_geometry and fg_path.is_file():
        temp_fg: Dict[str, dict[str, Any]] = {}
        with gzip.open(fg_path, "rt", encoding="utf-8", errors="replace", newline="") as fh:
            for row in csv.DictReader(fh, delimiter="\t"):
                if is_em43a_contaminated(row):
                    em43a_blocked_rows += 1
                    continue
                psha = str(row.get("payload_sha256") or "").strip().lower()
                rsha = str(row.get("rom_sha256") or "").strip().lower()
                d1 = _int_or_none(row.get("dim1")) or 0
                d2 = _int_or_none(row.get("dim2")) or 0
                et = _norm_storage_type(row.get("element_type"))
                if d1 > 0 and d2 > 0:
                    fg_geom_counts[f"{d1}x{d2}:{et}"] += 1
                if not psha:
                    continue
                bucket = temp_fg.get(psha)
                if bucket is None:
                    bucket = {
                        "payload_sha256": psha,
                        "dim1": d1,
                        "dim2": d2,
                        "element_type": et,
                        "table_kinds": set(),
                        "cpus": set(),
                        "fids": set(),
                        "rom_shas": set(),
                        "component_ids": set(),
                    }
                    temp_fg[psha] = bucket
                if rsha:
                    bucket["rom_shas"].add(rsha)
                tk = str(row.get("table_kind") or "").strip()
                if tk:
                    bucket["table_kinds"].add(tk)
                proc = _processor_family(row.get("cpu"))
                if proc:
                    bucket["cpus"].add(proc)
                fid = str(row.get("primary_fid") or "").strip()
                if fid and len(bucket["fids"]) < 12:
                    bucket["fids"].add(fid)
                cid = str(row.get("candidate_component_id") or "").strip()
                if cid and len(bucket["component_ids"]) < 5:
                    bucket["component_ids"].add(cid)
        for psha, b in temp_fg.items():
            fg_by_payload[psha] = {
                "dim1": b["dim1"],
                "dim2": b["dim2"],
                "element_type": b["element_type"],
                "distinct_image_count": len(b["rom_shas"]),
                "rom_shas": sorted(b["rom_shas"]),
                "table_kinds": sorted(b["table_kinds"]),
                "cpus": sorted(b["cpus"]),
                "fids_sample": sorted(b["fids"]),
                "component_ids": sorted(b["component_ids"]),
            }

    # --- Partition C: XML payload crosswalk (prefer .tsv.gz, fallback to .tsv) ---
    xw_by_payload: Dict[str, List[dict[str, Any]]] = defaultdict(list)
    xw_by_addr: Dict[str, List[dict[str, Any]]] = defaultdict(list)
    xw_gz_path = root / "EVIDENCE" / "NISSAN_ROM_FAMILY_INDEX" / "nissan_xml_table_payload_crosswalk.tsv.gz"
    xw_tsv_path = root / "EVIDENCE" / "NISSAN_ROM_FAMILY_INDEX" / "nissan_xml_table_payload_crosswalk.tsv"
    xw_active_path = xw_gz_path if xw_gz_path.is_file() else (xw_tsv_path if xw_tsv_path.is_file() else None)
    if xw_active_path is not None:
        xw_opener = gzip.open if xw_active_path.suffix == ".gz" else open
        xw_payload_dedup: Dict[Tuple[str, str, str, Optional[int], Optional[int], str, str, str], dict[str, Any]] = {}
        xw_addr_dedup: Dict[Tuple[str, str, Optional[int], Optional[int], str, str, str], dict[str, Any]] = {}
        with xw_opener(xw_active_path, "rt", encoding="utf-8", errors="replace", newline="") as fh:
            for row in csv.DictReader(fh, delimiter="\t"):
                if is_em43a_contaminated(row):
                    em43a_blocked_rows += 1
                    continue
                tname = row.get("table_name") or ""
                saddr = _norm_addr_hex(row.get("storageaddress_hex"))
                d1 = _int_or_none(row.get("sizex"))
                d2 = _int_or_none(row.get("sizey"))
                et = _norm_storage_type(row.get("element_type"))
                ilink = row.get("identity_link_status") or ""
                crole = row.get("counterpart_target_role") or ""
                linked_sha = str(row.get("linked_decoded_rom_sha256") or "").strip().lower()
                cpart_sha = str(row.get("counterpart_decoded_rom_sha256") or "").strip().lower()
                base_fields = {
                    "crosswalk_id": row.get("crosswalk_id") or "",
                    "table_name": tname,
                    "table_category": row.get("table_category") or "",
                    "table_type": row.get("table_type") or "",
                    "xml_doc_id": row.get("xml_doc_id") or "",
                    "storageaddress_hex": saddr,
                    "dim1": d1,
                    "dim2": d2,
                    "element_type": et,
                    "identity_link_status": ilink,
                    "counterpart_target_role": crole,
                    "is_target_proof": False,
                }
                for pcol in ("payload_sha256", "counterpart_payload_sha256"):
                    ps = str(row.get(pcol) or "").strip().lower()
                    if not ps:
                        continue
                    pkey = (ps, tname, saddr, d1, d2, et, ilink, crole)
                    bucket = xw_payload_dedup.get(pkey)
                    if bucket is None:
                        bucket = {
                            **base_fields,
                            "observation_count": 0,
                            "_linked_shas": set(),
                        }
                        xw_payload_dedup[pkey] = bucket
                        xw_by_payload[ps].append(bucket)
                    bucket["observation_count"] += 1
                    if linked_sha:
                        bucket["_linked_shas"].add(linked_sha)
                    if cpart_sha:
                        bucket["_linked_shas"].add(cpart_sha)
                if saddr:
                    akey = (saddr, tname, d1, d2, et, ilink, crole)
                    abucket = xw_addr_dedup.get(akey)
                    if abucket is None:
                        abucket = {
                            **base_fields,
                            "observation_count": 0,
                            "_linked_shas": set(),
                        }
                        xw_addr_dedup[akey] = abucket
                        xw_by_addr[saddr].append(abucket)
                    abucket["observation_count"] += 1
                    if linked_sha:
                        abucket["_linked_shas"].add(linked_sha)
                    if cpart_sha:
                        abucket["_linked_shas"].add(cpart_sha)
        for bucket in xw_payload_dedup.values():
            bucket["linked_rom_shas"] = sorted(bucket.pop("_linked_shas"))[:25]
        for abucket in xw_addr_dedup.values():
            abucket["linked_rom_shas"] = sorted(abucket.pop("_linked_shas"))[:25]

    # --- Partition D: MR18/MR20 cross-ROM linked CFG context ---
    cfg_by_addr: Dict[str, List[dict[str, Any]]] = defaultdict(list)
    cfg_path = root / "EVIDENCE" / "MR18_MR20_V22_LINKED_CFG_CONTEXT_V1.tsv"
    if cfg_path.is_file():
        with cfg_path.open("r", encoding="utf-8", errors="replace", newline="") as fh:
            for row in csv.DictReader(fh, delimiter="\t"):
                if is_em43a_contaminated(row):
                    em43a_blocked_rows += 1
                    continue
                addrs = {_norm_addr_hex(row.get("table_addr"))}
                for ma in str(row.get("matched_el19a_v22_addrs") or "").split(";"):
                    na = _norm_addr_hex(ma)
                    if na:
                        addrs.add(na)
                addrs.discard("")
                d1, d2, et = _split_geom(row.get("geom") or "")
                cfg_entry = {
                    "rom_id": row.get("rom_id") or "",
                    "cohort": row.get("cohort") or "",
                    "cpu_tag": row.get("cpu_tag") or "",
                    "decoded_sha256": str(row.get("decoded_sha256") or "").lower(),
                    "call_pc": row.get("call_pc") or "",
                    "cfg_function_start": row.get("cfg_function_start") or "",
                    "kind": row.get("kind") or "",
                    "dim1": d1,
                    "dim2": d2,
                    "element_type": et,
                    "matched_el19a_v22_names": row.get("matched_el19a_v22_names") or "",
                }
                for a in addrs:
                    cfg_by_addr[a].append(cfg_entry)

    # --- Partition E: EL19A corpus leads scanner join ---
    leads_by_addr: Dict[str, dict[str, Any]] = {}
    leads_by_payload: Dict[str, List[dict[str, Any]]] = defaultdict(list)
    leads_path = root / "EVIDENCE" / "EL19A_CORPUS_LEADS_SCANNER_JOIN_V2.tsv"
    if leads_path.is_file():
        with leads_path.open("r", encoding="utf-8", errors="replace", newline="") as fh:
            for row in csv.DictReader(fh, delimiter="\t"):
                addr = _norm_addr_hex(row.get("addr"))
                psha = str(row.get("payload_sha256") or "").strip().lower()
                lead = {
                    "addr": addr,
                    "role": row.get("role") or "",
                    "lock_tier": row.get("lock_tier") or "",
                    "ext_541_fid_count": _int_or_none(row.get("ext_541_fid_count")) or 0,
                    "sh7058_fid_count": _int_or_none(row.get("sh7058_fid_count")) or 0,
                    "sh7055_fid_count": _int_or_none(row.get("sh7055_fid_count")) or 0,
                    "sample_sh7058_fids": row.get("sample_sh7058_fids") or "",
                    "external_xml_names": row.get("external_xml_names") or "",
                    "juke_1tv1b_exact": row.get("juke_1tv1b_exact") or "",
                    "v6_or_cf48d_or_m4r": row.get("v6_or_cf48d_or_m4r") or "",
                    "v22_name": row.get("v22_name") or "",
                    "payload_sha256": psha,
                    "join_status": row.get("join_status") or "",
                }
                if addr:
                    leads_by_addr[addr] = lead
                if psha:
                    leads_by_payload[psha].append(lead)

    # --- Optional caller/extra donor value-pattern motifs + KB curve_norm16 motifs ---
    kb_motifs: List[dict[str, Any]] = []
    if kb is not None:
        for t in kb.get("tables") or ():
            if t.get("excluded_juke") or t.get("quarantined_m4r") or t.get("authority") in (None, "", "raw_unresolved", "excluded_juke"):
                continue
            curve = t.get("curve_norm16") or t.get("curve_16")
            if not curve:
                continue
            rsha = str(t.get("source_rom_sha256") or t.get("rom_sha256") or "").lower()
            kb_motifs.append({
                "table_name": str(t.get("name") or ""),
                "processor_profile": _processor_family(t.get("processor_profile") or t.get("cpu") or ""),
                "aspiration_class": str(t.get("aspiration_class") or "na").lower(),
                "dim1": int(t.get("dim1") or t.get("dim_x") or 0),
                "dim2": int(t.get("dim2") or t.get("dim_y") or 1),
                "element_type": _norm_storage_type(t.get("element_type") or t.get("storagetype")),
                "payload_sha256": str(t.get("payload_sha256") or "").lower(),
                "source_rom_sha256": rsha,
                "fid": str(t.get("fid") or ""),
                "source_path": str(t.get("source_path") or ""),
                "source_id": str(t.get("source_id") or ""),
                "curve_16": [int(x) for x in curve],
            })

    clean_motifs, blocked_m = filter_ncfc_donor_records(list(extra_donor_motifs) + kb_motifs)
    em43a_blocked_rows += blocked_m
    motif_map: Dict[Tuple[str, str, int, int, str], dict[str, Any]] = {}
    for m in clean_motifs:
        curve = m.get("curve_16")
        if curve is None and m.get("values"):
            curve = _normalize_curve_16(list(m["values"]))
        if curve is None:
            continue
        mkey = (
            str(m.get("table_name") or ""),
            str(m.get("payload_sha256") or "").lower(),
            int(m.get("dim1") or 0),
            int(m.get("dim2") or 0),
            _norm_storage_type(m.get("element_type")),
        )
        rsha = str(m.get("source_rom_sha256") or "").lower()
        asp = str(m.get("aspiration_class") or "na").lower()
        existing_m = motif_map.get(mkey)
        if existing_m is None:
            motif_map[mkey] = {
                "table_name": mkey[0],
                "processor_profile": str(m.get("processor_profile") or ""),
                "aspiration_class": asp,
                "dim1": mkey[2],
                "dim2": mkey[3],
                "element_type": mkey[4],
                "payload_sha256": mkey[1],
                "source_rom_shas": sorted({rsha} if rsha else set()),
                "source_rom_sha256": rsha,
                "curve_16": [int(x) for x in curve],
            }
        else:
            shas = set(existing_m.get("source_rom_shas") or ())
            if rsha:
                shas.add(rsha)
            existing_m["source_rom_shas"] = sorted(shas)
            if not existing_m["source_rom_sha256"] and rsha:
                existing_m["source_rom_sha256"] = rsha
    donor_motifs: List[dict[str, Any]] = [motif_map[k] for k in sorted(motif_map)]

    part_hashes = {
        k: v.get("sha256")
        for k, v in audit["partitions"].items()
        if isinstance(v, dict) and v.get("sha256")
    }
    det_id = _sha256_bytes(json.dumps(part_hashes, sort_keys=True).encode("utf-8"))[:16]

    return {
        "schema": NCFC_SCHEMA,
        "deterministic_id": det_id,
        "source_audit": audit,
        "em43a_quarantine": {
            "enforced": True,
            "em43a_contamination_blocked": True,
            "blocked_row_count": em43a_blocked_rows,
            "quarantined_fids": sorted(EM43A_QUARANTINED_FIDS),
            "quarantined_rom_shas": sorted(EM43A_QUARANTINED_ROM_SHAS),
        },
        "partitions": {
            "template_library": {
                "by_payload_sha": dict(tpl_by_payload),
                "by_geometry": dict(tpl_by_geometry),
                "expected_families_by_cohort": {k: sorted(v) for k, v in expected_families_by_cohort.items()},
                "axis_templates": axis_templates_clean,
                "family_profile_count": len(family_profiles),
            },
            "full_geometry": {
                "by_payload_sha": fg_by_payload,
                "geometry_observation_counts": dict(fg_geom_counts),
            },
            "xml_crosswalk": {
                "by_payload_sha": dict(xw_by_payload),
                "by_addr": dict(xw_by_addr),
            },
            "mr18_mr20_cfg": {
                "by_addr": dict(cfg_by_addr),
            },
            "el19a_leads": {
                "by_addr": leads_by_addr,
                "by_payload_sha": dict(leads_by_payload),
            },
            "donor_value_motifs": donor_motifs,
        },
    }


# ---------------------------------------------------------------------------
# 6. Multi-Layer Target Matcher & Expected-Set Accounting (WO90351 §§ 3, 4, 5, 7)
# ---------------------------------------------------------------------------

def build_ncfc_target_candidates_from_catalogue(
    catalogue: Mapping[str, Any],
    *,
    include_scalars: bool = True,
) -> List[dict[str, Any]]:
    """Normalize auto_define_rom scanner/catalogue objects into NCFC matcher inputs."""
    candidates: List[dict[str, Any]] = []
    seen: set[Tuple[str, str, int, int, str]] = set()

    for cand in catalogue.get("candidates") or ():
        addr_hex = _norm_addr_hex(cand.get("base_hex") or cand.get("base"))
        addr_int = _int_or_none(cand.get("base") if cand.get("base") is not None else addr_hex)
        addr_space = str(cand.get("address_space") or "file_offset")
        variants = list(cand.get("geometry_variants") or ())
        if not variants and (cand.get("dim1") or cand.get("element_type")):
            variants = [cand]
        for v in variants:
            d1 = _int_or_none(v.get("dim1") or cand.get("dim1")) or 0
            d2 = _int_or_none(v.get("dim2") or cand.get("dim2")) or 1
            et = _norm_storage_type(v.get("element_type") or cand.get("element_type"))
            if d1 <= 0 or d2 <= 0 or not addr_hex:
                continue
            key = ("ROOT", addr_hex, d1, d2, et)
            if key in seen:
                continue
            seen.add(key)
            candidates.append({
                "record_id": str(cand.get("candidate_id") or addr_hex),
                "role": "ROOT",
                "address": addr_int if addr_int is not None else addr_hex,
                "address_hex": addr_hex,
                "address_space": addr_space,
                "dim1": d1,
                "dim2": d2,
                "element_type": et,
                "is_axis": False,
            })

    for ax in catalogue.get("axes") or ():
        addr_hex = _norm_addr_hex(ax.get("address_hex") or ax.get("address"))
        addr_int = _int_or_none(ax.get("address") if ax.get("address") is not None else addr_hex)
        d1 = _int_or_none(ax.get("count") or ax.get("dim1")) or 0
        et = _norm_storage_type(ax.get("axis_type") or ax.get("storage_type") or ax.get("element_type"))
        if d1 <= 0 or not addr_hex:
            continue
        key = ("AXIS", addr_hex, d1, 1, et)
        if key in seen:
            continue
        seen.add(key)
        candidates.append({
            "record_id": str(ax.get("axis_id") or addr_hex),
            "role": "AXIS",
            "address": addr_int if addr_int is not None else addr_hex,
            "address_hex": addr_hex,
            "address_space": str(ax.get("address_space") or "file_offset"),
            "dim1": d1,
            "dim2": 1,
            "element_type": et,
            "is_axis": True,
        })

    if include_scalars:
        for sc in catalogue.get("scalar_candidates") or ():
            addr_hex = _norm_addr_hex(sc.get("address_hex") or sc.get("address"))
            addr_int = _int_or_none(sc.get("address") if sc.get("address") is not None else addr_hex)
            et = _norm_storage_type(sc.get("inferred_storage") or sc.get("element_type") or "uint16")
            if not addr_hex:
                continue
            key = ("SCALAR", addr_hex, 1, 1, et)
            if key in seen:
                continue
            seen.add(key)
            candidates.append({
                "record_id": f"scalar:{addr_hex}",
                "role": "SCALAR",
                "address": addr_int if addr_int is not None else addr_hex,
                "address_hex": addr_hex,
                "address_space": str(sc.get("address_space") or "file_offset"),
                "dim1": 1,
                "dim2": 1,
                "element_type": et,
                "is_axis": False,
            })

    return candidates


def match_target_to_ncfc(
    index: Mapping[str, Any],
    target_candidates: Sequence[Mapping[str, Any]],
    *,
    rom_bytes: Optional[bytes] = None,
    target_rom_sha256: Optional[str] = None,
    target_processor: str = "SH7058",
    target_fid: Optional[str] = None,
    target_aspiration: str = "na",
) -> dict[str, Any]:
    """Match target candidates against all NCFC partitions without donor leakage.

    Target cell values and payload SHA-256 are always read strictly from `rom_bytes`.
    Target ROM SHA-256 is excluded from all donor image counts so self-hits never
    inflate prevalence. Always sets `is_target_proof=False`,
    `semantic_equivalence_asserted=False`, and `transfer_applied=False`.
    """
    t_sha = (target_rom_sha256 or (_sha256_bytes(rom_bytes) if rom_bytes is not None else "")).lower()
    proc = _processor_family(target_processor) or "SH7058"
    asp = str(target_aspiration or "na").lower()

    parts = index.get("partitions") or {}
    tpl_part = parts.get("template_library") or {}
    fg_part = parts.get("full_geometry") or {}
    xw_part = parts.get("xml_crosswalk") or {}
    cfg_part = parts.get("mr18_mr20_cfg") or {}
    leads_part = parts.get("el19a_leads") or {}
    motifs = list(parts.get("donor_value_motifs") or ())

    tpl_by_payload = tpl_part.get("by_payload_sha") or {}
    tpl_by_geom = tpl_part.get("by_geometry") or {}
    fg_by_payload = fg_part.get("by_payload_sha") or {}
    fg_geom_counts = fg_part.get("geometry_observation_counts") or {}
    xw_by_payload = xw_part.get("by_payload_sha") or {}
    xw_by_addr = xw_part.get("by_addr") or {}
    cfg_by_addr = cfg_part.get("by_addr") or {}
    leads_by_addr = leads_part.get("by_addr") or {}
    axis_templates = list(tpl_part.get("axis_templates") or ())

    # Index axis templates by payload SHA and canonical string tuple for fast lookup
    axis_by_canon: Dict[Tuple[str, ...], List[dict[str, Any]]] = defaultdict(list)
    axis_by_sha: Dict[str, List[dict[str, Any]]] = defaultdict(list)
    for ax in axis_templates:
        canon = tuple(ax.get("canonical_values") or ())
        if canon:
            axis_by_canon[canon].append(ax)
        asha = str(ax.get("payload_sha256") or "").lower()
        if asha:
            axis_by_sha[asha].append(ax)

    motifs_by_geom: Dict[Tuple[int, int, str], List[dict[str, Any]]] = defaultdict(list)
    for m in motifs:
        shas = [str(s).lower() for s in (m.get("source_rom_shas") or ()) if s]
        if not shas and m.get("source_rom_sha256"):
            shas = [str(m["source_rom_sha256"]).lower()]
        if t_sha and shas and all(s == t_sha for s in shas):
            continue
        m_proc = str(m.get("processor_profile") or "")
        if m_proc and m_proc != proc:
            continue
        if asp != "fi" and str(m.get("aspiration_class") or "na").lower() == "fi":
            continue
        motifs_by_geom[(int(m.get("dim1") or 0), int(m.get("dim2") or 0), _norm_storage_type(m.get("element_type")))].append(m)

    results: List[dict[str, Any]] = []
    exact_hit_families: set[str] = set()
    near_match_families: set[str] = set()
    cfg_corroborated_families: set[str] = set()
    layer_counts: Dict[str, int] = defaultdict(int)
    conflict_count = 0

    for cand in target_candidates:
        addr_hex = _norm_addr_hex(cand.get("address_hex") or cand.get("address"))
        addr_int = _int_or_none(cand.get("address") if cand.get("address") is not None else addr_hex)
        addr_space = str(cand.get("address_space") or "file_offset")
        role = str(cand.get("role") or cand.get("object_type") or "ROOT").upper()
        d1 = _int_or_none(cand.get("dim1") or cand.get("sizex")) or 0
        d2 = _int_or_none(cand.get("dim2") or cand.get("sizey")) or 1
        et = _norm_storage_type(cand.get("element_type") or cand.get("storage_type"))

        # Read strictly from target ROM when bounds allow; otherwise fall back to candidate metadata only
        decoded = None
        if rom_bytes is not None and addr_int is not None and addr_space in ("file_offset", "rom_ea", "rom_offset") and d1 > 0 and d2 > 0:
            decoded = decode_target_bytes(rom_bytes, addr_int, d1, d2, et)

        target_psha = (
            decoded["payload_sha256"]
            if decoded is not None
            else str(cand.get("payload_sha256") or "").strip().lower()
        )
        vpat = (
            decoded["value_pattern"]
            if decoded is not None
            else compute_value_pattern_fingerprint(list(cand.get("values") or ()))
        )

        # Layer 1: Exact payload in template library (excluding target ROM SHA)
        tpl_exact_hits: List[dict[str, Any]] = []
        for hit in tpl_by_payload.get(target_psha, ()):
            donor_shas = [s for s in hit.get("source_rom_shas") or () if not t_sha or s.lower() != t_sha]
            if not donor_shas:
                continue
            geom_ok = (d1 == 0 or (hit.get("dim1") == d1 and hit.get("dim2") == d2 and _norm_storage_type(hit.get("element_type")) == et))
            tpl_exact_hits.append({
                "table_name": hit.get("table_name"),
                "table_category": hit.get("table_category"),
                "distinct_donor_images": len(set(donor_shas)),
                "processor_profiles": hit.get("processor_profiles"),
                "geometry_match": geom_ok,
            })

        # Layer 2: Exact payload in live 543-image full-geometry corpus (excluding target ROM SHA)
        fg_hit = None
        fg_entry = fg_by_payload.get(target_psha)
        if fg_entry:
            donor_shas = [s for s in fg_entry.get("rom_shas") or () if not t_sha or s.lower() != t_sha]
            if donor_shas:
                fg_hit = {
                    "distinct_donor_images": len(set(donor_shas)),
                    "dim1": fg_entry.get("dim1"),
                    "dim2": fg_entry.get("dim2"),
                    "element_type": fg_entry.get("element_type"),
                    "table_kinds": fg_entry.get("table_kinds"),
                    "cpus": fg_entry.get("cpus"),
                    "fids_sample": fg_entry.get("fids_sample"),
                    "component_ids": fg_entry.get("component_ids"),
                }

        # Layer 3: Axis template match (exact payload or canonical values)
        axis_hits: List[dict[str, Any]] = []
        if role == "AXIS" or cand.get("is_axis"):
            if target_psha and target_psha in axis_by_sha:
                axis_hits.extend(axis_by_sha[target_psha])
            elif decoded and decoded.get("values"):
                canon = tuple(_canonical_value(v) for v in decoded["values"])
                if canon in axis_by_canon:
                    axis_hits.extend(axis_by_canon[canon])

        # Layer 4: Value-pattern / near-match (normalized Pearson r >= 0.85 within same geometry,
        # allowing 1xN <-> Nx1 equivalence only for 1D tables/curves while preserving orientation flag)
        near_motif_hits: List[dict[str, Any]] = []
        t_curve = vpat.get("curve_16")
        if t_curve is not None and d1 > 0 and d2 > 0:
            motif_pool = list(motifs_by_geom.get((d1, d2, et), ()))
            if (d1 == 1 or d2 == 1) and d1 != d2:
                motif_pool.extend(motifs_by_geom.get((d2, d1, et), ()))
            seen_dm: set[Tuple[str, str]] = set()
            for dm in motif_pool:
                d_key = (str(dm.get("table_name") or ""), str(dm.get("payload_sha256") or ""))
                if d_key in seen_dm:
                    continue
                r = _pearson(t_curve, dm["curve_16"])
                if r is not None and r >= 0.85:
                    seen_dm.add(d_key)
                    near_motif_hits.append({
                        "table_name": dm["table_name"],
                        "pearson_r": round(r, 4),
                        "payload_changed": dm["payload_sha256"] != target_psha,
                        "transposed_1d_layout": (dm.get("dim1"), dm.get("dim2")) != (d1, d2),
                    })
            near_motif_hits.sort(key=lambda x: (-x["pearson_r"], x["table_name"]))

        # Layer 5: Cross-ROM MR18/MR20 CFG homology (EL13A, BB13D, 9AH3E, 9SA1A)
        cfg_entries = [
            c for c in cfg_by_addr.get(addr_hex, ())
            if not t_sha or c.get("decoded_sha256") != t_sha
        ]
        cfg_rom_ids = sorted({c["rom_id"] for c in cfg_entries if c.get("rom_id")})
        cfg_shas = sorted({c["decoded_sha256"] for c in cfg_entries if c.get("decoded_sha256")})

        # Layer 6: EL19A corpus leads join & XML crosswalk (exclude target self-only rows)
        lead = leads_by_addr.get(addr_hex)
        raw_xw = xw_by_payload.get(target_psha, ()) or xw_by_addr.get(addr_hex, ())
        xw_hits = [
            xh for xh in raw_xw
            if not (t_sha and xh.get("linked_rom_shas") and all(str(s).lower() == t_sha for s in xh["linked_rom_shas"]))
        ]

        # Geometry prevalence summary
        geom_key = f"{d1}x{d2}:{et}"
        fg_geom_obs = int(fg_geom_counts.get(geom_key) or 0)
        tpl_geom_families = [g["table_name"] for g in tpl_by_geom.get(geom_key, ())]

        # Classify matched layers & detect contradictions
        matched_layers: List[str] = []
        contradictions: List[str] = []
        if tpl_exact_hits or fg_hit:
            matched_layers.append("exact_payload")
        if axis_hits:
            matched_layers.append("exact_axis_vector")
        if near_motif_hits:
            matched_layers.append("value_pattern_near_match")
        if fg_geom_obs > 0 or tpl_geom_families:
            matched_layers.append("geometry_cohort_prevalence")
        if cfg_entries:
            matched_layers.append("cross_rom_cfg_homology")
        if lead:
            matched_layers.append("corpus_lead_join")
        if xw_hits:
            matched_layers.append("xml_crosswalk")

        candidate_names = sorted({h["table_name"] for h in tpl_exact_hits if h.get("table_name")})
        if len(candidate_names) > 1:
            contradictions.append(f"multiple_exact_template_names:{','.join(candidate_names[:4])}")
        if near_motif_hits:
            near_names = sorted({n["table_name"] for n in near_motif_hits if n.get("table_name")})
            if len(near_names) > 1 and not candidate_names:
                contradictions.append(f"multiple_near_motif_names:{','.join(near_names[:4])}")
        if vpat.get("is_constant_or_sentinel"):
            contradictions.append("constant_or_sentinel_fill")
        if contradictions:
            conflict_count += 1

        # Overall match classification (strictly non-promoting)
        if tpl_exact_hits or fg_hit:
            match_class = "EXACT_PAYLOAD_AND_GEOMETRY"
            for name in candidate_names:
                exact_hit_families.add(name)
            confidence = "HIGH_EXACT_CORPUS" if (tpl_exact_hits and (fg_hit or cfg_entries)) else "MEDIUM_EXACT_PAYLOAD"
        elif axis_hits:
            match_class = "AXIS_VECTOR_EXACT"
            confidence = "HIGH_AXIS_TEMPLATE"
        elif near_motif_hits:
            match_class = "SAME_GEOMETRY_AXIS_AND_VALUE_PATTERN"
            for nm in near_motif_hits:
                if nm.get("table_name"):
                    near_match_families.add(nm["table_name"])
            confidence = "MEDIUM_NEAR_PATTERN"
        elif cfg_entries or (lead and (lead.get("ext_541_fid_count", 0) > 0 or lead.get("sh7058_fid_count", 0) > 0)):
            match_class = "GEOMETRY_AND_LINKED_CFG_OR_LEAD"
            if lead and lead.get("v22_name"):
                cfg_corroborated_families.add(str(lead["v22_name"]))
            confidence = "MEDIUM_CORROBORATED_LEAD"
        elif fg_geom_obs > 0 or tpl_geom_families:
            match_class = "SCALAR_OR_LOW_CONFIDENCE_GEOMETRY"
            confidence = "LOW_SHAPE_ONLY"
        else:
            match_class = "TARGET_LOCAL_ONLY"
            confidence = "TARGET_LOCAL_UNCORROBORATED"

        layer_counts[match_class] += 1
        fingerprint_id = f"NCFC:{proc}:{addr_hex}:{target_psha[:12] or 'NO_SHA'}"

        results.append({
            "fingerprint_id": fingerprint_id,
            "address": addr_hex,
            "address_space": addr_space,
            "role": role,
            "dim1": d1,
            "dim2": d2,
            "element_type": et,
            "target_payload_sha256": target_psha,
            "target_value_pattern": vpat,
            "target_decoded_values_sample": (decoded["values"][:16] if decoded else None),
            "match_class": match_class,
            "match_confidence": confidence,
            "matched_layers": matched_layers,
            "contradictions": contradictions,
            "template_exact_hits": tpl_exact_hits[:8],
            "full_geometry_hit": fg_hit,
            "axis_hits": [{"axis_template_id": a.get("axis_template_id"), "axis_name": a.get("axis_name")} for a in axis_hits[:5]],
            "near_motif_hits": near_motif_hits[:5],
            "cross_rom_cfg": {
                "distinct_donor_roms": cfg_rom_ids,
                "distinct_donor_sha_count": len(cfg_shas),
                "call_count": len(cfg_entries),
                "sample_call_pcs": sorted({c["call_pc"] for c in cfg_entries if c.get("call_pc")})[:6],
            } if cfg_entries else None,
            "corpus_lead": lead,
            "xml_crosswalk_hit_count": len(xw_hits),
            "promotion_class": "CORPUS_CORROBORATED_RAW" if match_class != "TARGET_LOCAL_ONLY" else "TARGET_LOCAL_ONLY",
            "is_target_proof": False,
            "semantic_equivalence_asserted": False,
            "transfer_applied": False,
        })

    expected_fams = set(tpl_part.get("expected_families_by_cohort", {}).get(proc) or ())
    matched_fams = exact_hit_families | near_match_families
    missing_fams = sorted(expected_fams - matched_fams)

    return {
        "schema": NCFC_MATCH_REPORT_SCHEMA,
        "target_rom_sha256": t_sha or None,
        "target_fid": target_fid,
        "target_processor": proc,
        "em43a_quarantine": dict(index.get("em43a_quarantine") or {}),
        "matches": results,
        "summary": {
            "total_target_candidates": len(results),
            "by_match_class": dict(sorted(layer_counts.items())),
            "contradiction_count": conflict_count,
            "exact_payload_matches": layer_counts.get("EXACT_PAYLOAD_AND_GEOMETRY", 0),
            "axis_exact_matches": layer_counts.get("AXIS_VECTOR_EXACT", 0),
            "near_pattern_matches": layer_counts.get("SAME_GEOMETRY_AXIS_AND_VALUE_PATTERN", 0),
            "cfg_or_lead_matches": layer_counts.get("GEOMETRY_AND_LINKED_CFG_OR_LEAD", 0),
            "low_confidence_geometry_matches": layer_counts.get("SCALAR_OR_LOW_CONFIDENCE_GEOMETRY", 0),
            "target_local_only": layer_counts.get("TARGET_LOCAL_ONLY", 0),
        },
        "expected_set_accounting": {
            "applicable_cohort": proc,
            "expected_family_count": len(expected_fams),
            "total_template_family_count": int(tpl_part.get("family_profile_count") or len(expected_fams)),
            "exact_hit_family_count": len(exact_hit_families),
            "near_match_family_count": len(near_match_families),
            "missing_expected_family_count": len(missing_fams),
            "missing_expected_families_sample": missing_fams[:50],
            "cfg_corroborated_lead_count": len(cfg_corroborated_families),
            "em43a_excluded_from_expected_set": True,
        },
        "is_target_proof": False,
        "semantic_equivalence_asserted": False,
        "transfer_applied": False,
    }


def save_ncfc_unified_index(index: Mapping[str, Any], path: Path | str) -> Path:
    """Persist unified NCFC index deterministically as `.json` or `.json.gz`."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(index, indent=2, sort_keys=True) + "\n").encode("utf-8")
    if p.suffix == ".gz":
        with gzip.open(p, "wb") as fh:
            fh.write(payload)
    else:
        p.write_bytes(payload)
    return p


def load_ncfc_unified_index(path: Path | str) -> dict[str, Any]:
    """Load a persisted unified NCFC index (`.json` or `.json.gz`)."""
    p = Path(path)
    if p.suffix == ".gz":
        with gzip.open(p, "rt", encoding="utf-8") as fh:
            return json.loads(fh.read())
    return json.loads(p.read_text(encoding="utf-8"))


_DEFAULT_PROBE_GEOMETRIES: Tuple[Tuple[int, int, str], ...] = (
    (4, 1, "uint8"),
    (8, 1, "uint8"),
    (16, 1, "uint8"),
    (4, 1, "uint16"),
    (8, 1, "uint16"),
    (16, 1, "uint16"),
    (4, 4, "uint8"),
    (8, 8, "uint8"),
    (8, 8, "uint16"),
    (16, 16, "uint8"),
    (16, 16, "uint16"),
)


def _infer_unhelpered_array_count(
    elem_width: int,
    next_fence: Optional[int],
    addr: int,
    rom_len: int,
) -> int:
    """Estimate conservative 1D element count bounded strictly by adjacent target fences."""
    max_bytes = min(rom_len - addr, 64 * elem_width)
    if next_fence is not None and next_fence > addr:
        max_bytes = min(max_bytes, next_fence - addr)
    max_elems = max(0, max_bytes // elem_width)
    if max_elems < 2:
        return 0
    for n in (8, 4, 16, 32):
        if max_elems == n:
            return n
    if max_elems >= 8:
        return 8
    if max_elems >= 4:
        return 4
    return max_elems


def discover_ncfc_corpus_placements(
    index: Mapping[str, Any],
    rom_bytes: bytes,
    *,
    target_rom_sha256: Optional[str] = None,
    target_processor: str = "SH7058",
    existing_addrs: Iterable[Any] = (),
    existing_axis_addrs: Iterable[Any] = (),
    scalar_candidates: Sequence[Mapping[str, Any]] = (),
    max_occurrences_per_payload: int = 16,
    max_total_candidates: int = 512,
) -> dict[str, Any]:
    """Generic NCFC + direct-array placement discovery from target ROM bytes.

    Reads every candidate payload strictly from `rom_bytes`, excludes `target_rom_sha256`
    from all donor hit counts, enforces EM43A quarantine, and never copies donor bytes
    or promotes donor labels/scalings (`is_target_proof=False`).
    """
    t_sha = (target_rom_sha256 or _sha256_bytes(rom_bytes)).lower()
    proc = _processor_family(target_processor) or "SH7058"

    parts = index.get("partitions") or {}
    tpl_part = parts.get("template_library") or {}
    fg_part = parts.get("full_geometry") or {}
    xw_part = parts.get("xml_crosswalk") or {}
    leads_part = parts.get("el19a_leads") or {}

    tpl_by_payload = tpl_part.get("by_payload_sha") or {}
    fg_by_payload = fg_part.get("by_payload_sha") or {}
    xw_by_payload = xw_part.get("by_payload_sha") or {}
    xw_by_addr = xw_part.get("by_addr") or {}
    leads_by_addr = leads_part.get("by_addr") or {}

    existing_set: set[int] = set()
    for a in existing_addrs:
        ai = _int_or_none(a)
        if ai is not None:
            existing_set.add(ai)

    axis_set: set[int] = set()
    for a in existing_axis_addrs:
        ai = _int_or_none(a)
        if ai is not None:
            axis_set.add(ai)

    min_cal_addr = 0x4000 if len(rom_bytes) >= 0x40000 else 0
    seen_new: set[int] = set()
    candidates: List[dict[str, Any]] = []
    route_counts: Dict[str, int] = defaultdict(int)
    exact_payloads_for_siblings: List[Tuple[bytes, int, int, str, str]] = []
    seen_sibling_keys: set[Tuple[str, int, int, str]] = set()

    def _emit(
        addr_int: int,
        d1: int,
        d2: int,
        et: str,
        route_tag: str,
        evidence: dict[str, Any],
        ref_pcs: Optional[List[int]] = None,
    ) -> bool:
        if len(candidates) >= max_total_candidates or addr_int in seen_new or addr_int < min_cal_addr:
            return False
        dec = decode_target_bytes(rom_bytes, addr_int, d1, d2, et)
        if dec is None:
            return False
        seen_new.add(addr_int)
        addr_hex = _norm_addr_hex(addr_int)
        route_counts[route_tag] += 1
        candidates.append({
            "candidate_id": f"ncfc_placement:{addr_hex}",
            "base": addr_int,
            "base_hex": addr_hex,
            "address_space": "file_offset",
            "candidate_kind": "ncfc_corpus_placement",
            "discovery_class": route_tag,
            "discovery_evidence": {
                **evidence,
                "target_payload_sha256": dec["payload_sha256"],
                "target_processor": proc,
                "is_target_proof": False,
                "semantic_equivalence_asserted": False,
            },
            "call_pcs": list(ref_pcs or ()),
            "geometry_variants": [
                {
                    "helper_kind": "2D" if (d1 == 1 or d2 == 1) else "3D",
                    "element_type": et,
                    "dim1": d1,
                    "dim2": d2,
                    "byte_length": dec["byte_length"],
                    "in_bounds": True,
                }
            ],
            "is_target_proof": False,
            "semantic_equivalence_asserted": False,
            "scaling_transfer_applied": False,
        })
        return True

    sc_by_addr: Dict[int, Mapping[str, Any]] = {}
    for sc in scalar_candidates:
        ai = _int_or_none(sc.get("address"))
        if ai is not None and ai not in sc_by_addr:
            sc_by_addr[ai] = sc

    # Route 1: Target scalar/pointer references verified by non-self NCFC exact payloads
    for addr_int in sorted(sc_by_addr):
        if len(candidates) >= max_total_candidates:
            break
        if addr_int in existing_set or addr_int < min_cal_addr:
            continue
        sc = sc_by_addr[addr_int]
        addr_hex = _norm_addr_hex(addr_int)
        uclass = str(sc.get("usage_class") or "")
        widths = set(sc.get("deref_widths") or ())
        prefer_u8 = bool({"uint8", "uint8_array"} & widths) and not bool({"uint16", "uint16_array"} & widths)
        prefer_u16 = bool({"uint16", "uint16_array"} & widths) and not bool({"uint8", "uint8_array"} & widths)

        probe_geoms: List[Tuple[int, int, str]] = []
        for xw in xw_by_addr.get(addr_hex) or ():
            xd1 = _int_or_none(xw.get("dim1")) or 0
            xd2 = _int_or_none(xw.get("dim2")) or 1
            xet = _norm_storage_type(xw.get("element_type"))
            if xd1 > 0 and xd2 > 0 and xet in ("uint8", "int8", "uint16", "int16"):
                probe_geoms.append((xd1, xd2, xet))
        for g in _DEFAULT_PROBE_GEOMETRIES:
            if g not in probe_geoms:
                probe_geoms.append(g)

        best_match: Optional[Tuple[int, int, int, str, dict[str, Any], bytes, str]] = None
        for d1, d2, et in probe_geoms:
            if d1 * d2 < 4:
                continue
            if prefer_u8 and et not in ("uint8", "int8"):
                continue
            if prefer_u16 and et not in ("uint16", "int16"):
                continue
            dec = decode_target_bytes(rom_bytes, addr_int, d1, d2, et)
            if dec is None:
                continue
            raw_b = rom_bytes[addr_int : addr_int + dec["byte_length"]]
            dist_b = len(set(raw_b))
            blen = len(raw_b)
            psha = dec["payload_sha256"]

            tpl_hits = [
                h for h in tpl_by_payload.get(psha, ())
                if any(str(s).lower() != t_sha and not is_em43a_contaminated({"rom_sha256": s}) for s in (h.get("source_rom_shas") or ()))
                and h.get("dim1") == d1 and h.get("dim2") == d2 and _norm_storage_type(h.get("element_type")) == et
            ]
            fg_entry = fg_by_payload.get(psha)
            fg_donors: List[str] = []
            if fg_entry and fg_entry.get("dim1") == d1 and fg_entry.get("dim2") == d2 and _norm_storage_type(fg_entry.get("element_type")) == et:
                fg_donors = [
                    str(s) for s in (fg_entry.get("rom_shas") or ())
                    if str(s).lower() != t_sha and not is_em43a_contaminated({"rom_sha256": s})
                ]
            xw_hits = [
                xh for xh in xw_by_payload.get(psha, ())
                if any(str(s).lower() != t_sha and not is_em43a_contaminated({"rom_sha256": s}) for s in (xh.get("linked_rom_shas") or ()))
                and xh.get("dim1") == d1 and xh.get("dim2") == d2 and _norm_storage_type(xh.get("element_type")) == et
            ]

            fg_allowed = bool(fg_donors) and blen >= 8 and (dist_b >= 2 or uclass == "unhelpered_array")
            xw_allowed = bool(xw_hits) and blen >= 8 and dist_b >= 2
            if not (tpl_hits or fg_allowed or xw_allowed):
                continue

            tier_score = (3 if tpl_hits else (2 if fg_allowed else 1)) * 10000 + blen
            cand_tup = (
                tier_score, d1, d2, et,
                {
                    "route": "scalar_ncfc_exact_payload",
                    "usage_class": uclass,
                    "template_hit_count": len(tpl_hits),
                    "full_geometry_donor_count": len(set(fg_donors)),
                    "xml_crosswalk_hit_count": len(xw_hits),
                    "distinct_bytes": dist_b,
                },
                raw_b,
                psha,
            )
            if best_match is None or cand_tup[0] > best_match[0]:
                best_match = cand_tup

        if best_match is not None:
            _, d1, d2, et, ev, raw_b, psha = best_match
            ref_pcs = [int(p) for p in (sc.get("ref_pcs") or ())]
            if _emit(addr_int, d1, d2, et, "NCFC_CORPUS_EXACT_PAYLOAD", ev, ref_pcs):
                if len(raw_b) >= 8 and len(set(raw_b)) >= 2:
                    sk = (psha, d1, d2, et)
                    if sk not in seen_sibling_keys:
                        seen_sibling_keys.add(sk)
                        exact_payloads_for_siblings.append((raw_b, d1, d2, et, psha))

    # Route 2: Sibling occurrences in target ROM sharing an NCFC exact payload matched in Route 1
    for raw_b, d1, d2, et, psha in exact_payloads_for_siblings:
        if len(candidates) >= max_total_candidates:
            break
        elem_w = 2 if et in ("uint16", "int16") else 1
        hits: List[int] = []
        pos = min_cal_addr
        while True:
            idx_pos = rom_bytes.find(raw_b, pos)
            if idx_pos < 0:
                break
            if elem_w == 1 or (idx_pos % 2 == 0):
                hits.append(idx_pos)
            pos = idx_pos + 1
            if len(hits) > max_occurrences_per_payload:
                break
        if 1 <= len(hits) <= max_occurrences_per_payload:
            for hit_addr in hits:
                if hit_addr in existing_set or hit_addr in seen_new:
                    continue
                _emit(
                    hit_addr,
                    d1,
                    d2,
                    et,
                    "NCFC_CORPUS_PAYLOAD_SIBLING",
                    {
                        "route": "ncfc_exact_payload_sibling",
                        "parent_payload_sha256": psha,
                        "target_occurrence_count": len(hits),
                    },
                    ref_pcs=[],
                )

    # All structural fences (helpered roots + explicit axes + discovered scalars)
    all_fences = sorted(existing_set | axis_set | seen_new)

    # Route 3: Unhelpered direct-indexed arrays (mov.[bw] @(r0, Rm), Rn)
    for addr_int in sorted(sc_by_addr):
        if len(candidates) >= max_total_candidates:
            break
        if addr_int in existing_set or addr_int in seen_new or addr_int < min_cal_addr:
            continue
        sc = sc_by_addr[addr_int]
        if sc.get("usage_class") != "unhelpered_array":
            continue
        addr_hex = _norm_addr_hex(addr_int)
        widths = set(sc.get("deref_widths") or ())
        et = "uint16" if "uint16_array" in widths else "uint8"
        elem_w = 2 if et == "uint16" else 1
        next_fence = next((f for f in all_fences if f > addr_int), None)

        # If target payload at this unhelpered array matches a lead SHA at a known element count, use that exact count
        matched_count = None
        lead = leads_by_addr.get(addr_hex)
        lead_sha = str((lead or {}).get("payload_sha256") or "").lower()
        if lead_sha:
            for k in (4, 8, 12, 16, 20, 24, 32):
                end_k = addr_int + k * elem_w
                if end_k <= len(rom_bytes) and _sha256_bytes(rom_bytes[addr_int:end_k]) == lead_sha:
                    matched_count = k
                    break
        if matched_count is None:
            matched_count = _infer_unhelpered_array_count(elem_w, next_fence, addr_int, len(rom_bytes))
        if matched_count < 2:
            continue
        raw_slice = rom_bytes[addr_int : addr_int + matched_count * elem_w]
        if len(set(raw_slice)) < 2:
            continue
        ref_pcs = [int(p) for p in (sc.get("ref_pcs") or ())]
        if _emit(
            addr_int,
            matched_count,
            1,
            et,
            "DIRECT_UNHELPERED_ARRAY",
            {
                "route": "unhelpered_indexed_array",
                "fence_gap_bytes": (next_fence - addr_int) if next_fence is not None else None,
                "lead_sha_confirmed": bool(lead_sha),
            },
            ref_pcs=ref_pcs,
        ):
            all_fences = sorted(existing_set | axis_set | seen_new)

    # Route 4: Target-hash-verified NCFC corpus leads (e.g. GBR-base or dual-role axis roots)
    for addr_hex, lead in sorted(leads_by_addr.items()):
        if len(candidates) >= max_total_candidates:
            break
        addr_int = _int_or_none(addr_hex)
        if addr_int is None or addr_int in existing_set or addr_int in seen_new or addr_int < min_cal_addr:
            continue
        if addr_int not in sc_by_addr and addr_int not in axis_set:
            continue
        lead_sha = str(lead.get("payload_sha256") or "").lower()
        if not lead_sha:
            continue
        matched_geom: Optional[Tuple[int, int, str]] = None
        for et, elem_w in (("uint16", 2), ("uint8", 1)):
            for d1 in (4, 8, 12, 16, 20, 24, 32):
                end_k = addr_int + d1 * elem_w
                if end_k <= len(rom_bytes) and _sha256_bytes(rom_bytes[addr_int:end_k]) == lead_sha:
                    matched_geom = (d1, 1, et)
                    break
            if matched_geom is not None:
                break
        if matched_geom is None:
            for et, elem_w in (("uint16", 2), ("uint8", 1)):
                for d1, d2 in ((4, 4), (8, 8), (16, 16)):
                    end_k = addr_int + d1 * d2 * elem_w
                    if end_k <= len(rom_bytes) and _sha256_bytes(rom_bytes[addr_int:end_k]) == lead_sha:
                        matched_geom = (d1, d2, et)
                        break
                if matched_geom is not None:
                    break
        if matched_geom is None:
            continue
        d1, d2, et = matched_geom
        sc = sc_by_addr.get(addr_int)
        ref_pcs = [int(p) for p in ((sc or {}).get("ref_pcs") or ())]
        _emit(
            addr_int,
            d1,
            d2,
            et,
            "NCFC_CORROBORATED_LEAD",
            {
                "route": "target_verified_lead_payload_sha",
                "in_scalar_candidates": addr_int in sc_by_addr,
                "in_explicit_axes": addr_int in axis_set,
                "lead_role": lead.get("role"),
            },
            ref_pcs=ref_pcs,
        )

    return {
        "schema": "sh705x-ncfc-corpus-placements-v1",
        "target_rom_sha256": t_sha,
        "target_processor": proc,
        "summary": {
            "discovered_candidate_count": len(candidates),
            "by_route": dict(sorted(route_counts.items())),
        },
        "candidates": candidates,
        "is_target_proof": False,
        "semantic_equivalence_asserted": False,
        "scaling_transfer_applied": False,
    }


def summarize_expected_catalog_coverage(
    expected_catalog: Mapping[str, Any],
    *,
    target_rom_sha256: Optional[str] = None,
    matched_addrs: Iterable[Any] = (),
    matched_axis_addrs: Iterable[Any] = (),
    ncfc_report: Optional[Mapping[str, Any]] = None,
) -> dict[str, Any]:
    """Summarize expected signature catalog coverage without promoting semantics."""
    sigs = list(expected_catalog.get("signatures") or expected_catalog.get("entries") or expected_catalog.get("tables") or ())
    cat_sha = str(expected_catalog.get("source_rom_sha256") or expected_catalog.get("target_rom_sha256") or "").lower() or None
    t_sha = str(target_rom_sha256 or "").lower() or None

    expected_roots: Dict[str, dict[str, Any]] = {}
    expected_axes: Dict[str, dict[str, Any]] = {}
    for row in sigs:
        r_hex = _norm_addr_hex(row.get("address") or row.get("address_hex") or row.get("storageaddress"))
        if not r_hex:
            continue
        expected_roots.setdefault(r_hex, dict(row))
        for ax in row.get("axes") or ():
            a_hex = _norm_addr_hex(ax.get("address") or ax.get("address_hex") or ax.get("storageaddress"))
            if a_hex:
                expected_axes.setdefault(a_hex, dict(ax))

    found_roots_norm = {hx for a in matched_addrs if (hx := _norm_addr_hex(a))}
    found_axes_norm = {hx for a in matched_axis_addrs if (hx := _norm_addr_hex(a))}

    present_roots = sorted(set(expected_roots) & found_roots_norm)
    missing_roots = sorted(set(expected_roots) - found_roots_norm)
    present_axes = sorted(set(expected_axes) & found_axes_norm)
    missing_axes = sorted(set(expected_axes) - found_axes_norm)

    ncfc_summary = dict((ncfc_report or {}).get("summary") or {})
    return {
        "schema": "sh705x-expected-catalog-coverage-v1",
        "expected_rom_sha256": cat_sha,
        "target_rom_sha256": t_sha,
        "rom_sha256_matches": bool(cat_sha and t_sha and cat_sha == t_sha),
        "expected_root_count": len(expected_roots),
        "found_root_count": len(present_roots),
        "missing_root_count": len(missing_roots),
        "missing_root_addresses_sample": missing_roots[:64],
        "expected_axis_count": len(expected_axes),
        "found_axis_count": len(present_axes),
        "missing_axis_count": len(missing_axes),
        "missing_axis_addresses_sample": missing_axes[:64],
        "ncfc_summary": ncfc_summary,
        "is_target_proof": False,
        "semantic_equivalence_asserted": False,
        "transfer_applied": False,
    }
