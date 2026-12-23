"""Blue-sky, non-tunable Nissan SH705x calibration candidate exploration.

This module deliberately runs beside (not inside) the conservative/consensus/full
semantic resolver. It preserves every in-bounds helper-call geometry hypothesis,
collects competing donor/function/curve/axis interpretations, and emits raw-scaled
RomRaider-readable exploratory XML. It never promotes donor scaling or target proof.
"""
from __future__ import annotations

import hashlib
import json
import re
import struct
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Optional

from lib.romtool.nissan_kb import _canon_dims, _normalize_curve_16, _pearson
from lib.romtool.payload_duplicate_discovery import discover_exact_payload_duplicate_candidates
from lib.romtool.direct_reader_candidate_discovery import discover_alias_reader_candidates
from lib.romtool.reader_sample_occurrence_discovery import discover_reader_sample_occurrence_candidates
from lib.romtool.reader_index_window_occurrence_discovery import discover_reader_index_window_occurrence_candidates
from tools.romraider_xml_export import (
    RAW_SCALINGS,
    _append_inline_scaling,
    _assert_safe_output_dir,
    validate_romraider_xml,
)

BLUE_SKY_SCHEMA = "nissan-sh705x-blue-sky-v1"
BLUE_SKY_MATCH_SCHEMA = "nissan-sh705x-blue-sky-hypotheses-v1"
BLUE_SKY_FEEDBACK_SCHEMA = "nissan-sh705x-blue-sky-feedback-v1"
BLUE_SKY_CATEGORY = "BLUE-SKY EXPERIMENTAL // NOT FOR ECU TUNING"
BLUE_SKY_CURVE_MIN_POINTS = 12
BLUE_SKY_CURVE_MIN_DISTINCT_BYTES = 4
BLUE_SKY_CURVE_MIN_CORRELATION = 0.98
BLUE_SKY_MAX_CURVE_MATCHES = 40
BLUE_SKY_FUNCTION_MIN_SIMILARITY = 0.70
BLUE_SKY_MAX_FUNCTION_MATCHES_PER_PROFILE = 40
BLUE_SKY_MAX_XML_NAME_ALTERNATIVES = 4
_STORAGE_FORMATS = {
    "uint8": (">B", 1), "int8": (">b", 1),
    "uint16": (">H", 2), "int16": (">h", 2),
}
_RAW_SCALINGS_BY_NAME = {spec["name"]: dict(spec) for spec in RAW_SCALINGS.values()}


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _int(value: Any, default: Optional[int] = None) -> Optional[int]:
    try:
        if value is None:
            return default
        return int(value)
    except (TypeError, ValueError):
        return default


def _proc_family(value: Any) -> str:
    compact = re.sub(r"[^A-Z0-9]", "", str(value or "").upper())
    for family in ("SH7058", "SH7055"):
        if compact.startswith(family):
            return family
    return ""


def _name_key(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip().casefold()


def _stable_id(*parts: Any) -> str:
    payload = json.dumps(parts, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:20]


def _annotate_hypothesis(item: dict, *, target_sha: str, address_hex: str,
                         geometry_signature_id: str) -> dict:
    hypothesis_type = str(item.get("hypothesis_type") or "candidate")
    name = _name_key(item.get("name") or item.get("name_hypothesis"))
    basis = str(item.get("basis") or item.get("evidence_tier") or "")
    item["pattern_id"] = _stable_id("pattern", hypothesis_type, name, basis)
    item["hypothesis_id"] = _stable_id(
        "hypothesis", target_sha, address_hex.upper(), geometry_signature_id,
        hypothesis_type, name, basis, item.get("source_id"),
        item.get("source_rom_sha256"), item.get("score"),
    )
    item["geometry_signature_id"] = geometry_signature_id
    return item


def _decode(rom: bytes, address: Any, count: Any, storage: Any) -> Optional[tuple[bytes, list[int]]]:
    addr = _int(address)
    n = _int(count)
    st = str(storage or "").strip().lower()
    spec = _STORAGE_FORMATS.get(st)
    if addr is None or n is None or n <= 0 or spec is None:
        return None
    fmt, width = spec
    end = addr + n * width
    if addr < 0 or end > len(rom):
        return None
    raw = rom[addr:end]
    values = [struct.unpack_from(fmt, raw, i * width)[0] for i in range(n)]
    return raw, values


def _target_geometry_rows(candidate: dict, observations: list[dict], rom: bytes) -> list[dict]:
    """Preserve call-correlated geometry/axis variants rather than selecting one winner."""
    base = _int(candidate.get("base"))
    rows: list[dict] = []
    seen: set[tuple] = set()
    for obs in observations:
        if _int(obs.get("base")) != base:
            continue
        span = obs.get("table_span") or {}
        row = {
            "helper_kind": obs.get("helper_kind") or "",
            "element_type": str(obs.get("element_type") or "").lower(),
            "dim1": _int(obs.get("dim1"), 0) or 0,
            "dim2": _int(obs.get("dim2"), 0) or 0,
            "byte_length": _int(span.get("byte_length")),
            "end_exclusive": _int(span.get("end_exclusive")),
            "in_bounds": bool(span.get("in_bounds")),
            "payload_sha256": span.get("sha256"),
            "distinct_byte_values": _int(span.get("distinct_byte_values")),
            "call_pcs": [obs.get("call_pc")],
            "call_ids": [obs.get("call_id")],
            "axes": [],
        }
        for index in (1, 2):
            addr = _int(obs.get(f"axis{index}"))
            axis_span = obs.get(f"axis{index}_span") or {}
            storage = str(obs.get(f"axis{index}_type") or "").lower()
            count = _int(axis_span.get("count"), _int(obs.get(f"dim{index}"), 0))
            decoded = _decode(rom, addr, count, storage) if addr is not None else None
            row["axes"].append({
                "role": f"axis{index}",
                "address": addr,
                "address_hex": f"0x{addr:05X}" if addr is not None else None,
                "storage": storage,
                "count": count,
                "in_bounds": bool(axis_span.get("in_bounds")) and decoded is not None,
                "payload_sha256": _sha256(decoded[0]) if decoded else None,
                "raw_values": decoded[1] if decoded else None,
            })
        key = (
            row["helper_kind"], row["element_type"], row["dim1"], row["dim2"],
            row["payload_sha256"],
            tuple((a["role"], a["address"], a["storage"], a["count"], a["payload_sha256"]) for a in row["axes"]),
        )
        if key in seen:
            for existing in rows:
                ekey = (
                    existing["helper_kind"], existing["element_type"], existing["dim1"], existing["dim2"],
                    existing["payload_sha256"],
                    tuple((a["role"], a["address"], a["storage"], a["count"], a["payload_sha256"]) for a in existing["axes"]),
                )
                if ekey == key:
                    existing["call_pcs"].extend(row["call_pcs"])
                    existing["call_ids"].extend(row["call_ids"])
                    break
            continue
        seen.add(key)
        rows.append(row)

    # Keep uncorrelated geometry variants too (including conflicts), if a call row
    # was unavailable in an older catalogue snapshot.
    if not rows:
        for variant in candidate.get("geometry_variants") or []:
            row = dict(variant)
            row.update({
                "helper_kind": variant.get("helper_kind") or "",
                "element_type": str(variant.get("element_type") or "").lower(),
                "dim1": _int(variant.get("dim1"), 0) or 0,
                "dim2": _int(variant.get("dim2"), 0) or 0,
                "axes": [],
                "call_pcs": list(candidate.get("call_pcs") or []),
                "call_ids": [],
            })
            rows.append(row)
    return rows


def _source_is_eligible(entry: dict, source_profiles: dict, target_processor: str,
                        target_aspiration: str) -> tuple[bool, str]:
    source_id = str(entry.get("source_id") or "")
    if entry.get("excluded_juke") or entry.get("authority") == "excluded_juke":
        return False, "explicit_donor_exclusion"
    if target_aspiration != "fi" and (
        entry.get("aspiration_class") == "fi" or "juke" in source_id.lower()
    ):
        return False, "na_fi_donor_separation"
    profile = source_profiles.get(source_id) or {}
    source_processor = _proc_family(entry.get("processor_profile") or profile.get("processor_profile"))
    if target_processor and source_processor and source_processor != target_processor:
        return False, "processor_family_mismatch"
    if target_processor and not source_processor:
        return False, "processor_family_unresolved"
    if entry.get("authority") in (None, "", "raw_unresolved", "excluded_juke"):
        return False, "donor_has_no_usable_semantic_label"
    return True, "eligible_same_processor_family"


def _label_hypotheses(kb_matches: dict, exemplar_matches: Optional[dict],
                      template_report: Optional[dict], address_hex: str) -> list[dict]:
    hypotheses: list[dict] = []
    addr_key = address_hex.upper()
    for field, tier in (
        ("target_verified_semantics", "target_pinned"),
        ("sh7058_consensus", "cross_rom_consensus"),
        ("provisional_leads", "provisional_full_mode"),
    ):
        hit = (kb_matches.get(field) or {}).get(addr_key)
        if hit and hit.get("name"):
            hypotheses.append({
                "hypothesis_type": "table_name",
                "name": hit.get("name"),
                "category": hit.get("category"),
                "evidence_tier": tier,
                "basis": hit.get("basis"),
                "source_evidence": hit.get("exemplar_sources") or hit.get("primary_exemplar"),
                "scaling_proposal": hit.get("scaling"),
                "scaling_transfer_applied": False,
                "source_authority": tier,
                "source_claimed_target_verified": tier == "target_pinned",
                "is_target_proof": False,
                "semantic_equivalence_asserted": False,
            })
    ex_candidates = (exemplar_matches or {}).get("candidates") or {}
    ex_hit = next(
        (value for key, value in ex_candidates.items() if str(key).upper() == addr_key),
        None,
    )
    if ex_hit:
        for fm in ex_hit.get("function_matches") or []:
            for definition in fm.get("source_definitions") or []:
                if definition.get("name"):
                    hypotheses.append({
                        "hypothesis_type": "function_role_name",
                        "name": definition.get("name"),
                        "category": definition.get("category"),
                        "evidence_tier": "function_role_candidate",
                        "basis": fm.get("match_method") or "function_role_match",
                        "geometry_status": fm.get("geometry_status"),
                        "similarity": fm.get("lcs_similarity"),
                        "source_evidence": definition.get("source"),
                        "scaling_proposal": definition.get("scaling_spec"),
                        "scaling_transfer_applied": False,
                        "is_target_proof": False,
                    })
        if ex_hit.get("name_lead") or ex_hit.get("name_consensus"):
            hypotheses.append({
                "hypothesis_type": "function_role_name",
                "name": ex_hit.get("name_consensus") or ex_hit.get("name_lead"),
                "evidence_tier": "function_role_candidate",
                "basis": ex_hit.get("basis") or "function_role_index",
                "name_conflict": bool(ex_hit.get("name_conflict")),
                "source_evidence": ex_hit.get("function_matches"),
                "scaling_transfer_applied": False,
                "is_target_proof": False,
            })
    if template_report:
        for hit in template_report.get("table_matches") or []:
            if str(hit.get("target_address_hex") or "").upper() != addr_key:
                continue
            for name in hit.get("name_variants") or []:
                hypotheses.append({
                    "hypothesis_type": "template_library_name",
                    "name": name,
                    "evidence_tier": "exact_payload_geometry_template",
                    "basis": hit.get("basis"),
                    "source_evidence": hit.get("source_occurrences"),
                    "scaling_transfer_applied": False,
                    "is_target_proof": False,
                    "semantic_equivalence_asserted": False,
                })
    # Deduplicate exact same name/basis while retaining different evidence paths.
    out, seen = [], set()
    for item in hypotheses:
        key = (_name_key(item.get("name")), item.get("hypothesis_type"), item.get("basis"))
        if key[0] and key not in seen:
            seen.add(key)
            out.append(item)
    return out


def _collect_function_role_candidates(
    catalogue: dict,
    kb: dict,
    target_sha: str,
    target_processor: str,
    target_aspiration: str,
) -> dict[int, list[dict]]:
    """Collect function-role matches without requiring donor/target slot geometry equality.

    The helper preserves function fingerprint/LCS relationships as hypotheses and records
    geometry mismatches explicitly. It does not transfer donor scaling or axis metadata.
    """
    from lib.romtool.exemplar_templates import _catalogue_profiles, _lcs_pairs

    profiles = _catalogue_profiles(catalogue)
    donor_functions = list(kb.get("exemplar_functions") or [])
    if not profiles or not donor_functions:
        return {}

    by_signature: dict[str, list[dict]] = defaultdict(list)
    eligible_donors: list[dict] = []
    for donor in donor_functions:
        donor_sha = str(donor.get("rom_sha256") or "").lower()
        if not donor_sha or donor_sha == target_sha:
            continue
        donor_id = str(donor.get("source_id") or "")
        if target_aspiration != "fi" and (
            donor.get("aspiration_class") == "fi" or "juke" in donor_id.lower()
        ):
            continue
        donor_processor = _proc_family(donor.get("processor_profile"))
        if target_processor and donor_processor != target_processor:
            continue
        eligible_donors.append(donor)
        signature = str(donor.get("signature_sha256") or "")
        if signature:
            by_signature[signature].append(donor)

    by_base: dict[int, list[dict]] = defaultdict(list)
    for target_profile in profiles:
        target_slots = target_profile.get("slots") or []
        if not target_slots:
            continue
        target_signature = str(target_profile.get("signature_sha256") or "")
        exact = list(by_signature.get(target_signature, []))
        profile_matches: list[tuple[float, str, dict, list[tuple[int, int]]]] = []

        if exact:
            by_rom: dict[str, list[dict]] = defaultdict(list)
            for donor in exact:
                by_rom[str(donor.get("rom_sha256") or "")].append(donor)
            for donor_sha, rows in sorted(by_rom.items()):
                # Multiple identical-signature functions in one ROM are ambiguous;
                # retain them as source ambiguity rather than counting them twice.
                if len(rows) != 1:
                    continue
                donor = rows[0]
                donor_slots = donor.get("slots") or []
                pairs = [(i, i) for i in range(min(len(target_slots), len(donor_slots)))]
                profile_matches.append((1.0, "kb_exemplar_exact_signature", donor, pairs))
        else:
            target_features = [tuple(slot.get("feature") or []) for slot in target_slots]
            target_feature_counts = Counter(target_features)
            candidates_by_rom: dict[str, list[tuple[float, dict, list[tuple[int, int]]]]] = defaultdict(list)
            for donor in eligible_donors:
                donor_slots = donor.get("slots") or []
                if not donor_slots or abs(len(donor_slots) - len(target_slots)) > max(2, len(target_slots) // 4):
                    continue
                donor_features = [tuple(slot.get("feature") or []) for slot in donor_slots]
                if sum((target_feature_counts & Counter(donor_features)).values()) < 2:
                    continue
                pairs = _lcs_pairs(target_features, donor_features)
                if len(pairs) < 2:
                    continue
                similarity = (2.0 * len(pairs)) / float(len(target_slots) + len(donor_slots))
                if similarity < BLUE_SKY_FUNCTION_MIN_SIMILARITY:
                    continue
                donor_sha = str(donor.get("rom_sha256") or "")
                candidates_by_rom[donor_sha].append((similarity, donor, pairs))

            for donor_sha, rows in sorted(candidates_by_rom.items()):
                rows.sort(key=lambda row: (-row[0], str(row[1].get("source_id") or "")))
                if len(rows) > 1 and abs(rows[0][0] - rows[1][0]) <= 1e-6:
                    continue
                similarity, donor, pairs = rows[0]
                profile_matches.append((similarity, "kb_exemplar_lcs_alignment", donor, pairs))

        profile_matches.sort(key=lambda row: (
            -row[0], str(row[2].get("source_id") or ""),
            str(row[2].get("rom_sha256") or ""), _int(row[2].get("function_start"), 0) or 0,
        ))
        for function_score, method, donor, pairs in profile_matches[:BLUE_SKY_MAX_FUNCTION_MATCHES_PER_PROFILE]:
            donor_slots = donor.get("slots") or []
            for target_index, donor_index in pairs:
                if target_index >= len(target_slots) or donor_index >= len(donor_slots):
                    continue
                target_slot = target_slots[target_index]
                donor_slot = donor_slots[donor_index]
                definition = donor_slot.get("definition")
                if not definition or not definition.get("name"):
                    continue
                authority = str(definition.get("authority") or "")
                if authority in ("", "raw_unresolved", "excluded_juke"):
                    continue
                symbol = str(definition.get("symbol") or "")
                name = str(definition.get("name") or "")
                if target_aspiration != "fi" and (
                    definition.get("aspiration_class") == "fi"
                    or "juke" in str(donor.get("source_id") or "").lower()
                    or any(exclusion in symbol or exclusion in name
                           for exclusion in ("mTURBO", "TURBO", "MR16DDT"))
                ):
                    continue
                base = _int(target_slot.get("base"))
                if base is None:
                    continue
                by_base[base].append({
                    "name": name,
                    "category": definition.get("category") or "",
                    "basis": method,
                    "function_match_method": method,
                    "function_similarity": round(float(function_score), 6),
                    "source_id": donor.get("source_id"),
                    "source_rom_sha256": donor.get("rom_sha256"),
                    "source_processor_profile": donor.get("processor_profile"),
                    "source_function_start": donor.get("function_start"),
                    "target_function_start": target_profile.get("function_start"),
                    "target_boundary_kind": target_profile.get("boundary_kind"),
                    "target_slot": target_slot.get("slot"),
                    "donor_slot": donor_slot.get("slot"),
                    "target_slot_geometry": {
                        "dim1": target_slot.get("dim1"),
                        "dim2": target_slot.get("dim2"),
                        "element_type": target_slot.get("element_type"),
                        "axis1_type": target_slot.get("axis1_type"),
                        "axis2_type": target_slot.get("axis2_type"),
                    },
                    "donor_slot_geometry": {
                        "dim1": donor_slot.get("dim1"),
                        "dim2": donor_slot.get("dim2"),
                        "element_type": donor_slot.get("element_type"),
                        "axis1_type": donor_slot.get("axis1_type"),
                        "axis2_type": donor_slot.get("axis2_type"),
                    },
                    "scaling_proposal": definition.get("scaling"),
                    "axis_proposals": definition.get("axes") or [],
                    "scaling_transfer_applied": False,
                    "axis_transfer_applied": False,
                    "is_target_proof": False,
                    "semantic_equivalence_asserted": False,
                })
    return by_base


def _function_geometry_disposition(donor_slot: dict, target_geometry: dict) -> tuple[str, list[str]]:
    """Compare a donor function slot with one independently observed target geometry."""
    differences = []
    donor_dims = _canon_dims(donor_slot.get("dim1"), donor_slot.get("dim2"))
    target_dims = _canon_dims(target_geometry.get("dim1"), target_geometry.get("dim2"))
    if donor_dims != target_dims:
        differences.append("dimension_mismatch")
    if str(donor_slot.get("element_type") or "").strip().lower() != str(target_geometry.get("element_type") or "").strip().lower():
        differences.append("storage_mismatch")
    target_axes = {
        str(axis.get("role") or ""): str(axis.get("storage") or "").strip().lower()
        for axis in target_geometry.get("axes") or []
        if axis.get("storage")
    }
    for role, field in (("axis1", "axis1_type"), ("axis2", "axis2_type")):
        donor_type = str(donor_slot.get(field) or "").strip().lower()
        target_type = target_axes.get(role)
        if donor_type and target_type and donor_type != target_type:
            differences.append(f"{role}_type_mismatch")
    if not differences:
        return "exact_slot_geometry", []
    return "near_geometry:" + "+".join(differences), differences


def build_blue_sky_hypothesis_report(
    catalogue: dict,
    kb: dict,
    rom_bytes: bytes,
    kb_matches: Optional[dict] = None,
    *,
    exemplar_matches: Optional[dict] = None,
    ncfc_report: Optional[dict] = None,
) -> dict:
    """Enumerate alternative table/axis/function/curve interpretations without promotion."""
    kb_matches = kb_matches or {}
    target_sha = str(
        ((catalogue.get("manifest") or {}).get("input") or {}).get("decoded_rom_sha256") or _sha256(rom_bytes)
    ).lower()
    target_identity = catalogue.get("target_identity") or {}
    target_processor = _proc_family(
        target_identity.get("fid_cpu") or catalogue.get("processor_profile") or "SH7058"
    )
    target_aspiration = str(kb_matches.get("target_aspiration") or "na").lower()
    source_profiles = {
        str(row.get("source_id") or ""): row
        for row in (kb.get("exemplar_source_profiles") or [])
    }
    table_entries = list(kb.get("tables") or [])
    function_role_by_base = _collect_function_role_candidates(
        catalogue, kb, target_sha, target_processor, target_aspiration
    )
    curve_index: dict[tuple, list[dict]] = defaultdict(list)
    exact_payload_index: dict[tuple, list[dict]] = defaultdict(list)
    for entry in table_entries:
        st = str(entry.get("element_type") or "").lower()
        d1, d2 = _int(entry.get("dim1")), _int(entry.get("dim2"))
        if d1 is None or d2 is None or d1 <= 0 or d2 <= 0:
            continue
        key = (st, d1, d2)
        if entry.get("payload_sha256"):
            exact_payload_index[(str(entry.get("payload_sha256")).lower(),) + key].append(entry)
        if entry.get("curve_norm16"):
            curve_index[key].append(entry)

    observations_by_base: dict[int, list[dict]] = defaultdict(list)
    for obs in catalogue.get("observations") or []:
        base = _int(obs.get("base"))
        if base is not None:
            observations_by_base[base].append(obs)

    ncfc_by_geom: dict[tuple[str, int, int, str], dict] = {}
    ncfc_axis_by_addr: dict[str, dict] = {}
    for nrow in (ncfc_report or {}).get("matches") or []:
        raw_naddr = str(nrow.get("address") or "")
        naddr = ("0x" + raw_naddr[2:].upper()) if raw_naddr.lower().startswith("0x") else raw_naddr.upper()
        nd1 = _int(nrow.get("dim1"), 0) or 0
        nd2 = _int(nrow.get("dim2"), 1) or 1
        nst = str(nrow.get("element_type") or "").lower()
        nrole = str(nrow.get("role") or "ROOT").upper()
        if naddr:
            if nrole == "AXIS" and nrow.get("axis_hits"):
                ncfc_axis_by_addr[naddr] = nrow
            else:
                ncfc_by_geom[(naddr, nd1, nd2, nst)] = nrow

    template_report = kb_matches.get("template_library_match_report")
    ncfc_matched_geometries = 0
    ncfc_exact_geometries = 0
    ncfc_near_geometries = 0
    ncfc_cfg_geometries = 0
    candidate_rows: list[dict] = []
    rejected_rows: list[dict] = []
    total_geometry_hypotheses = 0
    retained_geometry_hypotheses = 0
    exact_payload_hypotheses = 0
    curve_hypotheses = 0
    axis_hypotheses = 0
    name_conflict_count = 0

    for candidate in sorted(catalogue.get("candidates") or [], key=lambda row: _int(row.get("base"), 0) or 0):
        base = _int(candidate.get("base"))
        if base is None:
            continue
        raw_addr_hex = str(candidate.get("base_hex") or f"0x{base:05X}")
        addr_hex = "0x" + raw_addr_hex[2:].upper() if raw_addr_hex.lower().startswith("0x") else raw_addr_hex.upper()
        geometries = _target_geometry_rows(candidate, observations_by_base.get(base, []), rom_bytes)
        candidate_record = {
            "candidate_id": candidate.get("candidate_id"),
            "address": base,
            "address_hex": addr_hex,
            "address_space": candidate.get("address_space"),
            "candidate_kind": candidate.get("candidate_kind") or "helper_candidate",
            "discovery_class": candidate.get("discovery_class") or "HELPER_CALL",
            "discovery_evidence": candidate.get("discovery_evidence"),
            **({
                "extent_status": candidate.get("extent_status"),
                "complete_object_extent_proven": bool(candidate.get("complete_object_extent_proven")),
            } if candidate.get("candidate_kind") in (
                "reader_sample_occurrence_candidate",
                "reader_index_window_occurrence_candidate",
                "reader_index_prefix_cluster_candidate",
            ) else {}),
            "geometry_conflict_in_source_scan": bool(candidate.get("geometry_conflict")),
            "axis1_conflict_in_source_scan": bool(candidate.get("axis1_conflict")),
            "axis2_conflict_in_source_scan": bool(candidate.get("axis2_conflict")),
            "call_pcs": list(candidate.get("call_pcs") or []),
            "geometry_hypotheses": [],
            "is_target_proof": False,
            "semantic_equivalence_asserted": False,
        }

        for index, geom in enumerate(geometries, 1):
            total_geometry_hypotheses += 1
            st = str(geom.get("element_type") or "").lower()
            d1, d2 = _int(geom.get("dim1"), 0) or 0, _int(geom.get("dim2"), 0) or 0
            width_info = _STORAGE_FORMATS.get(st)
            byte_length = _int(geom.get("byte_length"))
            if width_info and (byte_length is None or byte_length <= 0):
                byte_length = d1 * d2 * width_info[1]
            end = base + byte_length if byte_length else None
            valid = bool(
                width_info and d1 > 0 and d2 > 0 and byte_length == d1 * d2 * width_info[1]
                and geom.get("in_bounds") and end is not None and 0 <= base < end <= len(rom_bytes)
            )
            if not valid:
                rejected_rows.append({
                    "address_hex": addr_hex,
                    "geometry_index": index,
                    "geometry": {"helper_kind": geom.get("helper_kind"), "element_type": st,
                                 "dim1": d1, "dim2": d2, "byte_length": byte_length},
                    "reason": "unsupported_storage_or_invalid_unverified_extent",
                    "call_pcs": geom.get("call_pcs") or [],
                    "emitted_to_xml": False,
                })
                continue

            raw = rom_bytes[base:end]
            payload_sha = _sha256(raw)
            distinct_bytes = len(set(raw))
            _, raw_values = _decode(rom_bytes, base, d1 * d2, st)
            axis_signature = [
                (a["role"], a["storage"], a["count"], a["payload_sha256"])
                for a in geom.get("axes") or []
            ]
            geometry_signature_id = _stable_id(
                "geometry", geom.get("helper_kind"), st, d1, d2, payload_sha, axis_signature
            )
            hypothesis = {
                "geometry_id": f"{addr_hex}:G{index:02d}",
                "geometry_signature_id": geometry_signature_id,
                "helper_kind": geom.get("helper_kind"),
                "element_type": st,
                "dim1": d1,
                "dim2": d2,
                "byte_length": byte_length,
                "end_exclusive": end,
                "payload_sha256": payload_sha,
                "distinct_byte_values": distinct_bytes,
                "call_pcs": list(geom.get("call_pcs") or []),
                "call_ids": list(geom.get("call_ids") or []),
                "target_axes": list(geom.get("axes") or []),
                "axes": [],
                "table_name_hypotheses": _label_hypotheses(kb_matches, exemplar_matches, template_report, addr_hex),
                "function_role_hypotheses": [],
                "exact_payload_matches": [],
                "curve_similarity_matches": [],
                "rejected_matches": [],
                "is_target_proof": False,
                "semantic_equivalence_asserted": False,
                "scaling_transfer_applied": False,
            }

            # Exact target bytes + exact geometry: preserve every eligible donor name,
            # including low-variation collisions, but grade low-information matches.
            exact_hits = exact_payload_index.get((payload_sha, st, d1, d2), [])
            eligible_hits = []
            for donor in exact_hits:
                allowed, reason = _source_is_eligible(donor, source_profiles, target_processor, target_aspiration)
                if not allowed:
                    hypothesis["rejected_matches"].append({
                        "source_id": donor.get("source_id"), "name": donor.get("name"), "reason": reason,
                    })
                    continue
                if str(donor.get("source_rom_sha256") or "").lower() == target_sha:
                    continue
                eligible_hits.append(donor)
            exact_names = sorted({str(row.get("name") or "").strip() for row in eligible_hits if row.get("name")})
            donor_rom_count = len({str(row.get("source_rom_sha256") or "") for row in eligible_hits if row.get("source_rom_sha256")})
            exact_tier = (
                "exact_payload_geometry_multi_rom"
                if distinct_bytes >= 4 and donor_rom_count >= 2
                else "exact_payload_geometry_single_rom"
                if distinct_bytes >= 4 and donor_rom_count == 1
                else "low_variation_exact_payload_requires_independent_corroboration"
            )
            for donor in eligible_hits:
                hypothesis["exact_payload_matches"].append({
                    "name": donor.get("name"),
                    "category": donor.get("category"),
                    "source_id": donor.get("source_id"),
                    "source_rom_sha256": donor.get("source_rom_sha256"),
                    "fid": donor.get("fid"),
                    "processor_profile": (
                        donor.get("processor_profile")
                        or (source_profiles.get(str(donor.get("source_id") or "")) or {}).get("processor_profile")
                    ),
                    "authority": donor.get("authority"),
                    "source_address": donor.get("address_hex"),
                    "source_geometry": {"element_type": donor.get("element_type"),
                                        "dim1": donor.get("dim1"), "dim2": donor.get("dim2")},
                    "scaling_proposal": donor.get("scaling"),
                    "scaling_transfer_applied": False,
                    "evidence_tier": exact_tier,
                    "is_target_proof": False,
                    "semantic_equivalence_asserted": False,
                })
            if exact_names:
                exact_payload_hypotheses += 1
                for name in exact_names:
                    hypothesis["table_name_hypotheses"].append({
                        "hypothesis_type": "exact_payload_name",
                        "name": name,
                        "evidence_tier": exact_tier,
                        "source_rom_count": donor_rom_count,
                        "scaling_transfer_applied": False,
                        "is_target_proof": False,
                    })

            # Wider, graded curve-shape exploration. It is an alternative lead, never a
            # name promotion; exact storage/geometry and same processor family still apply.
            if d1 * d2 >= BLUE_SKY_CURVE_MIN_POINTS and distinct_bytes >= BLUE_SKY_CURVE_MIN_DISTINCT_BYTES:
                target_curve = _normalize_curve_16(raw_values or [])
                if target_curve is not None:
                    scored = []
                    for donor in curve_index.get((st, d1, d2), []):
                        if str(donor.get("source_rom_sha256") or "").lower() == target_sha:
                            continue
                        allowed, reason = _source_is_eligible(donor, source_profiles, target_processor, target_aspiration)
                        if not allowed:
                            continue
                        score = _pearson(target_curve, donor.get("curve_norm16") or [])
                        if score is not None and score >= BLUE_SKY_CURVE_MIN_CORRELATION:
                            scored.append((float(score), donor))
                    scored.sort(key=lambda pair: (-pair[0], str(pair[1].get("source_id") or ""), str(pair[1].get("name") or "")))
                    for score, donor in scored[:BLUE_SKY_MAX_CURVE_MATCHES]:
                        hypothesis["curve_similarity_matches"].append({
                            "name": donor.get("name"),
                            "source_id": donor.get("source_id"),
                            "source_rom_sha256": donor.get("source_rom_sha256"),
                            "score": round(score, 6),
                            "evidence_tier": "strong_shape_candidate" if score >= 0.996 else "exploratory_shape_candidate",
                            "scaling_proposal": donor.get("scaling"),
                            "scaling_transfer_applied": False,
                            "is_target_proof": False,
                            "semantic_equivalence_asserted": False,
                        })
                    if scored:
                        curve_hypotheses += len(hypothesis["curve_similarity_matches"])
                        for name in sorted({str(d.get("name") or "") for _, d in scored[:BLUE_SKY_MAX_CURVE_MATCHES] if d.get("name")}):
                            hypothesis["table_name_hypotheses"].append({
                                "hypothesis_type": "curve_shape_name",
                                "name": name,
                                "evidence_tier": "exploratory_curve_shape",
                                "scaling_transfer_applied": False,
                                "is_target_proof": False,
                            })

            # Exact axis vectors are retained as independent hypotheses. The stricter
            # template-library table-family join remains separately visible in the report.
            for axis in geom.get("axes") or []:
                if not axis.get("in_bounds") or not axis.get("payload_sha256"):
                    continue
                axis_key = f"{axis['payload_sha256']}:{axis.get('storage')}:{axis.get('count')}"
                axis_hit = (kb.get("axis_vectors") or {}).get(axis_key)
                if not axis_hit or axis_hit.get("conflict") or axis_hit.get("fi_only") and target_aspiration != "fi":
                    continue
                axis_hypotheses += 1
                hypothesis["axes"].append({
                    "role": axis.get("role"),
                    "target_address_hex": axis.get("address_hex"),
                    "target_storage": axis.get("storage"),
                    "target_count": axis.get("count"),
                    "target_raw_values": axis.get("raw_values"),
                    "name_hypothesis": axis_hit.get("name"),
                    "source_ids": axis_hit.get("sources") or [],
                    "distinct_source_rom_count": axis_hit.get("distinct_rom_count"),
                    "basis": "exact_axis_vector_only_table_family_unproven",
                    "family_gate_satisfied": False,
                    "scaling_proposal": axis_hit.get("scaling"),
                    "scaling_transfer_applied": False,
                    "is_target_proof": False,
                    "semantic_equivalence_asserted": False,
                })

            # Add the strict table-family-approved axis matches as a distinct, stronger tier.
            for match in (template_report or {}).get("axis_matches") or []:
                if str(match.get("target_address_hex") or "").upper() not in {
                    str(a.get("address_hex") or "").upper() for a in geom.get("axes") or []
                }:
                    continue
                hypothesis["axes"].append({
                    "role": match.get("axis_role"),
                    "target_address_hex": match.get("target_address_hex"),
                    "name_hypotheses": match.get("axis_name_variants") or [],
                    "source_evidence": match.get("source_occurrences") or [],
                    "basis": "exact_axis_vector_role_and_table_family",
                    "family_gate_satisfied": True,
                    "scaling_transfer_applied": False,
                    "is_target_proof": False,
                    "semantic_equivalence_asserted": False,
                })

            # Independent function-role matching preserves donor names even when target
            # slot dimensions/storage differ; the mismatch remains explicit and weak.
            for fr_hit in function_role_by_base.get(base, []):
                geometry_status, geometry_differences = _function_geometry_disposition(fr_hit["donor_slot_geometry"], geom)
                near = geometry_status != "exact_slot_geometry"
                function_hypothesis = dict(fr_hit)
                function_hypothesis.update({
                    "hypothesis_type": "function_role_name",
                    "geometry_status": geometry_status,
                    "geometry_differences": geometry_differences,
                    "evidence_tier": "function_role_near_geometry" if near else "function_role_candidate",
                })
                hypothesis["function_role_hypotheses"].append(function_hypothesis)
                hypothesis["table_name_hypotheses"].append({
                    "hypothesis_type": "function_role_name",
                    "name": fr_hit.get("name"),
                    "category": fr_hit.get("category"),
                    "evidence_tier": "function_role_near_geometry" if near else "function_role_candidate",
                    "basis": fr_hit.get("basis"),
                    "geometry_status": geometry_status,
                    "geometry_differences": geometry_differences,
                    "function_similarity": fr_hit.get("function_similarity"),
                    "source_rom_count": 1,
                    "source_evidence": {
                        "source_id": fr_hit.get("source_id"),
                        "source_rom_sha256": fr_hit.get("source_rom_sha256"),
                        "source_function_start": fr_hit.get("source_function_start"),
                        "target_function_start": fr_hit.get("target_function_start"),
                        "target_slot": fr_hit.get("target_slot"),
                        "donor_slot": fr_hit.get("donor_slot"),
                    },
                    "scaling_proposal": fr_hit.get("scaling_proposal"),
                    "scaling_transfer_applied": False,
                    "is_target_proof": False,
                    "semantic_equivalence_asserted": False,
                })

            ncfc_hit = ncfc_by_geom.get((addr_hex, d1, d2, st))
            if ncfc_hit:
                ncfc_cls = str(ncfc_hit.get("match_class") or "TARGET_LOCAL_ONLY")
                if ncfc_cls != "TARGET_LOCAL_ONLY":
                    ncfc_matched_geometries += 1
                if ncfc_cls == "EXACT_PAYLOAD_AND_GEOMETRY":
                    ncfc_exact_geometries += 1
                elif ncfc_cls == "SAME_GEOMETRY_AXIS_AND_VALUE_PATTERN":
                    ncfc_near_geometries += 1
                elif ncfc_cls == "GEOMETRY_AND_LINKED_CFG_OR_LEAD":
                    ncfc_cfg_geometries += 1
                hypothesis["ncfc_match"] = {
                    "fingerprint_id": ncfc_hit.get("fingerprint_id"),
                    "match_class": ncfc_cls,
                    "match_confidence": ncfc_hit.get("match_confidence"),
                    "matched_layers": list(ncfc_hit.get("matched_layers") or []),
                    "contradictions": list(ncfc_hit.get("contradictions") or []),
                    "template_exact_hits": list(ncfc_hit.get("template_exact_hits") or []),
                    "full_geometry_hit": ncfc_hit.get("full_geometry_hit"),
                    "near_motif_hits": list(ncfc_hit.get("near_motif_hits") or []),
                    "cross_rom_cfg": ncfc_hit.get("cross_rom_cfg"),
                    "xml_crosswalk_hit_count": int(ncfc_hit.get("xml_crosswalk_hit_count") or 0),
                    "target_value_pattern": ncfc_hit.get("target_value_pattern"),
                    "is_target_proof": False,
                    "semantic_equivalence_asserted": False,
                    "transfer_applied": False,
                }
                for th in ncfc_hit.get("template_exact_hits") or []:
                    tname = str(th.get("table_name") or "").strip()
                    if tname:
                        hypothesis["table_name_hypotheses"].append({
                            "hypothesis_type": "ncfc_exact_payload_name",
                            "name": tname,
                            "category": th.get("table_category"),
                            "evidence_tier": "exact_payload_geometry_template",
                            "basis": "ncfc_template_exact_payload",
                            "source_rom_count": int(th.get("distinct_donor_images") or 0),
                            "scaling_transfer_applied": False,
                            "is_target_proof": False,
                            "semantic_equivalence_asserted": False,
                        })
                for nm in ncfc_hit.get("near_motif_hits") or []:
                    nname = str(nm.get("table_name") or "").strip()
                    if nname:
                        hypothesis["table_name_hypotheses"].append({
                            "hypothesis_type": "ncfc_near_value_pattern_name",
                            "name": nname,
                            "evidence_tier": "same_geometry_value_pattern",
                            "basis": "ncfc_donor_value_motif_pearson",
                            "score": nm.get("pearson_r"),
                            "payload_changed": bool(nm.get("payload_changed")),
                            "scaling_transfer_applied": False,
                            "is_target_proof": False,
                            "semantic_equivalence_asserted": False,
                        })
                lead_obj = ncfc_hit.get("corpus_lead") or {}
                lead_name = str(lead_obj.get("v22_name") or "").strip()
                if lead_name and ncfc_cls == "GEOMETRY_AND_LINKED_CFG_OR_LEAD":
                    hypothesis["table_name_hypotheses"].append({
                        "hypothesis_type": "ncfc_cfg_corroborated_lead_name",
                        "name": lead_name,
                        "evidence_tier": "ncfc_cfg_or_lead_candidate",
                        "basis": "ncfc_linked_cfg_or_corpus_lead",
                        "scaling_transfer_applied": False,
                        "is_target_proof": False,
                        "semantic_equivalence_asserted": False,
                    })

            for axis in geom.get("axes") or []:
                ax_addr = str(axis.get("address_hex") or "").upper()
                ncfc_ax = ncfc_axis_by_addr.get(ax_addr)
                if ncfc_ax and ncfc_ax.get("axis_hits"):
                    hypothesis["axes"].append({
                        "role": axis.get("role"),
                        "target_address_hex": axis.get("address_hex"),
                        "target_storage": axis.get("storage"),
                        "target_count": axis.get("count"),
                        "name_hypotheses": sorted({
                            str(ah.get("axis_name") or "").strip()
                            for ah in ncfc_ax["axis_hits"] if ah.get("axis_name")
                        }),
                        "axis_template_ids": [ah.get("axis_template_id") for ah in ncfc_ax["axis_hits"]],
                        "basis": "ncfc_exact_axis_vector_template",
                        "family_gate_satisfied": False,
                        "scaling_transfer_applied": False,
                        "is_target_proof": False,
                        "semantic_equivalence_asserted": False,
                    })

            # Deduplicate names from all independent routes without collapsing conflicts.
            names, seen_names = [], set()
            for item in hypothesis["table_name_hypotheses"]:
                key = _name_key(item.get("name"))
                if key and key not in seen_names:
                    seen_names.add(key)
                    names.append(item)
            hypothesis["table_name_hypotheses"] = names
            if len({ _name_key(n.get("name")) for n in names }) > 1:
                name_conflict_count += 1

            for name_item in hypothesis["table_name_hypotheses"]:
                _annotate_hypothesis(
                    name_item, target_sha=target_sha, address_hex=addr_hex,
                    geometry_signature_id=geometry_signature_id,
                )
            for collection, default_type in (
                ("exact_payload_matches", "exact_payload_geometry_match"),
                ("curve_similarity_matches", "curve_shape_match"),
                ("function_role_hypotheses", "function_role_name"),
                ("axes", "axis_vector_match"),
            ):
                for item in hypothesis.get(collection) or []:
                    item.setdefault("hypothesis_type", default_type)
                    _annotate_hypothesis(
                        item, target_sha=target_sha, address_hex=addr_hex,
                        geometry_signature_id=geometry_signature_id,
                    )

            candidate_record["geometry_hypotheses"].append(hypothesis)
            retained_geometry_hypotheses += 1

        if candidate_record["geometry_hypotheses"]:
            candidate_rows.append(candidate_record)

    return {
        "schema": BLUE_SKY_MATCH_SCHEMA,
        "target_rom_sha256": target_sha,
        "target_processor_family": target_processor,
        "target_aspiration": target_aspiration,
        "policy": {
            "purpose": "candidate generation and falsification; not calibration/tuning",
            "all_table_scalings_raw": True,
            "all_axis_scalings_raw": True,
            "donor_scaling_transfer_allowed": False,
            "donor_axis_value_transfer_allowed": False,
            "target_proof_promotion_allowed": False,
            "semantic_equivalence_assertion_allowed": False,
            "curve_min_correlation": BLUE_SKY_CURVE_MIN_CORRELATION,
            "curve_min_points": BLUE_SKY_CURVE_MIN_POINTS,
            "function_role_min_similarity": BLUE_SKY_FUNCTION_MIN_SIMILARITY,
            "curve_min_distinct_bytes": BLUE_SKY_CURVE_MIN_DISTINCT_BYTES,
            "exact_axis_vector_without_table_family_is_hypothesis_only": True,
        },
        "summary": {
            "source_candidate_count": len(catalogue.get("candidates") or []),
            "candidate_count_with_valid_geometry": len(candidate_rows),
            "geometry_hypothesis_count": total_geometry_hypotheses,
            "retained_geometry_hypothesis_count": retained_geometry_hypotheses,
            "rejected_geometry_hypothesis_count": len(rejected_rows),
            "exact_payload_geometry_candidate_count": exact_payload_hypotheses,
            "curve_similarity_match_count": curve_hypotheses,
            "axis_hypothesis_count": axis_hypotheses,
            "candidate_name_conflict_count": name_conflict_count,
            "function_role_hypothesis_count": sum(
                len(geom.get("function_role_hypotheses") or [])
                for candidate in candidate_rows for geom in candidate.get("geometry_hypotheses") or []
            ),
            "near_geometry_function_role_count": sum(
                1 for candidate in candidate_rows
                for geom in candidate.get("geometry_hypotheses") or []
                for item in geom.get("function_role_hypotheses") or []
                if item.get("geometry_status") != "exact_slot_geometry"
            ),
            "ncfc_matched_geometry_count": ncfc_matched_geometries,
            "ncfc_exact_payload_geometry_count": ncfc_exact_geometries,
            "ncfc_near_pattern_geometry_count": ncfc_near_geometries,
            "ncfc_cfg_or_lead_geometry_count": ncfc_cfg_geometries,
        },
        "candidates": candidate_rows,
        "rejected_geometry_hypotheses": rejected_rows,
        "source_kb_deterministic_id": kb.get("deterministic_id"),
        "source_kb_version": kb.get("version"),
        "is_target_proof": False,
        "semantic_equivalence_asserted": False,
    }


def _xml_table_type(helper_kind: str, dim1: int, dim2: int) -> str:
    return "3D" if str(helper_kind).startswith("3D") or (dim1 > 1 and dim2 > 1) else ("2D" if dim1 * dim2 > 1 else "1D")


def _safe_xml_token(value: Any) -> str:
    text = re.sub(r"[^A-Za-z0-9 _.-]+", "_", str(value or ""))
    return re.sub(r"\s+", " ", text).strip(" ._-")[:72] or "Unlabeled"


def _xml_name_alternatives(geom: dict) -> list[str]:
    ranked = []
    for item in geom.get("table_name_hypotheses") or []:
        name = str(item.get("name") or "").strip()
        tier = str(item.get("evidence_tier") or "")
        if not name:
            continue
        # Low-variation exact payload matches stay in the ledger; they do not label XML
        # unless independently supported by at least two donor ROMs.
        if tier == "low_variation_exact_payload_requires_independent_corroboration" and _int(item.get("source_rom_count"), 0) < 2:
            continue
        rank = (
            0 if item.get("is_target_proof") else
            1 if tier in ("exact_payload_geometry_multi_rom", "exact_payload_geometry_template") else
            2 if tier == "function_role_candidate" else
            3 if ("curve" in tier or tier in (
                "function_role_near_geometry", "same_geometry_value_pattern", "ncfc_cfg_or_lead_candidate"
            )) else
            4
        )
        ranked.append((rank, name))
    out, seen = [], set()
    for _, name in sorted(ranked, key=lambda pair: (pair[0], pair[1].casefold())):
        key = _name_key(name)
        if key in seen:
            continue
        seen.add(key)
        out.append(name)
        if len(out) >= BLUE_SKY_MAX_XML_NAME_ALTERNATIVES:
            break
    return out or ["Unresolved raw candidate"]


def _add_raw_axis(parent: ET.Element, *, name: str, role: str, address_hex: Optional[str],
                  storage: str, count: int, values: Optional[list[int]],
                  declared_scalings: dict) -> None:
    if storage not in RAW_SCALINGS or count <= 0:
        return
    axis_type = "X Axis" if role == "axis1" and parent.attrib.get("type") == "3D" else "Y Axis"
    axis_name = f"BSKY {name} ({axis_type}; raw; role unverified)"
    attrs = {
        "name": axis_name,
        "type": axis_type,
        "scaling": RAW_SCALINGS[storage]["name"],
        "storagetype": storage,
        "endian": "big",
        "sizex" if axis_type == "X Axis" else "sizey": str(count),
    }
    if address_hex:
        attrs["storageaddress"] = address_hex
    axis_el = ET.SubElement(parent, "table", attrs)
    _append_inline_scaling(axis_el, attrs["scaling"], declared_scalings)
    if not address_hex:
        for value in (values or list(range(count))):
            item = ET.SubElement(axis_el, "data")
            item.text = str(value)


EM43A_UPREV_KNOWN_GOOD_LAYOUTS = {
    "uprev_scalar_blk_16b": ("uint8", 16, 1),
    "uprev_scalar_blk_14b": ("uint8", 14, 1),
    "engine_op_curve_64x1_u16": ("uint16", 64, 1),
    "op_corr_map_8x8_u8": ("uint8", 8, 8),
    "throttle_map_16x16_u16_a": ("uint16", 16, 16),
    "throttle_map_16x16_u16_b": ("uint16", 16, 16),
    "engine_op_map_16x16_u16": ("uint16", 16, 16),
    "fuel_comp_map_16x16_u8": ("uint8", 16, 16),
    "uprev_scalar_u16_a": ("uint16", 1, 1),
    "uprev_scalar_u16_b": ("uint16", 1, 1),
    "uprev_scalar_u16_mid": ("uint16", 1, 1),
    "uprev_scalar_u16_c": ("uint16", 1, 1),
    "uprev_scalar_blk_4b": ("uint8", 4, 1),
    "engine_op_curve_16x1_u8": ("uint8", 16, 1),
    "engine_op_map_8x8_u16": ("uint16", 8, 8),
}
EM43A_UPREV_TARGET_ROM_SHA256 = "a5df3efd5425442362184664be3daeb107d66509bd4b6a3019d0127270b361ca"
EM43A_UPREV_TARGET_FID = "6CMCAZNP2"
EM43A_UPREV_PAGE_BASE = 0x0C0000


def build_em43a_uprev_calibration_anchors(
    rom_bytes: bytes,
    slot_specs: list[dict],
    *,
    page_base: int = EM43A_UPREV_PAGE_BASE,
) -> list[dict]:
    """Build diagnostic-only labels for known-good OEM and UpRev mirror placements.

    The returned rows are evaluation anchors only. They must never be supplied to
    candidate generation, geometry inference, filtering, or XML serialization.
    """
    grouped: dict[tuple[int, int], dict] = {}
    lengths_by_offset: dict[int, int] = {}
    for spec in slot_specs:
        label = str(spec.get("label") or "")
        layout = EM43A_UPREV_KNOWN_GOOD_LAYOUTS.get(label)
        if layout is None:
            raise ValueError(f"Unknown EM43A UpRev known-good slot label: {label!r}")
        storage, dim1, dim2 = layout
        width = _STORAGE_FORMATS.get(storage, (None, 0))[1]
        byte_length = int(spec.get("byte_length") or 0)
        bank_offset = int(spec.get("bank_offset") or 0)
        source_addr = int(spec.get("em43a_stock_addr") or 0)
        expected_hash = str(spec.get("sha256") or "").lower()
        if width <= 0 or dim1 <= 0 or dim2 <= 0 or dim1 * dim2 * width != byte_length:
            raise ValueError(f"UpRev slot {label} has inconsistent declared extent/layout")
        if len(expected_hash) != 64 or any(ch not in "0123456789abcdef" for ch in expected_hash):
            raise ValueError(f"UpRev slot {label} has an invalid source SHA-256")
        prior_length = lengths_by_offset.get(bank_offset)
        if prior_length is not None and prior_length != byte_length:
            raise ValueError(f"Conflicting extents point to UpRev page slot +0x{bank_offset:X}")
        lengths_by_offset[bank_offset] = byte_length

        source_end = source_addr + byte_length
        if source_addr < 0 or source_end > len(rom_bytes):
            raise ValueError(
                f"UpRev OEM source {label} is outside decoded ROM: "
                f"[0x{source_addr:X},0x{source_end:X})"
            )
        source_bytes = rom_bytes[source_addr:source_end]
        source_hash = _sha256(source_bytes)
        source_placement = {
            "label": label,
            "stock_source_address": f"0x{source_addr:06X}",
            "bank_offset": bank_offset,
            "byte_length": byte_length,
            "source_payload_sha256": expected_hash,
            "observed_target_source_sha256": source_hash,
            "payload_comparison_status": (
                "exact_payload_match" if source_hash == expected_hash else "payload_differs"
            ),
            "shared_with_prev": bool(spec.get("shared_with_prev")),
        }

        key = (bank_offset, byte_length)
        row = grouped.get(key)
        if row is None:
            target_offset = page_base + bank_offset
            end = target_offset + byte_length
            if target_offset < 0 or end > len(rom_bytes):
                raise ValueError(
                    f"UpRev mirror slot {label} is outside decoded ROM: "
                    f"[0x{target_offset:X},0x{end:X})"
                )
            target_bytes = rom_bytes[target_offset:end]
            target_hash = _sha256(target_bytes)
            row = {
                "label": label,
                "source_labels": [],
                "storage": storage,
                "dim1": dim1,
                "dim2": dim2,
                "byte_length": byte_length,
                "bank_offset": bank_offset,
                "target_file_offset": target_offset,
                "address_hex": f"0x{target_offset:06X}",
                "placement_kind": "mirror_page",
                "mirror_address_hex": f"0x{target_offset:06X}",
                "target_payload_sha256": target_hash,
                "expected_source_payload_sha256": expected_hash,
                "payload_comparison_status": (
                    "exact_payload_match" if target_hash == expected_hash else "payload_differs"
                ),
                "uniform_payload": len({
                    value[0] for value in struct.iter_unpack(_STORAGE_FORMATS[storage][0], target_bytes)
                }) <= 1,
                "source_placements": [],
                "source_placement_count": 0,
                "source_origin_count": 0,
                "evidence_class": "uprev_known_positive_calibration_anchor",
                "xml_policy": "diagnostic_only_never_injected",
                "semantic_equivalence_asserted": False,
                "is_target_proof": False,
            }
            grouped[key] = row
        else:
            if (row["storage"], row["dim1"], row["dim2"]) != layout:
                raise ValueError(f"Conflicting layouts point to UpRev page slot +0x{bank_offset:X}")
            if row["expected_source_payload_sha256"] != expected_hash:
                raise ValueError(f"Conflicting source payload hashes point to UpRev page slot +0x{bank_offset:X}")
            row["shared_page_slot"] = True

        row["source_placements"].append(source_placement)
        row["source_labels"].append(label)

    mirror_rows = []
    source_rows = []
    for row in sorted(grouped.values(), key=lambda item: item["target_file_offset"]):
        row["source_placements"].sort(key=lambda item: (item["stock_source_address"], item["label"]))
        row["source_labels"] = sorted(row["source_labels"])
        row["source_addresses"] = [item["stock_source_address"] for item in row["source_placements"]]
        row["source_origin_count"] = len(row["source_placements"])
        row["shared_page_slot"] = row["source_origin_count"] > 1
        mirror_rows.append(row)

        for origin in row["source_placements"]:
            source_offset = int(origin["stock_source_address"], 16)
            source_length = int(origin["byte_length"])
            source_bytes = rom_bytes[source_offset:source_offset + source_length]
            source_rows.append({
                "label": origin["label"],
                "source_labels": [origin["label"]],
                "storage": row["storage"],
                "dim1": row["dim1"],
                "dim2": row["dim2"],
                "byte_length": source_length,
                "bank_offset": row["bank_offset"],
                "target_file_offset": source_offset,
                "address_hex": origin["stock_source_address"],
                "placement_kind": "oem_source",
                "source_address_hex": origin["stock_source_address"],
                "mirror_address_hex": row["address_hex"],
                "target_payload_sha256": _sha256(source_bytes),
                "expected_source_payload_sha256": origin["source_payload_sha256"],
                "payload_comparison_status": origin["payload_comparison_status"],
                "uniform_payload": len({
                    value[0] for value in struct.iter_unpack(_STORAGE_FORMATS[row["storage"]][0], source_bytes)
                }) <= 1,
                "source_placements": [origin],
                "source_placement_count": 1,
                "source_origin_count": 1,
                "evidence_class": "uprev_known_positive_calibration_anchor",
                "xml_policy": "diagnostic_only_never_injected",
                "semantic_equivalence_asserted": False,
                "is_target_proof": False,
            })

    return sorted(
        source_rows + mirror_rows,
        key=lambda item: (item["target_file_offset"], item["placement_kind"], item["label"]),
    )


def generate_blue_sky_xml(
    hypotheses: dict,
    *,
    rom_bytes: bytes,
    metadata: dict,
    include_scalars: bool = True,
    scalar_candidates: Optional[list[dict]] = None,
) -> tuple[str, list[dict]]:
    """Emit only scanner-discovered Blue-Sky hypotheses and scalar candidates."""
    root = ET.Element("roms")
    rom_el = ET.SubElement(root, "rom")
    rid = ET.SubElement(rom_el, "romid")
    fid = str(metadata.get("fid") or "UNKNOWN_ECU")
    cpu = str(metadata.get("fid_cpu") or "SH7058")
    fid_addr = metadata.get("fid_addr")
    fields = {
        "xmlid": f"BLUE_SKY_{fid}_{hypotheses.get('target_rom_sha256', '')[:8]}",
        "internalidaddress": f"0x{int(fid_addr):05X}" if fid_addr is not None else "0x00000",
        "internalidstring": fid, "ecuid": fid, "make": "Nissan",
        "model": "SH705x_BLUE_SKY_EXPERIMENTAL",
        "memmodel": cpu, "endian": "Big",
        "filesize": f"{len(rom_bytes) // 1024}kb",
    }
    for key, value in fields.items():
        child = ET.SubElement(rid, key)
        child.text = str(value)
    rom_el.append(ET.Comment(
        " BLUE-SKY EXPERIMENTAL CANDIDATE DEFINITIONS — NOT FOR ECU TUNING. "
        "All table/axis scalings are raw identity; competing interpretations are in the "
        "companion hypotheses JSON. No donor scaling, physical units, or target proof is transferred. "
    ))

    emitted: list[dict] = []
    used_names: set[str] = set()
    declared_scalings = {name: dict(spec) for name, spec in _RAW_SCALINGS_BY_NAME.items()}
    for candidate in hypotheses.get("candidates") or []:
        addr_hex = str(candidate.get("address_hex") or "")
        for geom in candidate.get("geometry_hypotheses") or []:
            st = str(geom.get("element_type") or "").lower()
            if st not in RAW_SCALINGS:
                continue
            d1, d2 = int(geom.get("dim1") or 0), int(geom.get("dim2") or 0)
            dim_total = d1 * d2
            t_type = _xml_table_type(str(geom.get("helper_kind") or ""), d1, d2)
            names = _xml_name_alternatives(geom)
            for alt_index, proposed_name in enumerate(names, 1):
                stem = _safe_xml_token(proposed_name)
                base_name = f"BSKY {addr_hex} G{geom.get('geometry_id', '').split(':G')[-1]} H{alt_index:02d} {stem}"
                final_name = base_name
                suffix = 2
                while final_name.casefold() in used_names:
                    final_name = f"{base_name} #{suffix}"
                    suffix += 1
                used_names.add(final_name.casefold())
                attrs = {
                    "name": final_name,
                    "category": BLUE_SKY_CATEGORY,
                    "type": t_type,
                    "scaling": RAW_SCALINGS[st]["name"],
                    "storageaddress": addr_hex,
                    "storagetype": st,
                    "endian": "big",
                }
                if t_type == "3D":
                    attrs["sizex"], attrs["sizey"] = str(d1), str(d2)
                elif t_type == "2D":
                    attrs["sizey"] = str(dim_total)
                else:
                    attrs["sizex"], attrs["sizey"] = "1", "1"
                table_el = ET.SubElement(rom_el, "table", attrs)
                _append_inline_scaling(table_el, attrs["scaling"], declared_scalings)

                has_x, has_y = False, False
                target_axes_list = geom.get("target_axes")
                if target_axes_list is None:
                    target_axes_list = geom.get("axes") or []
                for axis in target_axes_list:
                    if not axis.get("in_bounds") or axis.get("storage") not in RAW_SCALINGS:
                        continue
                    role = str(axis.get("role") or "")
                    if role == "axis1" and t_type == "3D":
                        if has_x:
                            continue
                        has_x = True
                    else:
                        if t_type == "2D" and has_y:
                            continue
                        if t_type == "3D" and has_y:
                            continue
                        has_y = True
                    _add_raw_axis(
                        table_el,
                        name=f"{addr_hex} {role}",
                        role=role,
                        address_hex=axis.get("address_hex"),
                        storage=str(axis.get("storage")),
                        count=int(axis.get("count") or 0),
                        values=axis.get("raw_values"),
                        declared_scalings=declared_scalings,
                    )
                if t_type == "3D" and not has_x:
                    _add_raw_axis(
                        table_el, name=f"{addr_hex} sample index X", role="axis1",
                        address_hex=None, storage="uint16", count=d1, values=list(range(d1)),
                        declared_scalings=declared_scalings,
                    )
                if t_type in ("2D", "3D") and not has_y:
                    y_count = d2 if t_type == "3D" else dim_total
                    _add_raw_axis(
                        table_el, name=f"{addr_hex} sample index Y", role="axis2",
                        address_hex=None, storage="uint16", count=y_count, values=list(range(y_count)),
                        declared_scalings=declared_scalings,
                    )
                ncfc_m = geom.get("ncfc_match") or {}
                emitted.append({
                    "xml_name": final_name, "address_hex": addr_hex,
                    "geometry_id": geom.get("geometry_id"),
                    "candidate_id": candidate.get("candidate_id"),
                    "candidate_kind": candidate.get("candidate_kind") or "helper_candidate",
                    "discovery_class": candidate.get("discovery_class") or "HELPER_CALL",
                    "discovery_evidence": candidate.get("discovery_evidence"),
                    "proposed_name": proposed_name,
                    "scaling": RAW_SCALINGS[st]["name"],
                    "axis_scalings": "raw_identity_only",
                    "name_hypothesis_count": len(geom.get("table_name_hypotheses") or []),
                    "ncfc_match_class": ncfc_m.get("match_class"),
                    "ncfc_matched_layers": list(ncfc_m.get("matched_layers") or []),
                    "semantic_equivalence_asserted": False,
                    "is_target_proof": False,
                })

    if include_scalars:
        for scalar in scalar_candidates or []:
            addr = _int(scalar.get("address"))
            st = str(scalar.get("inferred_storage") or "uint16").lower()
            if addr is None or st not in RAW_SCALINGS or addr < 0 or addr + RAW_SCALINGS[st].get("width_bytes", (1 if st in ("uint8", "int8") else 2)) > len(rom_bytes):
                continue
            addr_hex = str(scalar.get("address_hex") or f"0x{addr:05X}").upper()
            name = f"BSKY {addr_hex} scalar candidate {scalar.get('usage_class') or 'unclassified'}"
            if name.casefold() in used_names:
                continue
            used_names.add(name.casefold())
            attrs = {
                "name": name, "category": BLUE_SKY_CATEGORY, "type": "1D",
                "scaling": RAW_SCALINGS[st]["name"], "storageaddress": addr_hex,
                "storagetype": st, "endian": "big", "sizex": "1", "sizey": "1",
            }
            node = ET.SubElement(rom_el, "table", attrs)
            _append_inline_scaling(node, attrs["scaling"], declared_scalings)
            emitted.append({
                "xml_name": name, "address_hex": addr_hex,
                "scaling": RAW_SCALINGS[st]["name"], "semantic_equivalence_asserted": False,
                "is_target_proof": False, "candidate_kind": "scalar_candidate",
            })

    ET.indent(root, space="  ")
    xml_text = '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n"
    return xml_text, emitted




def append_raw_definition_backdrop(
    blue_sky_xml: str,
    baseline_definition_xml: str,
    rom_bytes: bytes,
) -> tuple[str, dict, list[dict]]:
    """Add bounded single-cell raw objects found by Full but absent from Blue-Sky.

    This keeps the research XML from losing structural scalar addresses merely
    because its independent scalar hypothesis provider uses a different path.
    The Full XML's semantic names, units and conversions are never copied.
    """
    try:
        root = ET.fromstring(blue_sky_xml)
        baseline_root = ET.fromstring(baseline_definition_xml)
    except ET.ParseError as exc:
        raise ValueError(f"Cannot merge raw definition backdrop: {exc}") from exc

    rom_el = root.find("./rom")
    baseline_rom = baseline_root.find("./rom")
    if rom_el is None or baseline_rom is None:
        raise ValueError("Both research and baseline XML must contain ./rom")

    existing = {
        str(t.attrib.get("storageaddress") or "").strip().upper()
        for t in rom_el.findall("./table")
    }
    additions: list[dict] = []
    for source in baseline_rom.findall("./table"):
        address = str(source.attrib.get("storageaddress") or "").strip().upper()
        if not address or address in existing:
            continue
        if source.attrib.get("type") != "1D" or source.findall("./table"):
            continue
        size_x = _int(source.attrib.get("sizex"), 1) or 0
        size_y = _int(source.attrib.get("sizey"), 1) or 0
        if size_x != 1 or size_y != 1:
            continue
        storage = str(source.attrib.get("storagetype") or "uint16").strip().lower()
        scale = RAW_SCALINGS.get(storage)
        width = _STORAGE_FORMATS.get(storage, (None, 0))[1]
        if scale is None or width <= 0:
            continue
        try:
            offset = int(address, 16)
        except ValueError:
            continue
        end = offset + width
        if offset < 0 or end > len(rom_bytes):
            continue

        name = f"BSKY {address} supplemental raw scalar"
        table = ET.SubElement(rom_el, "table", {
            "name": name,
            "category": BLUE_SKY_CATEGORY,
            "type": "1D",
            "scaling": scale["name"],
            "storageaddress": address,
            "storagetype": storage,
            "endian": str(source.attrib.get("endian") or "big"),
            "sizex": "1",
            "sizey": "1",
        })
        _append_inline_scaling(table, scale["name"], _RAW_SCALINGS_BY_NAME)
        existing.add(address)
        additions.append({
            "storageaddress": address,
            "xml_name": name,
            "object_type": "1D",
            "storagetype": storage,
            "sizex": 1,
            "sizey": 1,
            "byte_length": width,
            "basis": "bounded single-cell object present in Full definition but absent from Blue-Sky scalar candidates",
            "source_full_xml_name": source.attrib.get("name"),
            "source_full_category": source.attrib.get("category"),
            "source_semantics_copied": False,
            "raw_identity_scaling": True,
            "is_target_proof": False,
        })

    if additions:
        ET.indent(root, space="  ")
    merged = ET.tostring(root, encoding="utf-8", xml_declaration=True).decode("utf-8")
    validation = validate_romraider_xml(
        merged, rom_size=len(rom_bytes), rom_bytes=rom_bytes,
        require_complete_axes=True, require_inline_scaling=True,
    )
    if not validation.get("valid"):
        raise ValueError(
            "Exploratory XML failed validation after Full raw backdrop merge: "
            + json.dumps(validation.get("errors") or [], sort_keys=True)
        )
    return merged, validation, additions



def _calibration_address(value: Any) -> Optional[int]:
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value, 16) if value.lower().startswith("0x") else int(value)
        except ValueError:
            return None
    return None


def build_blue_sky_calibration_trace(
    *,
    anchors: list[dict],
    catalogue: dict,
    hypotheses: dict,
    emitted: list[dict],
    xml_text: str,
    rom_bytes: bytes,
    metadata: dict,
    context: Optional[dict] = None,
) -> dict:
    """Evaluate known-positive labels against outputs after discovery; never feeds the scanner."""
    ctx = dict(context or {})
    target_sha = _sha256(rom_bytes)
    expected_sha = str(ctx.get("expected_target_rom_sha256") or target_sha).lower()
    source_sha = _sha256(Path(__file__).read_bytes())
    catalogue_sha = _sha256(json.dumps(
        catalogue, sort_keys=True, separators=(",", ":"), default=str
    ).encode("utf-8"))
    hypothesis_sha = _sha256(json.dumps(
        hypotheses, sort_keys=True, separators=(",", ":"), default=str
    ).encode("utf-8"))
    xml_sha = _sha256(xml_text.encode("utf-8"))

    def _hits(rows: list[dict], address: int, fields: tuple[str, ...]) -> list[dict]:
        return [
            row for row in rows
            if any(_calibration_address(row.get(field)) == address for field in fields)
        ]

    helpers = list(catalogue.get("candidates") or [])
    observations = list(catalogue.get("observations") or [])
    scalars = list(catalogue.get("scalar_candidates") or [])
    direct_candidates = list(catalogue.get("direct_reader_candidates") or [])
    direct_observations = list(catalogue.get("direct_reader_observations") or [])
    semantic = list(hypotheses.get("candidates") or [])
    try:
        xml_root = ET.fromstring(xml_text)
        xml_addresses = {
            _calibration_address(row.attrib.get("storageaddress"))
            for row in xml_root.findall("./rom/table")
        }
        xml_addresses.discard(None)
    except ET.ParseError:
        xml_addresses = set()

    alias = ctx.get("address_alias_map") or {}
    alias_ranges = []
    for row in (alias.get("aliases") or []):
        start = _calibration_address(row.get("backing_start"))
        length = _calibration_address(row.get("length"))
        if start is not None and length is not None:
            delta = _calibration_address(row.get("rom_ea_to_file_offset_delta"))
            alias_ranges.append({
                "alias_id": str(row.get("id") or ""),
                "backing_start": start,
                "backing_end_exclusive": start + length,
                "backing_space": str(row.get("backing_space") or "unknown"),
                "rom_ea_to_file_offset_delta": delta,
                "rom_ea_to_file_offset_delta_explicit": bool(row.get("rom_ea_to_file_offset_delta_explicit")),
            })

    results = []
    for anchor in anchors:
        address = _calibration_address(anchor.get("target_file_offset"))
        if address is None:
            address = _calibration_address(anchor.get("address"))
        if address is None:
            continue
        size = _calibration_address(anchor.get("byte_length"))
        end = address + size if size is not None else None
        payload = rom_bytes[address:end] if size and address >= 0 and end <= len(rom_bytes) else b""
        payload_sha = _sha256(payload) if payload else None
        expected_payload_sha = str(
            anchor.get("expected_source_payload_sha256")
            or (anchor.get("source_placements") or [{}])[0].get("source_payload_sha256")
            or ""
        ).lower()
        recorded_target_payload_sha = str(anchor.get("target_payload_sha256") or "").lower()
        payload_match = bool(payload_sha and expected_payload_sha and payload_sha == expected_payload_sha)
        recorded_target_hash_match = bool(
            payload_sha and recorded_target_payload_sha and payload_sha == recorded_target_payload_sha
        )

        helper_hits = _hits(helpers, address, ("base", "file_offset", "address"))
        observation_hits = _hits(observations, address, ("base", "table", "file_offset", "address"))
        scalar_hits = _hits(scalars, address, ("address", "base", "file_offset"))
        semantic_hits = _hits(semantic, address, ("address", "base", "file_offset"))
        duplicate_hits = [
            row for row in semantic_hits
            if row.get("candidate_kind") == "exact_payload_duplicate"
        ]
        reader_candidate_hits = [
            row for row in semantic_hits
            if row.get("candidate_kind") == "direct_reader_candidate"
        ]
        reader_sample_hits = [
            row for row in semantic_hits
            if row.get("candidate_kind") == "reader_sample_occurrence_candidate"
        ]
        reader_index_window_hits = [
            row for row in semantic_hits
            if row.get("candidate_kind") in (
                "reader_index_window_occurrence_candidate",
                "reader_index_prefix_cluster_candidate",
            )
        ]
        semantic_context_hits = []
        semantic_context_hypothesis_count = 0
        for candidate_row in semantic_hits:
            candidate_hypothesis_count = 0
            for geometry_row in (candidate_row.get("geometry_hypotheses") or []):
                candidate_hypothesis_count += sum(
                    len(geometry_row.get(field) or [])
                    for field in (
                        "table_name_hypotheses",
                        "function_role_hypotheses",
                        "curve_similarity_matches",
                        "exact_payload_matches",
                    )
                )
            if candidate_hypothesis_count:
                semantic_context_hits.append(candidate_row)
                semantic_context_hypothesis_count += candidate_hypothesis_count
        semantic_candidate_kinds = sorted({
            str(row.get("candidate_kind") or "helper_candidate")
            for row in semantic_hits
        })
        emitted_hits = _hits(emitted, address, ("address_hex", "storageaddress", "address"))
        emitted_candidate_kinds = sorted({
            str(row.get("candidate_kind") or "helper_candidate")
            for row in emitted_hits
        })
        reader_discovery = hypotheses.get("direct_reader_candidate_discovery") or {}
        reader_sample_discovery = hypotheses.get("reader_sample_occurrence_discovery") or {}
        reader_index_discovery = hypotheses.get("reader_index_window_occurrence_discovery") or {}
        reader_root_hits = [
            row for row in (reader_discovery.get("roots") or [])
            if _calibration_address(row.get("base")) == address
        ]
        reader_rejections = [
            row for row in (reader_discovery.get("rejected") or [])
            if _calibration_address(row.get("object_base")) == address
        ]
        reader_rejection_reason = (
            str(reader_rejections[0].get("reason_code"))
            if reader_rejections else None
        )
        reader_candidate_discovery_enabled = bool(
            (reader_discovery.get("configuration") or {}).get("enabled")
        )
        duplicate_expansion_enabled = bool(
            (hypotheses.get("summary") or {}).get("payload_duplicate_expansion_enabled")
        )
        anchor_address_space = str(anchor.get("address_space") or "file_offset")
        anchor_end = address + size if size is not None and size > 0 else address + 1
        direct_file_offset_base_hits = [
            row for row in direct_candidates
            if str(row.get("address_space") or "") == anchor_address_space
            and any(
                _calibration_address(row.get(field)) == address
                for field in ("object_base", "file_offset", "address")
            )
        ]
        direct_file_offset_effective_hits = [
            row for row in direct_observations
            if str(row.get("address_space") or "") == anchor_address_space
            and (
                (lambda ea, width: ea is not None and ea < anchor_end and address < ea + width)(
                    _calibration_address(row.get("effective_ea")),
                    max(_calibration_address(row.get("element_width_bytes")) or 1, 1),
                )
            )
        ]
        direct_unjoined_numeric_hits = [
            row for row in direct_candidates + direct_observations
            if str(row.get("address_space") or "") != anchor_address_space
            and (
                _calibration_address(row.get("object_base")) == address
                or (
                    (lambda ea, width: ea is not None and ea < anchor_end and address < ea + width)(
                        _calibration_address(row.get("effective_ea")),
                        max(_calibration_address(row.get("element_width_bytes")) or 1, 1),
                    )
                )
            )
        ]
        direct_hits = direct_file_offset_base_hits + direct_file_offset_effective_hits
        direct_inventory_meta = dict(ctx.get("direct_reader_inventory") or {})
        direct_inventory_available = bool(direct_inventory_meta) or bool(direct_candidates or direct_observations)
        alias_rows = []
        incomparable_alias_rows = []
        for alias_range in alias_ranges:
            backing_space = alias_range["backing_space"]
            backing_start = alias_range["backing_start"]
            backing_end = alias_range["backing_end_exclusive"]
            delta = alias_range["rom_ea_to_file_offset_delta"]
            mapping_basis = None
            compare_start, compare_end = backing_start, backing_end
            if backing_space.casefold() == anchor_address_space.casefold():
                mapping_basis = "same_address_space"
            elif (
                anchor_address_space == "file_offset"
                and backing_space.casefold() == "rom_ea"
                and delta is not None
                and alias_range["rom_ea_to_file_offset_delta_explicit"]
            ):
                # The map explicitly declares file_offset = ROM_EA + delta.
                compare_start += delta
                compare_end += delta
                mapping_basis = "explicit_rom_ea_to_file_offset_delta"
            else:
                incomparable_alias_rows.append({
                    "alias_id": alias_range["alias_id"],
                    "backing_space": backing_space,
                    "anchor_address_space": anchor_address_space,
                    "reason": "no_explicit_address_space_translation",
                })
                continue
            if compare_start <= address < compare_end:
                alias_rows.append({
                    "alias_id": alias_range["alias_id"],
                    "backing_space": backing_space,
                    "backing_start": f"0x{backing_start:06X}",
                    "backing_end_exclusive": f"0x{backing_end:06X}",
                    "anchor_space_start": f"0x{compare_start:06X}",
                    "anchor_space_end_exclusive": f"0x{compare_end:06X}",
                    "translation_basis": mapping_basis,
                    "rom_ea_to_file_offset_delta": delta,
                })
        axis_count = sum(
            len(row.get("axis_links") or [])
            + len(row.get("axis1_variants") or [])
            + len(row.get("axis2_variants") or [])
            for row in helper_hits
        )
        geometry_count = sum(len(row.get("geometry_hypotheses") or []) for row in semantic_hits)

        stages = [
            {
                "stage": "input_identity_decode",
                "outcome": "observed" if target_sha == expected_sha else "filtered",
                "reason_code": "target_sha_matches_fixture" if target_sha == expected_sha else "target_sha_mismatch",
                "reason_confidence": "proven",
                "evidence_refs": ["decoded_rom_sha256", "anchor_manifest.target_decoded_rom_sha256"],
                "details": {
                    "decoded_rom_sha256": target_sha,
                    "expected_target_rom_sha256": expected_sha,
                    "fid": str(metadata.get("fid") or ""),
                    "fid_cpu": str(metadata.get("fid_cpu") or ""),
                    "observed_target_payload_sha256": payload_sha,
                    "expected_uprev_payload_sha256": expected_payload_sha or None,
                    "recorded_target_payload_sha256": recorded_target_payload_sha or None,
                    "payload_match_to_uprev_expected": payload_match if payload_sha and expected_payload_sha else None,
                    "recorded_target_hash_match": recorded_target_hash_match if payload_sha and recorded_target_payload_sha else None,
                    "extent_in_bounds": bool(payload),
                },
            },
            {
                "stage": "address_space_alias_resolution",
                "outcome": "observed" if alias_rows else ("not_applicable" if not alias.get("alias_map_id") else "not_observed"),
                "reason_code": "anchor_within_alias_backing_extent" if alias_rows else ("no_alias_map_configured" if not alias.get("alias_map_id") else "anchor_outside_alias_backing_extent"),
                "reason_confidence": "proven",
                "evidence_refs": ["run_manifest.address_alias_map", "address_alias_resolution"],
                "details": {
                    "alias_map_id": alias.get("alias_map_id"),
                    "alias_map_sha256": alias.get("file_sha256"),
                    "anchor_address_space": anchor_address_space,
                    "matching_backing_ranges": alias_rows,
                    "incomparable_alias_ranges": incomparable_alias_rows,
                    "interpretation": "only same-space ranges or the alias row's explicit rom_ea_to_file_offset_delta are used; no global ROM-EA/file-offset identity is asserted",
                },
            },
            {
                "stage": "helper_cfg_direct_observation",
                "outcome": "observed" if observation_hits else "missing",
                "reason_code": "helper_observation_present" if observation_hits else "no_helper_observation_at_anchor",
                "reason_confidence": "proven",
                "evidence_refs": ["catalogue.observations", "scan_export.calls"],
                "details": {
                    "candidate_root_count": len(helper_hits),
                    "observation_count": len(observation_hits),
                    "call_pcs": sorted({
                        int(row["call_pc"]) for row in observation_hits
                        if isinstance(row.get("call_pc"), int)
                    }),
                },
            },
            {
                "stage": "direct_reader_scalar_data_use",
                "outcome": "observed" if scalar_hits else "missing",
                "reason_code": "scalar_candidate_present" if scalar_hits else "no_scalar_candidate_at_anchor",
                "reason_confidence": "proven",
                "evidence_refs": ["catalogue.scalar_candidates"],
                "details": {
                    "scalar_candidate_count": len(scalar_hits),
                    "scalar_usage_classes": sorted({str(row.get("usage_class") or "") for row in scalar_hits}),
                    "direct_reader_inventory": {
                        "candidate_count": len(direct_candidates),
                        "observation_count": len(direct_observations),
                        "mapped_file_offset_candidate_base_hits": len(direct_file_offset_base_hits),
                        "mapped_file_offset_effective_read_hits": len(direct_file_offset_effective_hits),
                        "numeric_coincidences_unjoined": len(direct_unjoined_numeric_hits),
                        "anchor_address_space": anchor_address_space,
                        "reader_candidate_address_spaces": sorted({
                            str(row.get("address_space") or "unknown")
                            for row in direct_candidates + direct_observations
                        }),
                        "global_translation_asserted": False,
                    },
                },
            },
            {
                "stage": "direct_reader_inventory",
                "outcome": (
                    "observed" if direct_hits else
                    "not_observed" if direct_inventory_available else "not_run"
                ),
                "reason_code": (
                    "explicit_file_offset_direct_reader_evidence_present" if direct_hits else
                    "no_file_offset_direct_reader_evidence_at_anchor" if direct_inventory_available else
                    "direct_reader_inventory_not_supplied"
                ),
                "reason_confidence": "proven",
                "evidence_refs": [
                    "catalogue.direct_reader_candidates",
                    "catalogue.direct_reader_observations",
                    "run_manifest.address_alias_map",
                ],
                "details": {
                    **direct_inventory_meta,
                    "mapped_file_offset_candidate_base_hits": len(direct_file_offset_base_hits),
                    "mapped_file_offset_effective_read_hits": len(direct_file_offset_effective_hits),
                    "unjoined_numeric_coincidences": len(direct_unjoined_numeric_hits),
                    "matched_reader_pcs": sorted({
                        _calibration_address(row.get("reader_pc"))
                        for row in direct_file_offset_base_hits + direct_file_offset_effective_hits
                        if _calibration_address(row.get("reader_pc")) is not None
                    }),
                    "reader_candidate_address_spaces": sorted({
                        str(row.get("address_space") or "unknown")
                        for row in direct_candidates + direct_observations
                    }),
                    "anchor_address_space": anchor_address_space,
                    "numeric_address_coincidence_is_not_translation": True,
                },
            },
            {
                "stage": "direct_reader_candidate_formation",
                "outcome": (
                    "observed" if reader_candidate_hits or reader_root_hits else
                    "filtered" if reader_rejection_reason else
                    "not_applicable" if helper_hits else
                    "missing" if reader_candidate_discovery_enabled else "not_run"
                ),
                "reason_code": (
                    "alias_mapped_scalar_candidate_created" if reader_candidate_hits else
                    "alias_mapped_sparse_reader_root_retained_without_geometry" if reader_root_hits else
                    reader_rejection_reason if reader_rejection_reason else
                    "helper_candidate_already_present" if helper_hits else
                    "no_eligible_alias_mapped_reader_candidate" if reader_candidate_discovery_enabled else
                    "direct_reader_candidate_discovery_disabled"
                ),
                "reason_confidence": "proven",
                "evidence_refs": [
                    "catalogue.direct_reader_candidates",
                    "catalogue.direct_reader_observations",
                    "blue_sky.direct_reader_candidate_discovery",
                ],
                "details": {
                    "formed_candidate_count": len(reader_candidate_hits),
                    "formed_candidate_ids": [str(row.get("candidate_id") or "") for row in reader_candidate_hits],
                    "root_only_count": len(reader_root_hits),
                    "root_only_ids": [str(row.get("root_id") or "") for row in reader_root_hits],
                    "root_only_geometry_synthesized": False,
                    "rejection_reason": reader_rejection_reason,
                    "rejected_source_candidate_count": len(reader_rejections),
                    "candidate_discovery_enabled": reader_candidate_discovery_enabled,
                    "known_good_anchor_input": False,
                    "complete_object_extent_proven": False,
                },
            },
            {
                "stage": "payload_duplicate_scan",
                "outcome": (
                    "not_applicable" if helper_hits else
                    "observed" if duplicate_hits else
                    "missing" if duplicate_expansion_enabled else "not_run"
                ),
                "reason_code": (
                    "anchor_already_present_as_helper_candidate" if helper_hits else
                    "exact_payload_duplicate_candidate_created" if duplicate_hits else
                    "no_exact_payload_duplicate_candidate_created" if duplicate_expansion_enabled else
                    "payload_duplicate_expansion_disabled"
                ),
                "reason_confidence": "proven",
                "evidence_refs": ["blue_sky.payload_duplicate_discovery.patterns", "blue_sky.hypotheses.candidates"],
                "details": {
                    "duplicate_candidate_count": len(duplicate_hits),
                    "duplicate_candidate_ids": [str(row.get("candidate_id") or "") for row in duplicate_hits],
                    "expansion_enabled": duplicate_expansion_enabled,
                    "known_good_anchor_input": False,
                },
            },
            {
                "stage": "reader_sample_occurrence_discovery",
                "outcome": (
                    "not_applicable" if helper_hits else
                    "observed" if reader_sample_hits else
                    "missing" if (reader_sample_discovery.get("configuration") or {}).get("enabled") else "not_run"
                ),
                "reason_code": (
                    "anchor_already_present_as_helper_candidate" if helper_hits else
                    "reader_sample_exact_occurrence_candidate_created" if reader_sample_hits else
                    "no_reader_sample_occurrence_candidate_created"
                    if (reader_sample_discovery.get("configuration") or {}).get("enabled")
                    else "reader_sample_occurrence_provider_disabled"
                ),
                "reason_confidence": "proven",
                "evidence_refs": ["blue_sky.reader_sample_occurrence_discovery.patterns", "blue_sky.hypotheses.candidates"],
                "details": {
                    "reader_sample_candidate_count": len(reader_sample_hits),
                    "reader_sample_candidate_ids": [str(row.get("candidate_id") or "") for row in reader_sample_hits],
                    "provider_summary": reader_sample_discovery.get("summary") or {},
                    "provider_enabled": bool((reader_sample_discovery.get("configuration") or {}).get("enabled")),
                    "known_good_anchor_input": False,
                    "complete_object_extent_proven": False,
                },
            },
            {
                "stage": "reader_index_window_occurrence_discovery",
                "outcome": (
                    "not_applicable" if helper_hits else
                    "observed" if reader_index_window_hits else
                    "missing" if (reader_index_discovery.get("configuration") or {}).get("enabled") else "not_run"
                ),
                "reason_code": (
                    "anchor_already_present_as_helper_candidate" if helper_hits else
                    "reader_index_window_occurrence_candidate_created" if reader_index_window_hits else
                    "no_reader_index_window_occurrence_candidate_created"
                    if (reader_index_discovery.get("configuration") or {}).get("enabled")
                    else "reader_index_window_occurrence_provider_disabled"
                ),
                "reason_confidence": "proven",
                "evidence_refs": ["blue_sky.reader_index_window_occurrence_discovery.patterns", "blue_sky.hypotheses.candidates"],
                "details": {
                    "reader_index_window_candidate_count": len(reader_index_window_hits),
                    "reader_index_window_candidate_ids": [str(row.get("candidate_id") or "") for row in reader_index_window_hits],
                    "provider_summary": reader_index_discovery.get("summary") or {},
                    "provider_enabled": bool((reader_index_discovery.get("configuration") or {}).get("enabled")),
                    "known_good_anchor_input": False,
                    "runtime_index_domain_proven": False,
                    "complete_object_extent_proven": False,
                },
            },
            {
                "stage": "candidate_root_geometry",
                "outcome": "observed" if (helper_hits or semantic_hits) else "missing",
                "reason_code": (
                    "helper_candidate_root_present" if helper_hits else
                    "blue_sky_candidate_created_by_direct_reader_formation" if reader_candidate_hits else
                    "blue_sky_candidate_created_by_reader_sample_occurrence" if reader_sample_hits else
                    "blue_sky_candidate_created_by_reader_index_window_occurrence" if reader_index_window_hits else
                    "blue_sky_candidate_created_by_payload_duplicate_expansion" if duplicate_hits else
                    "blue_sky_candidate_geometry_present" if semantic_hits else
                    "no_blue_sky_candidate_geometry_at_anchor"
                ),
                "reason_confidence": "proven",
                "evidence_refs": ["catalogue.candidates", "blue_sky.hypotheses.candidates"],
                "details": {
                    "helper_candidate_count": len(helper_hits),
                    "blue_sky_candidate_count": len(semantic_hits),
                    "candidate_kinds": semantic_candidate_kinds,
                    "direct_reader_candidate_count": len(reader_candidate_hits),
                    "reader_sample_candidate_count": len(reader_sample_hits),
                    "reader_index_window_candidate_count": len(reader_index_window_hits),
                    "payload_duplicate_candidate_count": len(duplicate_hits),
                    "geometry_hypothesis_count": geometry_count,
                    "exact_payload_extent_match": any(
                        str(span.get("sha256") or "").lower() == expected_payload_sha
                        and _calibration_address(span.get("byte_length")) == size
                        for row in helper_hits for span in (row.get("spans") or [])
                    ) if expected_payload_sha and size else None,
                },
            },
            {
                "stage": "axis_vector_association",
                "outcome": "observed" if axis_count else "missing",
                "reason_code": "axis_links_or_variants_present" if axis_count else "no_axis_link_or_variant_attached",
                "reason_confidence": "proven",
                "evidence_refs": ["catalogue.candidates.axis_links", "catalogue.axes"],
                "details": {"axis_link_or_variant_count": axis_count},
            },
            {
                "stage": "semantic_kb_exemplar_donor_context",
                "outcome": "observed" if semantic_context_hypothesis_count else "missing",
                "reason_code": (
                    "kb_exemplar_or_donor_hypothesis_present"
                    if semantic_context_hypothesis_count else
                    "no_kb_exemplar_or_donor_hypothesis_at_candidate"
                ),
                "reason_confidence": "proven",
                "evidence_refs": [
                    "blue_sky.hypotheses.candidates.geometry_hypotheses.table_name_hypotheses",
                    "blue_sky.hypotheses.candidates.geometry_hypotheses.function_role_hypotheses",
                    "blue_sky.hypotheses.candidates.geometry_hypotheses.curve_similarity_matches",
                    "blue_sky.hypotheses.candidates.geometry_hypotheses.exact_payload_matches",
                ],
                "details": {
                    "semantic_candidate_count": len(semantic_context_hits),
                    "semantic_hypothesis_count": semantic_context_hypothesis_count,
                    "candidate_geometry_count": len(semantic_hits),
                    "candidate_geometry_is_not_semantic_evidence": True,
                },
            },
            {
                "stage": "blue_sky_selection",
                "outcome": "observed" if emitted_hits else "missing",
                "reason_code": (
                    "direct_reader_candidate_selected_for_xml" if "direct_reader_candidate" in emitted_candidate_kinds else
                    "reader_sample_candidate_selected_for_xml" if "reader_sample_occurrence_candidate" in emitted_candidate_kinds else
                    "payload_duplicate_candidate_selected_for_xml" if "exact_payload_duplicate" in emitted_candidate_kinds else
                    "normal_candidate_selected_for_xml" if emitted_hits else
                    "not_selected_for_blue_sky_xml"
                ),
                "reason_confidence": "proven",
                "evidence_refs": ["blue_sky.xml_emitted"],
                "details": {
                    "selected_declaration_count": len(emitted_hits),
                    "selected_candidate_kinds": emitted_candidate_kinds,
                    "direct_reader_selected_count": sum(
                        row.get("candidate_kind") == "direct_reader_candidate" for row in emitted_hits
                    ),
                    "payload_duplicate_selected_count": sum(
                        row.get("candidate_kind") == "exact_payload_duplicate" for row in emitted_hits
                    ),
                    "reader_sample_selected_count": sum(
                        row.get("candidate_kind") == "reader_sample_occurrence_candidate" for row in emitted_hits
                    ),
                    "reader_index_window_selected_count": sum(
                        row.get("candidate_kind") in (
                            "reader_index_window_occurrence_candidate",
                            "reader_index_prefix_cluster_candidate",
                        ) for row in emitted_hits
                    ),
                },
            },
            {
                "stage": "xml_serialization_emission_validation",
                "outcome": "emitted" if address in xml_addresses else "missing",
                "reason_code": "storage_address_serialized" if address in xml_addresses else "storage_address_absent_from_xml",
                "reason_confidence": "proven",
                "evidence_refs": ["blue_sky.preview.xml", "blue_sky.validation.json"],
                "details": {
                    "xml_sha256": xml_sha,
                    "xml_address_present": address in xml_addresses,
                    "emitted_candidate_kinds": emitted_candidate_kinds,
                    "direct_reader_candidate_serialized": "direct_reader_candidate" in emitted_candidate_kinds,
                    "payload_duplicate_candidate_serialized": "exact_payload_duplicate" in emitted_candidate_kinds,
                    "reader_sample_candidate_serialized": "reader_sample_occurrence_candidate" in emitted_candidate_kinds,
                    "reader_index_window_candidate_serialized": any(
                        kind in emitted_candidate_kinds for kind in (
                            "reader_index_window_occurrence_candidate",
                            "reader_index_prefix_cluster_candidate",
                        )
                    ),
                },
            },
        ]
        first_absence = next(
            (row for row in stages if row["outcome"] in ("missing", "filtered")),
            None,
        )
        first_absence_index = stages.index(first_absence) if first_absence else -1
        later_evidence_after_absence = next(
            (row for row in stages[first_absence_index + 1:]
             if row["outcome"] in ("observed", "emitted")),
            None,
        ) if first_absence else None
        xml_emission_stage = next(
            (row for row in stages
             if row["stage"] == "xml_serialization_emission_validation"
             and row["outcome"] == "emitted"),
            None,
        )
        alternative_discovery_routes = []
        if first_absence:
            for stage in stages[first_absence_index + 1:]:
                if stage["stage"] == "direct_reader_candidate_formation":
                    candidate_count = int(stage.get("details", {}).get("formed_candidate_count") or 0)
                elif stage["stage"] == "payload_duplicate_scan":
                    candidate_count = int(stage.get("details", {}).get("duplicate_candidate_count") or 0)
                elif stage["stage"] == "reader_sample_occurrence_discovery":
                    candidate_count = int(stage.get("details", {}).get("reader_sample_candidate_count") or 0)
                elif stage["stage"] == "reader_index_window_occurrence_discovery":
                    candidate_count = int(stage.get("details", {}).get("reader_index_window_candidate_count") or 0)
                else:
                    candidate_count = 0
                if candidate_count > 0:
                    alternative_discovery_routes.append({
                        "stage": stage["stage"],
                        "candidate_count": candidate_count,
                    })
        recovered_after = (
            {
                "discovery_routes": alternative_discovery_routes,
                "xml_emitted": True,
                "xml_stage": xml_emission_stage["stage"],
            }
            if alternative_discovery_routes and xml_emission_stage is not None
            else None
        )
        root_only_stage = next(
            (row for row in stages
             if row["stage"] == "direct_reader_candidate_formation"
             and int(row.get("details", {}).get("root_only_count") or 0) > 0),
            None,
        )
        placement_kind = str(anchor.get("placement_kind") or "expected_positive")
        anchor_label = str(anchor.get("label") or anchor.get("anchor_id") or "anchor")
        results.append({
            "anchor_id": f"{placement_kind.upper()}-{address:06X}",
            "anchor_label": anchor_label,
            "placement_kind": placement_kind,
            "source_address_hex": anchor.get("source_address_hex"),
            "mirror_address_hex": anchor.get("mirror_address_hex"),
            "address_space": "file_offset",
            "address": f"0x{address:06X}",
            "byte_length": size,
            "storage": anchor.get("storage"),
            "geometry": [anchor.get("dim1"), anchor.get("dim2")],
            "expected_uprev_payload_sha256": expected_payload_sha or None,
            "observed_target_payload_sha256": payload_sha,
            "recorded_target_payload_sha256": recorded_target_payload_sha or None,
            "payload_match": payload_match if payload_sha and expected_payload_sha else None,
            "recorded_target_hash_match": recorded_target_hash_match if payload_sha and recorded_target_payload_sha else None,
            "payload_comparison_status": anchor.get("payload_comparison_status"),
            "stages": stages,
            "first_verified_absence": {
                "stage": first_absence["stage"],
                "reason_code": first_absence["reason_code"],
                "reason_confidence": first_absence["reason_confidence"],
            } if first_absence else None,
            "later_evidence_after_first_absence": {
                "stage": later_evidence_after_absence["stage"],
                "reason_code": later_evidence_after_absence["reason_code"],
                "outcome": later_evidence_after_absence["outcome"],
            } if later_evidence_after_absence else None,
            "alternative_discovery_routes_after_first_absence": alternative_discovery_routes,
            "root_only_evidence_after_first_absence": {
                "stage": root_only_stage["stage"],
                "root_only_count": int(root_only_stage.get("details", {}).get("root_only_count") or 0),
            } if root_only_stage else None,
            # Keep the route-specific recovery contract intact: recovery is
            # established only when an alternative discovery route produces a
            # candidate that is subsequently emitted to XML. This record uses
            # discovery_routes/xml_emitted/xml_stage, not the older stage/reason
            # shape used by generic later-evidence records.
            "recovered_after_first_absence": dict(recovered_after) if recovered_after else None,
            "evaluation_label_only": True,
            "is_target_proof": False,
        })

    stage_names = [
        "input_identity_decode", "address_space_alias_resolution",
        "helper_cfg_direct_observation", "direct_reader_scalar_data_use",
        "direct_reader_inventory", "direct_reader_candidate_formation",
        "payload_duplicate_scan", "reader_sample_occurrence_discovery",
        "reader_index_window_occurrence_discovery", "candidate_root_geometry",
        "axis_vector_association",
        "semantic_kb_exemplar_donor_context", "blue_sky_selection",
        "xml_serialization_emission_validation",
    ]
    trace = {
        "schema": "sh705x-blue-sky-calibration-trace-v1",
        "target_identity": {
            "decoded_rom_sha256": target_sha,
            "expected_decoded_rom_sha256": expected_sha,
            "fid": str(metadata.get("fid") or ""),
            "fid_cpu": str(metadata.get("fid_cpu") or ""),
        },
        "calibration_context": {
            **ctx,
            "known_good_addresses_are_not_candidate_rules": True,
            "anchors_joined_after_discovery_only": True,
            "direct_reader_and_file_offset_domains_are_not_coerced": True,
            "is_target_proof": False,
        },
        "provenance": {
            "blue_sky_module_sha256": source_sha,
            "catalogue_sha256": catalogue_sha,
            "hypotheses_sha256": hypothesis_sha,
            "xml_sha256": xml_sha,
        },
        "stage_order": stage_names,
        "summary": {
            "anchor_placement_count": len(results),
            "exact_payload_match_count": sum(row["payload_match"] is True for row in results),
            "normal_helper_root_count": sum(
                any(stage["stage"] == "candidate_root_geometry"
                    and int(stage.get("details", {}).get("helper_candidate_count") or 0) > 0
                    for stage in row["stages"])
                for row in results
            ),
            "blue_sky_candidate_count_after_expansion": sum(
                any(stage["stage"] == "candidate_root_geometry"
                    and int(stage.get("details", {}).get("blue_sky_candidate_count") or 0) > 0
                    for stage in row["stages"])
                for row in results
            ),
            "direct_reader_candidate_formation_count": sum(
                any(stage["stage"] == "direct_reader_candidate_formation"
                    and int(stage.get("details", {}).get("formed_candidate_count") or 0) > 0
                    for stage in row["stages"])
                for row in results
            ),
            "reader_sample_occurrence_candidate_count": sum(
                any(stage["stage"] == "reader_sample_occurrence_discovery"
                    and int(stage.get("details", {}).get("reader_sample_candidate_count") or 0) > 0
                    for stage in row["stages"])
                for row in results
            ),
            "reader_index_window_occurrence_candidate_count": sum(
                any(stage["stage"] == "reader_index_window_occurrence_discovery"
                    and int(stage.get("details", {}).get("reader_index_window_candidate_count") or 0) > 0
                    for stage in row["stages"])
                for row in results
            ),
            "direct_reader_root_only_count": sum(
                any(stage["stage"] == "direct_reader_candidate_formation"
                    and int(stage.get("details", {}).get("root_only_count") or 0) > 0
                    for stage in row["stages"])
                for row in results
            ),
            "later_evidence_after_initial_absence_count": sum(
                row.get("later_evidence_after_first_absence") is not None for row in results
            ),
            "root_only_evidence_after_initial_absence_count": sum(
                row.get("root_only_evidence_after_first_absence") is not None for row in results
            ),
            "recovered_after_initial_absence_count": sum(
                row.get("recovered_after_first_absence") is not None for row in results
            ),
            "recovered_by_alternative_discovery_stage_counts": {
                name: sum(
                    any(route.get("stage") == name for route in (row.get("recovered_after_first_absence") or {}).get("discovery_routes", []))
                    for row in results
                )
                for name in ("payload_duplicate_scan", "direct_reader_candidate_formation", "reader_sample_occurrence_discovery", "reader_index_window_occurrence_discovery")
            },
            "normal_helper_xml_placements_not_counted_as_intervention_recovery": sum(
                1 for row in results
                if row.get("first_verified_absence") is not None
                and any(stage["stage"] == "xml_serialization_emission_validation" and stage["outcome"] == "emitted" for stage in row["stages"])
                and row.get("recovered_after_first_absence") is None
            ),
            "normal_xml_placement_count": sum(
                any(stage["stage"] == "xml_serialization_emission_validation" and stage["outcome"] == "emitted" for stage in row["stages"])
                for row in results
            ),
            "first_verified_absence_counts": {
                name: sum(1 for row in results if (row.get("first_verified_absence") or {}).get("stage") == name)
                for name in stage_names
            },
            "expected_positives_injected": False,
        },
        "anchors": results,
        "interpretation_limits": {
            "anchor_manifest_does_not_change_scan_or_xml": True,
            "numeric_address_coincidence_is_not_translation": True,
            "explicit_alias_mapped_file_offset_reader_evidence_can_join_file_offset_anchors": True,
            "untranslated_rom_ea_candidate_is_not_joined_to_file_offset": True,
            "first_absence_is_not_instruction_level_causality": True,
            "later_observation_or_root_only_evidence_is_not_xml_recovery": True,
            "recovery_count_requires_alternative_candidate_route_and_normal_xml_emission": True,
            "normal_helper_xml_emission_is_not_counted_as_intervention_recovery": True,
            "absence_is_not_a_specific_filter_cause_without_stage_evidence": True,
            "precision_not_estimated_without_adjudicated_negatives": True,
            "is_target_proof": False,
        },
    }
    trace["deterministic_id"] = _sha256(json.dumps(
        trace, sort_keys=True, separators=(",", ":"), default=str
    ).encode("utf-8"))
    return trace


def write_blue_sky_bundle(
    out_dir: Path,
    stem: str,
    catalogue: dict,
    kb: dict,
    rom_bytes: bytes,
    metadata: dict,
    kb_matches: Optional[dict] = None,
    *,
    exemplar_matches: Optional[dict] = None,
    scalar_candidates: Optional[list[dict]] = None,
    include_scalars: bool = True,
    calibration_anchors: Optional[list[dict]] = None,
    calibration_context: Optional[dict] = None,
    payload_duplicate_options: Optional[dict] = None,
    direct_reader_candidate_options: Optional[dict] = None,
    reader_sample_candidate_options: Optional[dict] = None,
    reader_index_window_candidate_options: Optional[dict] = None,
    reader_index_window_report: Optional[dict] = None,
    ncfc_report: Optional[dict] = None,
    ncfc_index: Optional[dict] = None,
    strict: bool = True,
) -> dict:
    """Write exploratory XML and a diagnostic-only trace of known-positive discovery."""
    out = Path(out_dir)
    _assert_safe_output_dir(out)
    out.mkdir(parents=True, exist_ok=True)
    direct_options = dict(direct_reader_candidate_options or {})
    direct_enabled = bool(direct_options.pop("enabled", False))
    direct_reader_discovery = discover_alias_reader_candidates(
        catalogue,
        rom_bytes,
        enabled=direct_enabled,
        min_scalar_reader_sites=int(direct_options.get("min_scalar_reader_sites", 1)),
        min_scalar_observations=int(direct_options.get("min_scalar_observations", 2)),
        min_vector_reader_sites=int(direct_options.get("min_vector_reader_sites", 2)),
        min_vector_distinct_offsets=int(direct_options.get("min_vector_distinct_offsets", 4)),
        max_vector_span_bytes=int(direct_options.get("max_vector_span_bytes", 256)),
    )
    direct_reader_candidates_added = list(direct_reader_discovery.get("candidates") or [])

    duplicate_options = dict(payload_duplicate_options or {})
    duplicate_enabled = bool(duplicate_options.pop("enabled", True))
    if duplicate_enabled:
        duplicate_discovery = discover_exact_payload_duplicate_candidates(
            catalogue, rom_bytes,
            min_byte_length=int(duplicate_options.get("min_byte_length", 16)),
            min_distinct_byte_values=int(duplicate_options.get("min_distinct_byte_values", 2)),
            short_extent_max_byte_length=int(duplicate_options.get("short_extent_max_byte_length", 64)),
            short_extent_min_distinct_byte_values=int(duplicate_options.get("short_extent_min_distinct_byte_values", 4)),
            max_matches_per_pattern=int(duplicate_options.get("max_matches_per_pattern", 128)),
        )
    else:
        duplicate_discovery = {
            "schema": "sh705x-exact-payload-duplicate-discovery-v1",
            "target_rom_sha256": _sha256(rom_bytes),
            "configuration": {"enabled": False, "known_good_anchor_input": False},
            "summary": {"exact_payload_duplicate_candidate_count": 0},
            "patterns": [],
            "candidates": [],
            "is_target_proof": False,
        }
    reader_sample_options = dict(reader_sample_candidate_options or {})
    reader_sample_enabled = bool(reader_sample_options.pop("enabled", False))
    reader_sample_discovery = discover_reader_sample_occurrence_candidates(
        catalogue, rom_bytes, direct_reader_discovery,
        enabled=reader_sample_enabled,
        include_minimum_span_roots=bool(reader_sample_options.get("include_minimum_span_roots", True)),
        include_scalar_occurrences=bool(reader_sample_options.get("include_scalar_occurrences", False)),
        max_occurrences_per_pattern=int(reader_sample_options.get("max_occurrences_per_pattern", 128)),
    )
    reader_sample_candidates_added = list(reader_sample_discovery.get("candidates") or [])

    reader_index_options = dict(reader_index_window_candidate_options or {})
    reader_index_enabled = bool(reader_index_options.pop("enabled", False))
    prior_candidate_catalogue = dict(catalogue)
    prior_candidate_catalogue["candidates"] = (
        list(catalogue.get("candidates") or [])
        + direct_reader_candidates_added
        + list(duplicate_discovery.get("candidates") or [])
        + reader_sample_candidates_added
    )
    reader_index_discovery = discover_reader_index_window_occurrence_candidates(
        prior_candidate_catalogue, rom_bytes, reader_index_window_report,
        enabled=reader_index_enabled,
        include_full_window=bool(reader_index_options.get("include_full_window", True)),
        include_prefix_clusters=bool(reader_index_options.get("include_prefix_clusters", False)),
        max_prefix_clusters=int(reader_index_options.get("max_prefix_clusters", 128)),
        min_prefix_cluster_starts=int(reader_index_options.get("min_prefix_cluster_starts", 1)),
        suppress_prefix_clusters_fully_contained_by_helper_spans=bool(
            reader_index_options.get("suppress_prefix_clusters_fully_contained_by_helper_spans", False)
        ),
        suppress_prefix_clusters_fully_contained_by_payload_duplicate_spans=bool(
            reader_index_options.get("suppress_prefix_clusters_fully_contained_by_payload_duplicate_spans", False)
        ),
    )
    reader_index_candidates_added = list(reader_index_discovery.get("candidates") or [])

    ncfc_placement_candidates_added: list[dict] = []
    ncfc_placement_discovery: dict = {
        "schema": "sh705x-ncfc-corpus-placements-v1",
        "enabled": bool(ncfc_index is not None),
        "summary": {"discovered_candidate_count": 0, "by_route": {}},
        "is_target_proof": False,
    }
    effective_ncfc_report = ncfc_report
    if ncfc_index is not None:
        from lib.romtool.ncfc_corpus import (
            build_ncfc_target_candidates_from_catalogue,
            discover_ncfc_corpus_placements,
            match_target_to_ncfc,
        )

        target_sha = str(
            ((catalogue.get("manifest") or {}).get("input") or {}).get("decoded_rom_sha256") or _sha256(rom_bytes)
        ).lower()
        target_id = catalogue.get("target_identity") or {}
        target_proc = _proc_family(target_id.get("fid_cpu") or metadata.get("fid_cpu") or "SH7058")
        pre_ncfc_cands = (
            list(catalogue.get("candidates") or [])
            + direct_reader_candidates_added
            + list(duplicate_discovery.get("candidates") or [])
            + reader_sample_candidates_added
            + reader_index_candidates_added
        )
        existing_bases = {c.get("base") for c in pre_ncfc_cands if c.get("base") is not None}
        existing_axes = {
            ax.get("address")
            for ax in (catalogue.get("axes") or [])
            if ax.get("address") is not None
        }
        ncfc_placement_discovery = discover_ncfc_corpus_placements(
            ncfc_index,
            rom_bytes,
            target_rom_sha256=target_sha,
            target_processor=target_proc,
            existing_addrs=existing_bases,
            existing_axis_addrs=existing_axes,
            scalar_candidates=scalar_candidates if scalar_candidates is not None else (catalogue.get("scalar_candidates") or ()),
        )
        ncfc_placement_candidates_added = list(ncfc_placement_discovery.get("candidates") or [])
        if ncfc_placement_candidates_added:
            extra_ncfc_cands = build_ncfc_target_candidates_from_catalogue(
                {"candidates": ncfc_placement_candidates_added},
                include_scalars=False,
            )
            extra_rep = match_target_to_ncfc(
                ncfc_index,
                extra_ncfc_cands,
                rom_bytes=rom_bytes,
                target_rom_sha256=target_sha,
                target_processor=target_proc,
                target_fid=metadata.get("fid"),
                target_aspiration=str((kb_matches or {}).get("target_aspiration") or "na"),
            )
            if effective_ncfc_report is not None:
                merged_rep = dict(effective_ncfc_report)
                merged_matches = list(effective_ncfc_report.get("matches") or [])
                seen_m = {
                    (str(m.get("address") or "").upper(), int(m.get("dim1") or 0), int(m.get("dim2") or 1), str(m.get("element_type") or "").lower(), str(m.get("role") or "ROOT").upper())
                    for m in merged_matches
                }
                for m in extra_rep.get("matches") or []:
                    mk = (str(m.get("address") or "").upper(), int(m.get("dim1") or 0), int(m.get("dim2") or 1), str(m.get("element_type") or "").lower(), str(m.get("role") or "ROOT").upper())
                    if mk not in seen_m:
                        seen_m.add(mk)
                        merged_matches.append(m)
                merged_rep["matches"] = merged_matches
                merged_summary = dict(effective_ncfc_report.get("summary") or {})
                merged_summary["total_target_candidates"] = len(merged_matches)
                merged_summary["ncfc_placement_discovered_count"] = len(ncfc_placement_candidates_added)
                merged_rep["summary"] = merged_summary
                effective_ncfc_report = merged_rep
            else:
                extra_rep["ncfc_deterministic_id"] = ncfc_index.get("deterministic_id")
                effective_ncfc_report = extra_rep

    blue_sky_catalogue = dict(catalogue)
    blue_sky_catalogue["candidates"] = (
        list(catalogue.get("candidates") or [])
        + direct_reader_candidates_added
        + list(duplicate_discovery.get("candidates") or [])
        + reader_sample_candidates_added
        + reader_index_candidates_added
        + ncfc_placement_candidates_added
    )
    report = build_blue_sky_hypothesis_report(
        blue_sky_catalogue, kb, rom_bytes, kb_matches,
        exemplar_matches=exemplar_matches, ncfc_report=effective_ncfc_report,
    )
    ncfc_report = effective_ncfc_report
    report["payload_duplicate_discovery"] = {
        key: value for key, value in duplicate_discovery.items() if key != "candidates"
    }
    report["direct_reader_candidate_discovery"] = {
        **{key: value for key, value in direct_reader_discovery.items() if key != "candidates"},
        "formed_candidate_ids": [str(row.get("candidate_id") or "") for row in direct_reader_candidates_added],
    }
    report["reader_sample_occurrence_discovery"] = {
        **{key: value for key, value in reader_sample_discovery.items() if key != "candidates"},
        "formed_candidate_ids": [str(row.get("candidate_id") or "") for row in reader_sample_candidates_added],
    }
    report["reader_index_window_occurrence_discovery"] = {
        **{key: value for key, value in reader_index_discovery.items() if key != "candidates"},
        "formed_candidate_ids": [str(row.get("candidate_id") or "") for row in reader_index_candidates_added],
    }
    report["ncfc_corpus_placement_discovery"] = {
        **{key: value for key, value in ncfc_placement_discovery.items() if key != "candidates"},
        "formed_candidate_ids": [str(row.get("candidate_id") or "") for row in ncfc_placement_candidates_added],
    }
    report["summary"]["source_scanner_candidate_count"] = len(catalogue.get("candidates") or [])
    report["summary"]["direct_reader_candidate_count"] = len(direct_reader_candidates_added)
    report["summary"]["direct_reader_root_count"] = len(direct_reader_discovery.get("roots") or [])
    report["summary"]["direct_reader_candidate_discovery_enabled"] = direct_enabled
    report["summary"]["payload_duplicate_candidate_count"] = len(duplicate_discovery.get("candidates") or [])
    report["summary"]["reader_sample_candidate_count"] = len(reader_sample_candidates_added)
    report["summary"]["reader_sample_candidate_discovery_enabled"] = reader_sample_enabled
    report["summary"]["reader_index_window_candidate_count"] = len(reader_index_candidates_added)
    report["summary"]["reader_index_window_candidate_discovery_enabled"] = reader_index_enabled
    report["summary"]["ncfc_corpus_placement_candidate_count"] = len(ncfc_placement_candidates_added)
    report["summary"]["blue_sky_candidate_count_after_expansion"] = len(blue_sky_catalogue.get("candidates") or [])
    report["summary"]["payload_duplicate_expansion_enabled"] = duplicate_enabled
    calibration_anchors = list(calibration_anchors or [])
    xml_text, emitted = generate_blue_sky_xml(
        report, rom_bytes=rom_bytes, metadata=metadata,
        include_scalars=include_scalars, scalar_candidates=scalar_candidates,
    )

    validation = validate_romraider_xml(
        xml_text, rom_size=len(rom_bytes), rom_bytes=rom_bytes,
        require_complete_axes=True, require_inline_scaling=True,
    )
    if strict and not validation.get("valid"):
        raise ValueError(f"Blue-sky experimental XML failed structural validation: {validation.get('errors')}")

    report["xml_emitted"] = emitted
    report["summary"]["xml_table_count"] = len(emitted)
    report["summary"]["xml_geometry_definition_count"] = sum(
        1 for row in emitted if row.get("geometry_id")
    )
    report["summary"]["xml_name_alternative_limit"] = BLUE_SKY_MAX_XML_NAME_ALTERNATIVES
    report["validation"] = {
        "valid": validation.get("valid"),
        "errors": validation.get("errors") or [],
        "warnings": validation.get("warnings") or [],
        "summary": validation.get("summary") or {},
    }
    report["non_tunable_notice"] = (
        "This experimental output is for discovery/falsification only. "
        "It is not an ECU tuning definition. Do not use it to flash or modify a calibration."
    )
    calibration_trace = build_blue_sky_calibration_trace(
        anchors=calibration_anchors, catalogue=catalogue, hypotheses=report,
        emitted=emitted, xml_text=xml_text, rom_bytes=rom_bytes,
        metadata=metadata, context=calibration_context,
    )
    report["calibration_trace"] = {
        "schema": calibration_trace["schema"],
        "deterministic_id": calibration_trace["deterministic_id"],
        "summary": calibration_trace["summary"],
        "expected_positives_injected": False,
        "sidecar": f"{stem}.blue_sky.calibration_trace.json",
    }

    xml_path = out / f"{stem}.blue_sky.preview.xml"
    hypotheses_path = out / f"{stem}.blue_sky.hypotheses.json"
    validation_path = out / f"{stem}.blue_sky.validation.json"
    feedback_path = out / f"{stem}.blue_sky.feedback.template.json"
    calibration_trace_path = out / f"{stem}.blue_sky.calibration_trace.json"
    manifest_path = out / f"{stem}.blue_sky.manifest.json"
    xml_bytes = xml_text.encode("utf-8")
    calibration_trace_bytes = (json.dumps(calibration_trace, indent=2, sort_keys=True) + "\n").encode("utf-8")
    hypotheses_bytes = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode("utf-8")
    validation_bytes = (json.dumps(report["validation"], indent=2, sort_keys=True) + "\n").encode("utf-8")

    # Stable hypothesis IDs make evidence from separate test ROMs linkable back
    # to a precise proposal without collapsing alternative explanations.
    feedback_rows = []
    seen_feedback_ids = set()
    for candidate in report.get("candidates") or []:
        for geom in candidate.get("geometry_hypotheses") or []:
            for collection in (
                "table_name_hypotheses", "function_role_hypotheses",
                "exact_payload_matches", "curve_similarity_matches", "axes",
            ):
                for item in geom.get(collection) or []:
                    hypothesis_id = item.get("hypothesis_id")
                    if not hypothesis_id or hypothesis_id in seen_feedback_ids:
                        continue
                    seen_feedback_ids.add(hypothesis_id)
                    feedback_rows.append({
                        "hypothesis_id": hypothesis_id,
                        "pattern_id": item.get("pattern_id"),
                        "address_hex": candidate.get("address_hex"),
                        "geometry_id": geom.get("geometry_id"),
                        "geometry_signature_id": geom.get("geometry_signature_id"),
                        "hypothesis_type": item.get("hypothesis_type"),
                        "proposed_name": item.get("name") or item.get("name_hypothesis"),
                        "evidence_tier": item.get("evidence_tier"),
                        "status": "not_tested",
                        "test_target_rom_sha256": None,
                        "supporting_evidence_refs": [],
                        "contradicting_evidence_refs": [],
                        "notes": "",
                    })
    feedback_template = {
        "schema": BLUE_SKY_FEEDBACK_SCHEMA,
        "target_rom_sha256": report.get("target_rom_sha256"),
        "source_hypotheses_sha256": _sha256(hypotheses_bytes),
        "result_status_values": ["supported", "contradicted", "inconclusive", "not_tested"],
        "test_targets": [],
        "hypothesis_results": feedback_rows,
        "lessons": [],
        "promotion_policy": (
            "Feedback is evidence only. A hypothesis is not promoted by its own test record; "
            "promotion requires explicit target-side or independently corroborated evidence."
        ),
    }
    feedback_bytes = (json.dumps(feedback_template, indent=2, sort_keys=True) + "\n").encode("utf-8")
    ncfc_path = None
    ncfc_meta = None
    if ncfc_report is not None:
        ncfc_path = out / f"{stem}.blue_sky.ncfc_matches.json"
        ncfc_bytes = (json.dumps(ncfc_report, indent=2, sort_keys=True) + "\n").encode("utf-8")
        ncfc_path.write_bytes(ncfc_bytes)
        ncfc_meta = {
            "schema": ncfc_report.get("schema"),
            "ncfc_deterministic_id": ncfc_report.get("ncfc_deterministic_id"),
            "summary": ncfc_report.get("summary") or {},
            "expected_set_accounting": ncfc_report.get("expected_set_accounting") or {},
            "em43a_quarantine": ncfc_report.get("em43a_quarantine") or {},
            "sidecar": ncfc_path.name,
            "is_target_proof": False,
            "semantic_equivalence_asserted": False,
            "transfer_applied": False,
        }
        report["ncfc"] = ncfc_meta
        hypotheses_bytes = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode("utf-8")

    xml_path.write_bytes(xml_bytes)
    hypotheses_path.write_bytes(hypotheses_bytes)
    validation_path.write_bytes(validation_bytes)
    feedback_path.write_bytes(feedback_bytes)
    calibration_trace_path.write_bytes(calibration_trace_bytes)
    manifest = {
        "schema": BLUE_SKY_SCHEMA,
        "mode": "blue-sky",
        "target_rom_sha256": report.get("target_rom_sha256"),
        "preview_only": True,
        "experimental": True,
        "not_for_tuning": True,
        "all_table_scalings_raw": True,
        "all_axis_scalings_raw": True,
        "donor_scaling_transfer_applied": False,
        "target_proof_promotion_applied": False,
        "semantic_equivalence_asserted": False,
        "validation_valid": bool(validation.get("valid")),
        "summary": report["summary"],
        "ncfc": ncfc_meta,
        "files": {
            xml_path.name: {"sha256": _sha256(xml_bytes), "bytes": len(xml_bytes)},
            hypotheses_path.name: {"sha256": _sha256(hypotheses_bytes), "bytes": len(hypotheses_bytes)},
            validation_path.name: {"sha256": _sha256(validation_bytes), "bytes": len(validation_bytes)},
            feedback_path.name: {"sha256": _sha256(feedback_bytes), "bytes": len(feedback_bytes)},
            calibration_trace_path.name: {"sha256": _sha256(calibration_trace_bytes), "bytes": len(calibration_trace_bytes)},
        },
    }
    if ncfc_path is not None:
        manifest["files"][ncfc_path.name] = {"sha256": _sha256(ncfc_path.read_bytes()), "bytes": ncfc_path.stat().st_size}
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return {
        "xml_path": str(xml_path),
        "hypotheses_path": str(hypotheses_path),
        "validation_path": str(validation_path),
        "feedback_template_path": str(feedback_path),
        "calibration_trace_path": str(calibration_trace_path),
        "ncfc_matches_path": str(ncfc_path) if ncfc_path is not None else None,
        "manifest_path": str(manifest_path),
        "validation": validation,
        "summary": report["summary"],
        "ncfc": ncfc_meta,
    }
