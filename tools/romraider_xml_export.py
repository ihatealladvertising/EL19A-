#!/usr/bin/env python3
"""
Milestone 4 Confidence/Evidence Resolver & Preview-First RomRaider XML Generator
(`tools/romraider_xml_export.py`)

Implements WO70036 (4-dimension confidence resolver) & WO70037 (preview-first XML
generator & structural validator) plus Manager Refinements C and D:
  1. Separates every candidate's confidence into 4 independent dimensions:
       - structural_confidence (bounds, geometry consistency)
       - crossref_confidence   (code twin, XML/A2L, exact donor payload, conflict)
       - runtime_confidence    (helper call-site backing)
       - semantic_confidence   (target_verified vs provisional_donor_lead vs unknown_raw_only)
     plus explicit `export_eligibility`.
  2. Preview-first export bundle (atomically written only after XML build):
       - `<stem>.preview.xml`
       - `<stem>.provenance.json`
       - `<stem>.validation.json`
       - `<stem>.unresolved.json`
  3. Tier D unidentified/raw objects are exported with raw placeholder names and raw identity
     scalings—never silently borrowing donor names, units, or scaling expressions.
  4. Implicit fixed-grid axes (`2D_IMPL`/`3D_IMPL`) emit `Static Y Axis` labeled as
     computed stub grids (never represented as proven physical runtime axes).
  5. Protected baseline guard refuses in-place writes into `CALIBRATIONS/`.
  6. Read-only `xml-audit` command (`audit_romraider_xml` / `xml_audit_main`): structural
     diagnostics, optional target-ROM payload/monotonicity/flat/pointer-like checks, hash-pinned
     known-bad and reader-orientation evidence. It never repairs or transposes the source XML.
"""
import argparse
import hashlib
import json
import struct
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from romraider_ref_index import match_target_against_index  # noqa: E402
from sh7058_cross_rom_scanner import (  # noqa: E402
    _address_hex,
    build_scan_export,
    discover_helpers,
    extract_calls,
)
from sh705x_discovery_v2 import (  # noqa: E402
    DATA_MODEL_VERSION,
    atomic_write_json,
    atomic_write_text,
    extract_implicit_grids,
    to_per_address_catalogue,
)

SCHEMA_RESOLUTION_V1 = "sh705x-evidence-resolution-v1"
SCHEMA_VALIDATION_V1 = "sh705x-xml-validation-v1"
SCHEMA_UNRESOLVED_V1 = "sh705x-unresolved-report-v1"

RAW_SCALINGS = {
    "uint8": {"name": "Raw_UBYTE", "units": "raw", "expression": "x", "to_byte": "x", "format": "0", "fineincrement": "1", "coarseincrement": "5", "storagetype": "uint8", "endian": "big"},
    "int8": {"name": "Raw_SBYTE", "units": "raw signed", "expression": "x", "to_byte": "x", "format": "0", "fineincrement": "1", "coarseincrement": "5", "storagetype": "int8", "endian": "big"},
    "uint16": {"name": "Raw_UWORD", "units": "raw", "expression": "x", "to_byte": "x", "format": "0", "fineincrement": "1", "coarseincrement": "5", "storagetype": "uint16", "endian": "big"},
    "int16": {"name": "Raw_SWORD", "units": "raw signed", "expression": "x", "to_byte": "x", "format": "0", "fineincrement": "1", "coarseincrement": "5", "storagetype": "int16", "endian": "big"},
}


# ---------------------------------------------------------------------------
# 1. Four-Dimension Confidence & Export-Eligibility Resolver (WO70036)
# ---------------------------------------------------------------------------

BINDING_DECISIONS_SCHEMA = "sh705x-table-binding-decisions-v1"
BINDING_ROLES = ("axis1", "axis2")


def _binding_role_summary(role: str, res: Optional[dict]) -> dict:
    """Normalize one resolve_binding_for_candidate_dim result without losing evidence."""
    res = res or {}
    evaluated = bool(res.get("evaluated"))
    status = str(res.get("status") or "not_evaluated")
    reason_codes = list(res.get("reason_codes") or [])
    sel = res.get("selected_decision") if isinstance(res.get("selected_decision"), dict) else None
    eff = status if evaluated else "not_evaluated"
    selected_summary = None
    if sel:
        disp = str(sel.get("disposition") or res.get("disposition") or "")
        prov = sel.get("evidence_provenance") or {}
        link = str(prov.get("address_or_extent_link") or "").strip()
        if status == "selected":
            if disp == "accepted":
                eff = "selected"
            elif disp == "provisional":
                if link and link.lower() != "none":
                    eff = "selected"
                else:
                    eff = "provisional_without_linkage"
                    if "target_local_linkage_missing" not in reason_codes:
                        reason_codes.append("target_local_linkage_missing")
        vc = sel.get("vector_candidate") or {}
        selected_summary = {
            "decision_id": sel.get("decision_id"),
            "disposition": disp,
            "selection_strength": disp if disp in ("accepted", "provisional") else None,
            "vector_candidate": dict(vc),
            "evidence_provenance": dict(prov),
            "address_or_extent_link": link or "none",
            "reason_codes": list(sel.get("reason_codes") or []),
            "contradictions": list(sel.get("contradictions") or []),
            "score": sel.get("score"),
            "is_target_proof": False,
            "semantic_equivalence_asserted": False,
        }
    return {
        "role": role,
        "evaluated": evaluated,
        "resolver_status": status,
        "resolver_disposition": str(res.get("disposition") or status),
        "effective_status": eff,
        "usable_for_axis_assignment": bool(evaluated and eff == "selected"),
        "selected_decision_id": (sel or {}).get("decision_id"),
        "selected_decision": selected_summary,
        "decision_ids": list(res.get("decision_ids") or []),
        "reason_codes": reason_codes,
        "contradictions": list(res.get("contradictions") or []),
        "competing": list(res.get("competing") or []),
        "alternatives": list(res.get("alternatives") or []),
    }


def _binding_overall_status(roles: Dict[str, dict]) -> str:
    evaluated = [r for r in roles.values() if r.get("evaluated")]
    if not evaluated:
        return "not_evaluated"
    effs = [r.get("effective_status") for r in evaluated]
    if "selected" not in effs:
        for status in ("ambiguous", "rejected", "abstained", "provisional_without_linkage"):
            if status in effs:
                return status
        return "not_evaluated"
    # A selected role is usable only when no evaluated role remains unresolved.
    for status in ("ambiguous", "rejected", "abstained", "provisional_without_linkage"):
        if status in effs:
            return status
    return "selected"


def _binding_axis_descriptor(role: str, summary: dict) -> Optional[dict]:
    sel = summary.get("selected_decision") or {}
    vc = sel.get("vector_candidate") or {}
    addr_hex = vc.get("address_hex")
    addr = vc.get("address")
    if addr is None and addr_hex:
        try:
            addr = int(str(addr_hex), 16)
        except ValueError:
            addr = None
    if addr is None or not addr_hex:
        return None
    prov = sel.get("evidence_provenance") or {}
    return {
        "role": role,
        "axis_origin": "binding_decision_selected",
        "axis_id": vc.get("vector_id"),
        "vector_id": vc.get("vector_id"),
        "address": addr,
        "address_hex": addr_hex,
        "axis_type": vc.get("element_type"),
        "count": vc.get("count"),
        "orientation_proven": bool(prov.get("role_order_confirmed")),
        "binding_decision_id": sel.get("decision_id"),
        "binding_status": summary.get("effective_status"),
        "binding_selection_strength": sel.get("disposition"),
        "binding_reason_codes": list(summary.get("reason_codes") or []),
        "binding_evidence_refs": [x for x in [sel.get("decision_id")] + list(summary.get("decision_ids") or []) if x],
    }


def resolve_candidate_evidence(
    catalogue: dict,
    crossref_matches: Optional[dict] = None,
    *,
    implicit_grids: Optional[Dict[str, dict]] = None,
    target_verified_semantics: Optional[Dict[str, dict]] = None,
    sh7058_consensus: Optional[Dict[str, dict]] = None,
    provisional_leads: Optional[Dict[str, dict]] = None,
    axis_resolutions: Optional[Dict[str, dict]] = None,
    scalar_candidates: Optional[List[dict]] = None,
    scalar_resolutions: Optional[Dict[str, dict]] = None,
    exemplar_matches: Optional[dict] = None,
    table_binding_decisions: Optional[dict] = None,
    table_binding_decisions_path: Optional[str] = None,
) -> dict:
    """
    Resolve per-candidate confidence cleanly across four independent dimensions.
    Donor hits alone NEVER promote `semantic_confidence` to `target_verified`.
    """
    xref_cands = (crossref_matches or {}).get("candidates", {})
    code_twins = (crossref_matches or {}).get("code_twin_matches", [])
    has_code_twin = bool(code_twins)
    verified_map = {k.upper(): v for k, v in (target_verified_semantics or {}).items()}
    consensus_map = {k.upper(): v for k, v in (sh7058_consensus or {}).items()}
    provisional_map = {k.upper(): v for k, v in (provisional_leads or {}).items()}
    axis_res_map = {k.upper(): v for k, v in (axis_resolutions or {}).items()}
    scalar_res_map = {k.upper(): v for k, v in (scalar_resolutions or {}).items()}
    exemplar_cands = {
        str(key).upper(): value
        for key, value in ((exemplar_matches or {}).get("candidates") or {}).items()
    }
    impl_grids = implicit_grids or catalogue.get("implicit_grids") or {}

    # Optional durable table binding decisions from lib/romtool/axis_isolation.py.
    # When supplied, they are authoritative for axis assignment; legacy heuristic
    # axis links are never used as a fallback for ambiguous/abstained/rejected or
    # unevaluated roles.
    binding_doc_path = table_binding_decisions_path
    if (
        isinstance(table_binding_decisions, dict)
        and table_binding_decisions.get("path")
        and not binding_doc_path
    ):
        binding_doc_path = table_binding_decisions.get("path")
    binding_index = None
    if table_binding_decisions is not None:
        from lib.romtool.axis_isolation import (
            index_table_binding_decisions,
            resolve_binding_for_candidate_dim,
        )
        if isinstance(table_binding_decisions, dict) and table_binding_decisions.get("present") is False:
            binding_index = None
        elif isinstance(table_binding_decisions, dict) and "by_cid_role" in table_binding_decisions:
            binding_index = table_binding_decisions if table_binding_decisions.get("present") else None
        else:
            idx = index_table_binding_decisions(table_binding_decisions)
            binding_index = idx if idx.get("present") else None

    # Build quick lookup from axis_id -> axis metadata and detect shared-axis usage
    axes_by_id = {ax["axis_id"]: ax for ax in catalogue.get("axes", [])}
    resolved_rows: List[dict] = []

    for cand in sorted(catalogue.get("candidates", []), key=lambda c: c["base"]):
        addr_hex = cand["base_hex"]
        addr_key = addr_hex.upper()
        variants = cand.get("geometry_variants", [])
        geom_conflict = bool(cand.get("geometry_conflict"))
        ax_conflict = bool(cand.get("axis1_conflict") or cand.get("axis2_conflict"))
        in_bounds_variants = [v for v in variants if v.get("in_bounds")]

        # 1) Structural confidence
        if not variants:
            structural_conf = "unknown_geometry"
        elif geom_conflict:
            structural_conf = "conflicting_geometry"
        elif not in_bounds_variants:
            structural_conf = "out_of_bounds"
        elif ax_conflict:
            structural_conf = "conflicting_axes"
        else:
            structural_conf = "verified_in_bounds"

        # 2) Runtime confidence (call-site backing)
        n_calls = len(cand.get("call_pcs", []))
        if n_calls >= 2:
            runtime_conf = "multi_call_backed"
        elif n_calls == 1:
            runtime_conf = "helper_call_backed"
        else:
            runtime_conf = "literal_only"

        # 3) Cross-reference confidence (donor / twin matching only)
        xh = xref_cands.get(addr_hex, {})
        exemplar_match = exemplar_cands.get(addr_key)
        xml_hits = xh.get("xml_address_hits", [])
        a2l_hits = xh.get("a2l_same_address_hits", [])
        pay_hits = xh.get("payload_hits", [])
        x_conflicts = xh.get("conflicts", [])
        nontriv_pay = [p for p in pay_hits if p.get("nontrivial")]

        if x_conflicts:
            crossref_conf = "donor_conflict"
        elif has_code_twin and (xml_hits or pay_hits):
            crossref_conf = "exact_code_twin_with_refs"
        elif has_code_twin:
            crossref_conf = "exact_code_twin"
        elif nontriv_pay and (xml_hits or a2l_hits):
            crossref_conf = "donor_payload_and_symbol"
        elif nontriv_pay:
            crossref_conf = "exact_payload_donor"
        elif xml_hits or a2l_hits:
            crossref_conf = "single_source_donor"
        elif exemplar_match:
            crossref_conf = "exemplar_function_match"
        else:
            crossref_conf = "none"

        # 4) Semantic confidence (STRICT barrier: donor hits never equal target verification)
        verified_entry = verified_map.get(addr_key)
        cons_entry = consensus_map.get(addr_key)
        prov_entry = provisional_map.get(addr_key)
        cons_quarantined = bool(
            cons_entry
            and (cons_entry.get("quarantined_m4r") or cons_entry.get("quarantine_reason"))
        )
        donor_names = sorted(
            {h.get("name") for h in xml_hits + a2l_hits if h.get("name")}
            | {p.get("table_name") or p.get("name") for p in pay_hits if p.get("table_name") or p.get("name")}
        )
        exemplar_name = None
        if exemplar_match and not exemplar_match.get("name_conflict"):
            exact_matches = [
                row for row in exemplar_match.get("function_matches", [])
                if row.get("geometry_status") == "exact_slot_geometry"
            ]
            exemplar_name = exemplar_match.get("name_consensus") or exemplar_match.get("name_lead")
            if not exact_matches:
                exemplar_name = None
        if verified_entry is not None:
            semantic_conf = "target_verified"
        elif cons_entry is not None and not cons_quarantined:
            semantic_conf = "sh7058_consensus_lead"
        elif donor_names or nontriv_pay or exemplar_name or (prov_entry is not None and not cons_quarantined):
            semantic_conf = "provisional_donor_lead"
        else:
            semantic_conf = "unknown_raw_only"

        # Export eligibility
        if structural_conf in ("unknown_geometry", "out_of_bounds"):
            export_elig = "excluded_invalid_span"
        elif structural_conf in ("conflicting_geometry", "conflicting_axes"):
            export_elig = "hold_for_conflict"
        elif semantic_conf == "target_verified":
            export_elig = "eligible_verified"
        elif semantic_conf == "sh7058_consensus_lead":
            export_elig = "eligible_sh7058_consensus"
        elif crossref_conf == "donor_conflict":
            export_elig = "eligible_raw_with_conflict_note"
        elif semantic_conf == "provisional_donor_lead":
            export_elig = "eligible_raw_or_provisional"
        else:
            export_elig = "eligible_raw_only"

        # Determine primary variant (only unambiguous when not geom_conflict)
        primary_var = variants[0] if len(variants) == 1 else (in_bounds_variants[0] if in_bounds_variants else (variants[0] if variants else None))

        # Resolve axis provenance (explicit ROM axis vs computed implicit stub grid)
        axis_descriptors = []
        for link in cand.get("axis_links", []):
            ax_obj = axes_by_id.get(link["axis_id"])
            if ax_obj:
                ax_hex_u = str(ax_obj.get("address_hex") or "").upper()
                ax_resolved = axis_res_map.get(ax_hex_u)
                axis_descriptors.append({
                    "role": link["role"],
                    "axis_origin": "explicit_rom_axis",
                    "axis_id": ax_obj["axis_id"],
                    "address": ax_obj["address"],
                    "address_hex": ax_obj["address_hex"],
                    "axis_type": ax_obj["axis_type"],
                    "count": ax_obj["count"],
                    "shared_consumers": ax_obj["shared_count"],
                    "orientation_proven": False,
                    "resolved_axis": ax_resolved,
                })
        # Check implicit stub grids via associated helper addresses
        if not axis_descriptors and primary_var and primary_var.get("helper_kind", "").endswith("_IMPL"):
            for h_addr in cand.get("helper_addresses", []):
                h_hex = _address_hex(h_addr)
                ginfo = impl_grids.get(h_hex) or impl_grids.get(h_addr)
                if ginfo:
                    for role_key, label in (("axis1_grid", "axis1"), ("axis2_grid", "axis2")):
                        g = ginfo.get(role_key)
                        if g:
                            axis_descriptors.append({
                                "role": label,
                                "axis_origin": g["axis_source"],
                                "query_domain": g["query_domain"],
                                "axis_start": g["axis_start"],
                                "axis_step": g["axis_step"],
                                "count": g["axis_count"],
                                "grid_max_raw": g["grid_max_raw"],
                                "step_verified_from_clamp": g["step_verified_from_clamp"],
                                "orientation_proven": False,
                            })
                    break

        binding_provenance = None
        if binding_index is not None:
            role_summaries = {}
            for role in BINDING_ROLES:
                res = resolve_binding_for_candidate_dim(
                    binding_index,
                    candidate_id=cand.get("candidate_id"),
                    base_hex=addr_hex,
                    role=role,
                )
                role_summaries[role] = _binding_role_summary(role, res)
            overall_binding_status = _binding_overall_status(role_summaries)
            selected_axes = []
            if overall_binding_status == "selected":
                for role in BINDING_ROLES:
                    if role_summaries[role].get("effective_status") == "selected":
                        desc = _binding_axis_descriptor(role, role_summaries[role])
                        if desc is not None:
                            selected_axes.append(desc)
            # Decision artifact is authoritative for axis assignment. Do not fall
            # back to legacy explicit/implicit heuristic axes for unresolved roles.
            axis_descriptors = selected_axes
            evidence_refs = []
            for role_summary in role_summaries.values():
                for did in role_summary.get("decision_ids") or []:
                    if did not in evidence_refs:
                        evidence_refs.append(did)
            binding_provenance = {
                "schema": BINDING_DECISIONS_SCHEMA,
                "source_path": binding_doc_path,
                "status": overall_binding_status,
                "roles": role_summaries,
                "selected_decision_ids": [
                    r["selected_decision_id"] for r in role_summaries.values() if r.get("selected_decision_id")
                ],
                "decision_ids": evidence_refs,
                "evidence_refs": [f"decision:{did}" for did in evidence_refs],
                "is_target_proof": False,
                "semantic_equivalence_asserted": False,
            }

        resolved_row = {
            "candidate_id": cand["candidate_id"],
            "address": cand["base"],
            "address_hex": addr_hex,
            "address_space": cand["address_space"],
            "structural_confidence": structural_conf,
            "crossref_confidence": crossref_conf,
            "runtime_confidence": runtime_conf,
            "semantic_confidence": semantic_conf,
            "export_eligibility": export_elig,
            "primary_geometry": primary_var,
            "all_geometry_variants": variants,
            "axes": axis_descriptors,
            "call_pcs": cand.get("call_pcs", []),
            "target_verified": verified_entry,
            "sh7058_consensus": cons_entry,
            "provisional_lead": prov_entry,
            "exemplar_match": exemplar_match,
            "m4r_quarantined": cons_quarantined,
            "donor_leads": {
                "xml_hits": xml_hits,
                "a2l_hits": a2l_hits,
                "payload_hits": pay_hits,
                "conflicts": x_conflicts,
                "exemplar_matches": exemplar_match,
            },
        }
        if binding_provenance is not None:
            resolved_row["binding_decision_status"] = binding_provenance["status"]
            resolved_row["binding_decision_provenance"] = binding_provenance
        resolved_rows.append(resolved_row)

    resolved_scalars: List[dict] = []
    for sc in (scalar_candidates or catalogue.get("scalar_candidates") or []):
        sc_hex = str(sc.get("address_hex") or "").upper()
        if not sc_hex:
            continue
        rec = dict(sc)
        if sc_hex in scalar_res_map:
            rec["resolved_scalar"] = scalar_res_map[sc_hex]
        resolved_scalars.append(rec)

    resolution = {
        "schema": SCHEMA_RESOLUTION_V1,
        "output_schema_version": DATA_MODEL_VERSION,
        "target_rom_sha256": catalogue.get("manifest", {}).get("input", {}).get("decoded_rom_sha256"),
        "code_twin_matches": code_twins,
        "resolved_candidates": resolved_rows,
        "resolved_scalars": resolved_scalars,
    }
    if binding_index is not None:
        resolution["table_binding_decisions"] = {
            "present": True,
            "schema": BINDING_DECISIONS_SCHEMA,
            "path": binding_doc_path,
            "index_summary": dict(binding_index.get("summary") or {}),
            "indexed_cid_role_count": len(binding_index.get("by_cid_role") or {}),
            "indexed_base_role_count": len(binding_index.get("by_base_role") or {}),
            "is_target_proof": False,
            "semantic_equivalence_asserted": False,
        }
    return resolution


# ---------------------------------------------------------------------------
# 2. Preview-First RomRaider XML Emitter & Validator (WO70037)
# ---------------------------------------------------------------------------

def _indent_xml(elem: ET.Element, level: int = 0) -> None:
    i = "\n" + level * "  "
    if len(elem):
        if not elem.text or not elem.text.strip():
            elem.text = i + "  "
        for child in elem:
            _indent_xml(child, level + 1)
        if not elem.tail or not elem.tail.strip():
            elem.tail = i
    else:
        if level and (not elem.tail or not elem.tail.strip()):
            elem.tail = i


def _table_type_for_helper_kind(kind: str, dim1: int, dim2: int) -> str:
    if kind.startswith("3D") or (dim1 > 1 and dim2 > 1):
        return "3D"
    return "2D"


PROTOCOL_PRE_DEC5_CONSERVATIVE = "pre-dec5-conservative"
PROTOCOL_DEC5_SHIFT = "dec5-shift"
VALID_PROTOCOL_PROFILES = (PROTOCOL_PRE_DEC5_CONSERVATIVE, PROTOCOL_DEC5_SHIFT)


def resolve_protocol_profile(
    protocol_profile: Optional[str],
    allow_sh7058_consensus: bool = False,
    separate_const_flat: bool = False,
) -> Tuple[str, bool, bool]:
    """Resolve effective protocol mode (`pre-dec5-conservative` vs `dec5-shift`).

    - `pre-dec5-conservative`: strict target-only scaling/naming gate; rejects
      conflicting `--allow-sh7058-consensus` or `--separate-const-flat`.
    - `dec5-shift`: enables SH7058 consensus promotion and `[CONST/FLAT]` separation.
    - `None`: preserves historical flag behavior (`pre-dec5-conservative` by default).
    """
    if protocol_profile == PROTOCOL_PRE_DEC5_CONSERVATIVE:
        if allow_sh7058_consensus or separate_const_flat:
            raise ValueError(
                "protocol_profile='pre-dec5-conservative' cannot be combined with "
                "allow_sh7058_consensus=True or separate_const_flat=True"
            )
        return PROTOCOL_PRE_DEC5_CONSERVATIVE, False, False
    if protocol_profile == PROTOCOL_DEC5_SHIFT:
        return PROTOCOL_DEC5_SHIFT, True, True
    if protocol_profile is not None:
        raise ValueError(
            f"Unsupported protocol_profile={protocol_profile!r}; "
            f"expected one of {VALID_PROTOCOL_PROFILES}"
        )
    if allow_sh7058_consensus and separate_const_flat:
        return PROTOCOL_DEC5_SHIFT, True, True
    if not allow_sh7058_consensus and not separate_const_flat:
        return PROTOCOL_PRE_DEC5_CONSERVATIVE, False, False
    return "custom", allow_sh7058_consensus, separate_const_flat


def _append_inline_scaling(
    table_el: ET.Element,
    scaling_name: str,
    scaling_specs: Dict[str, dict],
) -> None:
    """Attach a RomRaider scaling definition to the table/axis that consumes it."""
    spec = scaling_specs.get(scaling_name)
    if spec is None:
        raise ValueError(f"No scaling specification registered for {scaling_name!r}")
    existing = table_el.findall("./scaling")
    if existing:
        if len(existing) == 1 and existing[0].attrib.get("name") == scaling_name:
            return
        raise ValueError(
            f"Conflicting inline scaling children for {table_el.attrib.get('name', '<unnamed>')!r}"
        )
    ET.SubElement(table_el, "scaling", {k: str(v) for k, v in spec.items()})


def generate_romraider_preview(
    catalogue: dict,
    resolution: dict,
    *,
    rom_bytes: Optional[bytes] = None,
    romid_override: Optional[dict] = None,
    allow_provisional_donor_names: bool = False,
    allow_provisional_donor_scalings: bool = False,
    allow_sh7058_consensus: bool = False,
    separate_const_flat: bool = False,
    protocol_profile: Optional[str] = None,
    skip_trivial: bool = False,
    include_scalars: bool = False,
    ncfc_report: Optional[dict] = None,
    expected_catalog_coverage: Optional[dict] = None,
) -> Tuple[str, dict, dict, dict]:
    """
    Generate the 4 preview artifacts in memory:
      1. `xml_text` (RomRaider XML preview string)
      2. `provenance_report`
      3. `validation_report`
      4. `unresolved_report`
    """
    effective_profile, allow_sh7058_consensus, separate_const_flat = resolve_protocol_profile(
        protocol_profile,
        allow_sh7058_consensus=allow_sh7058_consensus,
        separate_const_flat=separate_const_flat,
    )
    manifest = catalogue.get("manifest", {})
    inp = manifest.get("input", {})
    decoded_sha = inp.get("decoded_rom_sha256")
    decoded_size = inp.get("decoded_rom_size_bytes") or (len(rom_bytes) if rom_bytes is not None else 0)
    meta = parse_nissan_metadata(rom_bytes) if rom_bytes is not None else {}

    ecuid = (romid_override or {}).get("ecuid") or meta.get("fid") or "UNKNOWN_ECU"
    memmodel = (romid_override or {}).get("memmodel") or meta.get("fid_cpu") or manifest.get("processor_profile") or "SH7058"
    xmlid = (romid_override or {}).get("xmlid") or f"PREVIEW_{ecuid}_{(decoded_sha or '00000000')[:8]}"

    root = ET.Element("roms")
    rom_el = ET.SubElement(root, "rom")
    romid_el = ET.SubElement(rom_el, "romid")
    romid_fields = {
        "xmlid": xmlid,
        "internalidaddress": (romid_override or {}).get("internalidaddress") or (_address_hex(meta["fid_addr"]) if meta.get("fid_addr") else "0x00000"),
        "internalidstring": (romid_override or {}).get("internalidstring") or ecuid,
        "ecuid": ecuid,
        "make": (romid_override or {}).get("make") or "Nissan",
        "model": (romid_override or {}).get("model") or "SH705x_Target",
        "memmodel": memmodel,
        "endian": "Big",
        "filesize": f"{decoded_size // 1024}kb" if decoded_size else "0kb",
    }
    for k, v in romid_fields.items():
        child = ET.SubElement(romid_el, k)
        child.text = str(v)

    rom_el.append(ET.Comment(
        f" PREVIEW-ONLY GENERATED DEFINITION ({DATA_MODEL_VERSION}) | "
        f"decoded_sha256={decoded_sha} | NOT A VERIFIED RELEASE BASELINE "
    ))

    ncfc_by_geom: Dict[Tuple[str, int, int, str], dict] = {}
    ncfc_by_addr: Dict[str, dict] = {}
    ncfc_meta: Optional[dict] = None
    if ncfc_report is not None or expected_catalog_coverage is not None:
        nsum = dict((ncfc_report or {}).get("summary") or {})
        nexp = dict((ncfc_report or {}).get("expected_set_accounting") or {})
        nquar = dict((ncfc_report or {}).get("em43a_quarantine") or {})
        ncfc_meta = {
            "schema": (ncfc_report or {}).get("schema"),
            "deterministic_id": (ncfc_report or {}).get("ncfc_deterministic_id") or (ncfc_report or {}).get("deterministic_id"),
            "summary": nsum,
            "expected_set_accounting": nexp,
            "em43a_quarantine": nquar,
            "expected_catalog_coverage": expected_catalog_coverage,
            "is_target_proof": False,
            "semantic_equivalence_asserted": False,
            "transfer_applied": False,
        }
        if ncfc_report is not None:
            rom_el.append(ET.Comment(
                f" NCFC CORPUS AUDIT (NON-PROMOTING): candidates={nsum.get('total_target_candidates', 0)} "
                f"exact={nsum.get('exact_payload_matches', 0)} "
                f"near={nsum.get('near_pattern_matches', 0)} "
                f"cfg_lead={nsum.get('cfg_or_lead_matches', 0)} "
                f"expected_missing={nexp.get('missing_expected_family_count', 0)} "
                f"em43a_quarantined={bool(nquar.get('enforced'))} "
                f"is_target_proof=false "
            ))
            for nrow in (ncfc_report.get("matches") or ()):
                raw_na = str(nrow.get("address") or "").strip()
                if not raw_na:
                    continue
                na = ("0x" + raw_na[2:].upper()) if raw_na.lower().startswith("0x") else raw_na.upper()
                nd1 = int(nrow.get("dim1") or 0)
                nd2 = int(nrow.get("dim2") or 1)
                nst = str(nrow.get("element_type") or "").lower()
                compact = {
                    "fingerprint_id": nrow.get("fingerprint_id"),
                    "match_class": nrow.get("match_class"),
                    "match_confidence": nrow.get("match_confidence"),
                    "matched_layers": list(nrow.get("matched_layers") or ()),
                    "contradictions": list(nrow.get("contradictions") or ()),
                    "template_exact_hit_names": [
                        h.get("table_name") for h in (nrow.get("template_exact_hits") or ()) if h.get("table_name")
                    ][:8],
                    "near_motif_hit_names": [
                        {"table_name": h.get("table_name"), "pearson_r": h.get("pearson_r")}
                        for h in (nrow.get("near_motif_hits") or ()) if h.get("table_name")
                    ][:5],
                    "xml_crosswalk_hit_count": int(nrow.get("xml_crosswalk_hit_count") or 0),
                    "is_target_proof": False,
                    "semantic_equivalence_asserted": False,
                    "transfer_applied": False,
                }
                ncfc_by_geom[(na, nd1, nd2, nst)] = compact
                ncfc_by_addr.setdefault(na, compact)

    # Declare standard raw identity scalings up front
    declared_scalings: Dict[str, dict] = {}
    for sspec in RAW_SCALINGS.values():
        declared_scalings[sspec["name"]] = dict(sspec)

    # Track optional target-verified custom scalings
    used_names: Dict[str, int] = defaultdict(int)
    emitted_records: List[dict] = []
    unresolved_objects: List[dict] = []

    for entry in resolution.get("resolved_candidates", []):
        addr_hex = entry["address_hex"]
        elig = entry["export_eligibility"]
        geom = entry.get("primary_geometry")

        if elig in ("excluded_invalid_span", "hold_for_conflict") or geom is None:
            unresolved_objects.append({
                "reason": elig,
                "address": entry["address"],
                "address_hex": addr_hex,
                "structural_confidence": entry["structural_confidence"],
                "crossref_confidence": entry["crossref_confidence"],
                "runtime_confidence": entry["runtime_confidence"],
                "semantic_confidence": entry["semantic_confidence"],
                "geometry_variants": entry["all_geometry_variants"],
                "donor_conflicts": entry["donor_leads"].get("conflicts", []),
            })
            continue

        distinct_vals = geom.get("distinct_byte_values")
        if skip_trivial and distinct_vals is not None and distinct_vals <= 2:
            unresolved_objects.append({
                "reason": "skipped_trivial_constant_payload",
                "address": entry["address"],
                "address_hex": addr_hex,
                "distinct_byte_values": distinct_vals,
            })
            continue

        etype = geom.get("element_type", "uint16")
        raw_sc = RAW_SCALINGS.get(etype, RAW_SCALINGS["uint16"])
        scaling_name = raw_sc["name"]

        # Strict naming & scaling gate:
        # Target-verified objects may use verified name & verified scaling.
        # Tier D / unknown objects strictly use raw names & Raw_* scaling.
        # Donor and exemplar hypotheses stay provisional and keep Raw_* scaling.
        v_sem = entry.get("target_verified")
        c_sem = entry.get("sh7058_consensus")
        c_quarantined = bool(entry.get("m4r_quarantined") or (c_sem and c_sem.get("quarantined_m4r")))
        name_source = "raw_placeholder"
        if v_sem is not None:
            base_name = v_sem.get("name") or f"VERIFIED_{addr_hex}"
            category = v_sem.get("category") or "Verified Target Tables"
            name_source = "target_verified"
            custom_sc = v_sem.get("scaling")
            if isinstance(custom_sc, dict) and custom_sc.get("name"):
                scaling_name = custom_sc["name"]
                if scaling_name not in declared_scalings:
                    declared_scalings[scaling_name] = dict(custom_sc)
        elif allow_sh7058_consensus and c_sem is not None and not c_quarantined:
            suffix = c_sem.get("tag_suffix")
            if suffix is None:
                suffix = " [SH7058-CONSENSUS]"
            base_name = f"{c_sem.get('name') or f'CONSENSUS_{addr_hex}'}{suffix}"
            category = c_sem.get("category") or "SH7058 Consensus Leads"
            name_source = "sh7058_consensus"
            custom_sc = c_sem.get("scaling")
            if isinstance(custom_sc, dict) and custom_sc.get("name"):
                scaling_name = custom_sc["name"]
                if scaling_name not in declared_scalings:
                    declared_scalings[scaling_name] = dict(custom_sc)
        elif allow_provisional_donor_names and entry["semantic_confidence"] == "provisional_donor_lead" and not c_quarantined:
            prov_entry = entry.get("provisional_lead")
            if prov_entry is not None:
                suffix = prov_entry.get("tag_suffix")
                if suffix is None:
                    suffix = f" [PROVISIONAL {addr_hex}]"
                base_name = f"{prov_entry.get('name') or f'PROVISIONAL_{addr_hex}'}{suffix}"
                category = prov_entry.get("category") or "Provisional Donor Leads"
                name_source = prov_entry.get("basis") or "provisional_kb_lead"
                if allow_provisional_donor_scalings:
                    custom_sc = prov_entry.get("scaling")
                    if isinstance(custom_sc, dict) and custom_sc.get("name"):
                        scaling_name = custom_sc["name"]
                        if scaling_name not in declared_scalings:
                            declared_scalings[scaling_name] = dict(custom_sc)
            else:
                xh = entry["donor_leads"]
                cand_names = (
                    [h["name"] for h in xh.get("xml_hits", []) if h.get("name")]
                    + [h.get("name") for h in xh.get("a2l_hits", []) if h.get("name")]
                    + [
                        p.get("table_name") or p.get("name")
                        for p in xh.get("payload_hits", [])
                        if p.get("table_name") or p.get("name")
                    ]
                )
                exemplar_match = entry.get("exemplar_match") or {}
                exemplar_name = None
                if not exemplar_match.get("name_conflict"):
                    exemplar_name = exemplar_match.get("name_consensus") or exemplar_match.get("name_lead")
                    if not any(
                        row.get("geometry_status") == "exact_slot_geometry"
                        for row in exemplar_match.get("function_matches", [])
                    ):
                        exemplar_name = None
                if exemplar_name:
                    cand_names.append(exemplar_name)
                if cand_names and not xh.get("conflicts"):
                    base_name = f"{cand_names[0]} [PROVISIONAL {addr_hex}]"
                    category = "Provisional Donor Leads (Unverified Scaling)"
                    name_source = (
                        "provisional_exemplar_name_with_raw_scaling"
                        if not any(
                            h.get("name") == cand_names[0]
                            for h in xh.get("xml_hits", []) + xh.get("a2l_hits", [])
                        )
                        else "provisional_donor_name_with_raw_scaling"
                    )
                else:
                    base_name = f"RAW_{addr_hex}_{geom.get('helper_kind', 'TBL')}_{etype}_{geom.get('dim1')}x{geom.get('dim2')}"
                    category = "Raw Discovered Tables (Conflicting Donor Leads)" if xh.get("conflicts") else "Raw Discovered Tables"
        else:
            base_name = f"RAW_{addr_hex}_{geom.get('helper_kind', 'TBL')}_{etype}_{geom.get('dim1')}x{geom.get('dim2')}"
            category = "M4R Shape-Only Quarantined (Raw Only)" if c_quarantined else "Raw Discovered Tables"

        # Binding-decision authority: an unresolved/ambiguous/abstained/rejected
        # binding cannot borrow legacy semantic or axis winners. Keep Raw_*.
        binding_meta = entry.get("binding_decision_provenance")
        binding_status = entry.get("binding_decision_status")
        if binding_meta is not None and binding_status != "selected":
            base_name = f"RAW_{addr_hex}_{geom.get('helper_kind', 'TBL')}_{etype}_{geom.get('dim1')}x{geom.get('dim2')}"
            category = "Raw Discovered Tables (Binding Unresolved)"
            scaling_name = raw_sc["name"]
            name_source = "raw_placeholder_binding_unresolved"

        if separate_const_flat and distinct_vals is not None and distinct_vals <= 2 and v_sem is None:
            category = "[System & Non-Tunable // Constant Surfaces]"

        # Flag shared-axis linkage clearly on name
        if any((ax.get("shared_consumers") or 0) > 1 for ax in entry.get("axes", [])):
            base_name = f"{base_name} [SHARED_AXIS]"

        used_names[base_name] += 1
        final_name = base_name if used_names[base_name] == 1 else f"{base_name} #{used_names[base_name]}"

        dim1 = int(geom.get("dim1") or 1)
        dim2 = int(geom.get("dim2") or 1)
        t_type = _table_type_for_helper_kind(geom.get("helper_kind", ""), dim1, dim2)

        t_attrs = {
            "name": final_name,
            "category": category,
            "type": t_type,
            "scaling": scaling_name,
            "storageaddress": addr_hex,
            "storagetype": etype if etype in RAW_SCALINGS else "uint16",
            "endian": "big",
        }
        if t_type == "3D":
            t_attrs["sizex"] = str(dim1)
            t_attrs["sizey"] = str(dim2)
        else:
            t_attrs["sizey"] = str(dim1 * dim2)

        if binding_meta is not None:
            role_bits = []
            for role in BINDING_ROLES:
                rinfo = (binding_meta.get("roles") or {}).get(role) or {}
                bit = f"{role}={rinfo.get('effective_status', 'not_evaluated')}"
                sel_id = rinfo.get("selected_decision_id")
                if sel_id:
                    sel_info = rinfo.get("selected_decision") or {}
                    bit += f":decision={sel_id}:strength={sel_info.get('disposition') or rinfo.get('resolver_disposition')}"
                if rinfo.get("reason_codes"):
                    bit += ":reasons=" + ",".join(rinfo["reason_codes"])
                role_bits.append(bit)
            decision_ids = list(binding_meta.get("decision_ids") or [])
            shown_ids = ",".join(decision_ids[:4])
            if len(decision_ids) > 4:
                shown_ids += f",+{len(decision_ids) - 4}more"
            comment = (
                f" AXIS_BINDING schema={BINDING_DECISIONS_SCHEMA} status={binding_status} "
                + " ; ".join(role_bits)
                + f" decision_ids={shown_ids or '-'}"
                + " is_target_proof=false semantic_equivalence_asserted=false "
            ).replace("--", "-")
            rom_el.append(ET.Comment(comment))

        tbl_el = ET.SubElement(rom_el, "table", t_attrs)
        _append_inline_scaling(tbl_el, scaling_name, declared_scalings)

        # Emit axis children cleanly preserving explicit vs computed implicit-grid distinction
        prov_entry_ref = entry.get("provisional_lead") if (allow_provisional_donor_names and allow_provisional_donor_scalings and not c_quarantined) else None
        cons_axes = {}
        if v_sem is not None:
            cons_axes = dict(v_sem.get("axes") or {})
        elif allow_sh7058_consensus and c_sem and not c_quarantined:
            cons_axes = dict(c_sem.get("axes") or {})
        elif prov_entry_ref:
            cons_axes = dict(prov_entry_ref.get("axes") or {})
        seen_ax_names: Dict[str, int] = defaultdict(int)
        has_x_axis = False
        has_y_axis = False

        def _unique_axis_name(raw_name: str, role_tag: str) -> str:
            seen_ax_names[raw_name] += 1
            if seen_ax_names[raw_name] == 1:
                return raw_name
            suffix = "(X)" if "X" in role_tag else "(Y)"
            return f"{raw_name} {suffix}"

        for ax in entry.get("axes", []):
            role = ax.get("role")
            ax_ovr = cons_axes.get(role) or cons_axes.get(ax.get("address_hex", "")) or {}
            if not ax_ovr and not c_quarantined:
                ax_res = ax.get("resolved_axis")
                if ax_res and ((allow_sh7058_consensus and ax_res.get("consensus")) or (allow_provisional_donor_names and allow_provisional_donor_scalings)):
                    ax_ovr = ax_res
            if ax.get("axis_origin") in ("explicit_rom_axis", "binding_decision_selected"):
                ax_etype = ax.get("axis_type") if ax.get("axis_type") in RAW_SCALINGS else "uint8"
                ax_sc = RAW_SCALINGS[ax_etype]["name"]
                ax_sc_spec = ax_ovr.get("scaling")
                if isinstance(ax_sc_spec, dict) and ax_sc_spec.get("name"):
                    ax_sc = ax_sc_spec["name"]
                    if ax_sc not in declared_scalings:
                        declared_scalings[ax_sc] = dict(ax_sc_spec)
                ax_role_tag = "X Axis" if (t_type == "3D" and role == "axis1") else "Y Axis"
                if ax_role_tag == "X Axis":
                    has_x_axis = True
                else:
                    has_y_axis = True
                ax_name = _unique_axis_name(ax_ovr.get("name") or f"AXIS_{ax['address_hex']}", ax_role_tag)
                ax_el = ET.SubElement(tbl_el, "table", {
                    "name": ax_name,
                    "type": ax_role_tag,
                    "scaling": ax_sc,
                    "storageaddress": ax["address_hex"],
                    "storagetype": ax_etype,
                    "endian": "big",
                    "sizey" if ax_role_tag == "Y Axis" else "sizex": str(ax.get("count") or 1),
                })
                _append_inline_scaling(ax_el, ax_sc, declared_scalings)
                if ax.get("binding_decision_id"):
                    ax_comment = (
                        f" BINDING_DECISION id={ax.get('binding_decision_id')} "
                        f"status={ax.get('binding_status')} strength={ax.get('binding_selection_strength')} "
                        f"evidence_refs={','.join(ax.get('binding_evidence_refs') or [])} "
                    ).replace("--", "-")
                    ax_el.append(ET.Comment(ax_comment))
            elif ax.get("axis_origin") == "computed_implicit_grid_stub":
                cnt = int(ax.get("count") or 1)
                step = ax.get("axis_step") or 1
                start = int(ax.get("axis_start") or 0)
                st_type = "Static X Axis" if (t_type == "3D" and role == "axis1") else "Static Y Axis"
                if st_type == "Static X Axis":
                    has_x_axis = True
                else:
                    has_y_axis = True
                ax_name = _unique_axis_name(
                    ax_ovr.get("name") or "Implicit Grid (computed stub, orientation unverified)",
                    st_type,
                )
                ax_el = ET.SubElement(tbl_el, "table", {
                    "name": ax_name,
                    "type": st_type,
                    "scaling": "Raw_UWORD",
                    "storagetype": "uint16",
                    "endian": "big",
                    "sizey" if st_type == "Static Y Axis" else "sizex": str(cnt),
                })
                _append_inline_scaling(ax_el, "Raw_UWORD", declared_scalings)
                for idx in range(cnt):
                    d_el = ET.SubElement(ax_el, "data")
                    d_el.text = str(start + idx * step)

        # Ensure RomRaider-load-safe axis completeness for every emitted 2D/3D table
        if t_type == "3D" and not has_x_axis:
            ax_el = ET.SubElement(tbl_el, "table", {
                "name": _unique_axis_name("X Sample Index (unverified fallback)", "Static X Axis"),
                "type": "Static X Axis",
                "scaling": "Raw_UWORD",
                "storagetype": "uint16",
                "endian": "big",
                "sizex": str(dim1),
            })
            _append_inline_scaling(ax_el, "Raw_UWORD", declared_scalings)
            for idx in range(dim1):
                d_el = ET.SubElement(ax_el, "data")
                d_el.text = str(idx)
        if t_type in ("2D", "3D") and not has_y_axis:
            y_cnt = dim2 if t_type == "3D" else (dim1 * dim2)
            ax_el = ET.SubElement(tbl_el, "table", {
                "name": _unique_axis_name("Y Sample Index (unverified fallback)", "Static Y Axis"),
                "type": "Static Y Axis",
                "scaling": "Raw_UWORD",
                "storagetype": "uint16",
                "endian": "big",
                "sizey": str(y_cnt),
            })
            _append_inline_scaling(ax_el, "Raw_UWORD", declared_scalings)
            for idx in range(y_cnt):
                d_el = ET.SubElement(ax_el, "data")
                d_el.text = str(idx)

        rec_ncfc = ncfc_by_geom.get((
            addr_hex.upper(), int(geom.get("dim1") or 1), int(geom.get("dim2") or 1), str(etype or "").lower()
        )) or ncfc_by_addr.get(addr_hex.upper())
        emitted_records.append({
            "xml_name": final_name,
            "address": entry["address"],
            "address_hex": addr_hex,
            "byte_length": geom.get("byte_length"),
            "end_exclusive": geom.get("end_exclusive"),
            "name_source": name_source,
            "scaling": scaling_name,
            "structural_confidence": entry["structural_confidence"],
            "crossref_confidence": entry["crossref_confidence"],
            "runtime_confidence": entry["runtime_confidence"],
            "semantic_confidence": entry["semantic_confidence"],
            "export_eligibility": elig,
            "axes_origin": [ax.get("axis_origin") for ax in entry.get("axes", [])],
            "exemplar_match": entry.get("exemplar_match"),
        })
        if rec_ncfc is not None:
            emitted_records[-1]["ncfc_match"] = rec_ncfc
        if binding_meta is not None:
            emitted_records[-1]["binding_status"] = binding_status
            emitted_records[-1]["binding_decision_provenance"] = binding_meta
            emitted_records[-1]["binding_axes"] = [{
                "role": ax.get("role"),
                "axis_origin": ax.get("axis_origin"),
                "address_hex": ax.get("address_hex"),
                "decision_id": ax.get("binding_decision_id"),
                "status": ax.get("binding_status"),
                "selection_strength": ax.get("binding_selection_strength"),
                "evidence_refs": list(ax.get("binding_evidence_refs") or []),
            } for ax in entry.get("axes", []) if ax.get("axis_origin") == "binding_decision_selected"]
            emitted_records[-1]["is_target_proof"] = False
            emitted_records[-1]["semantic_equivalence_asserted"] = False

    # Emit classified 1D scalar tables (with inline <scaling>) when opted in
    scalar_classes = {"scalar_compare", "scalar_bitmask", "scalar_arith", "scalar_direct_read"}
    emitted_spans = [
        (r["address"], r["end_exclusive"])
        for r in emitted_records
        if r.get("address") is not None and r.get("end_exclusive") is not None
    ]
    emitted_addrs = {r["address_hex"].upper() for r in emitted_records if r.get("address_hex")}
    scalar_pool = resolution.get("resolved_scalars") or catalogue.get("scalar_candidates") or []
    unpromoted_scalars = list(catalogue.get("scalar_candidates", []))
    if include_scalars and scalar_pool:
        kept_unpromoted: List[dict] = []
        for sc in scalar_pool:
            uclass = sc.get("usage_class")
            sc_addr = sc.get("address")
            sc_hex = str(sc.get("address_hex") or "")
            sc_hex_u = sc_hex.upper()
            stype = sc.get("inferred_storage") or "uint16"
            if stype not in RAW_SCALINGS:
                stype = "uint16"
            if (
                uclass not in scalar_classes
                or not sc_hex
                or sc_hex_u in emitted_addrs
                or (sc_addr is not None and any(s <= sc_addr < e for s, e in emitted_spans))
            ):
                kept_unpromoted.append(sc)
                continue
            sc_res = sc.get("resolved_scalar")
            sc_scale_spec = RAW_SCALINGS[stype]
            sc_scale_name = sc_scale_spec["name"]
            sc_sem_conf = "unknown_raw_only"
            sc_name_src = "raw_scalar_placeholder"
            sc_base_name = f"RAW_{sc_hex}_1D_{uclass}_{stype}"
            sc_cat = f"Raw Discovered Scalars ({uclass})"
            if sc_res:
                auth = sc_res.get("authority") or ""
                allowed = (auth == "target_verified") or (
                    allow_sh7058_consensus and auth in ("sh7058_consensus", "paired_donor")
                ) or (allow_provisional_donor_names and allow_provisional_donor_scalings)
                if allowed:
                    sc_base_name = sc_res.get("name") or sc_base_name
                    sc_cat = sc_res.get("category") or sc_cat
                    sc_sem_conf = "target_verified" if auth == "target_verified" else "sh7058_consensus_lead"
                    sc_name_src = sc_res.get("basis") or "kb_resolved_scalar"
                    c_sc = sc_res.get("scaling")
                    if isinstance(c_sc, dict) and c_sc.get("name"):
                        sc_scale_name = c_sc["name"]
                        if sc_scale_name not in declared_scalings:
                            declared_scalings[sc_scale_name] = dict(c_sc)

            used_names[sc_base_name] += 1
            sc_final_name = sc_base_name if used_names[sc_base_name] == 1 else f"{sc_base_name} #{used_names[sc_base_name]}"
            sc_el = ET.SubElement(
                rom_el,
                "table",
                {
                    "name": sc_final_name,
                    "category": sc_cat,
                    "type": "1D",
                    "scaling": sc_scale_name,
                    "storageaddress": sc_hex,
                    "storagetype": stype,
                    "endian": "big",
                    "sizex": "1",
                    "sizey": "1",
                },
            )
            _append_inline_scaling(sc_el, sc_scale_name, declared_scalings)
            w = _storage_width(stype) or 2
            emitted_addrs.add(sc_hex_u)
            if sc_addr is not None:
                emitted_spans.append((sc_addr, sc_addr + w))
            sc_ncfc = ncfc_by_geom.get((sc_hex_u, 1, 1, str(stype).lower())) or ncfc_by_addr.get(sc_hex_u)
            sc_rec = {
                "xml_name": sc_final_name,
                "address": sc_addr,
                "address_hex": sc_hex,
                "byte_length": w,
                "end_exclusive": (sc_addr + w) if sc_addr is not None else None,
                "name_source": sc_name_src,
                "scaling": sc_scale_name,
                "structural_confidence": "verified_in_bounds",
                "crossref_confidence": "none",
                "runtime_confidence": "scalar_context",
                "semantic_confidence": sc_sem_conf,
                "export_eligibility": "eligible_scalar",
                "axes_origin": [],
            }
            if sc_ncfc is not None:
                sc_rec["ncfc_match"] = sc_ncfc
            emitted_records.append(sc_rec)
        unpromoted_scalars = kept_unpromoted

    # Include unresolved call observations & scalar candidates in the unresolved report
    for obs in catalogue.get("observations", []):
        if obs.get("base") is None:
            unresolved_objects.append({
                "reason": obs.get("resolution_status") or "unresolved_call_base",
                "call_pc": obs.get("call_pc"),
                "call_pc_hex": obs.get("call_pc_hex"),
                "helper_hex": obs.get("helper_hex"),
                "helper_kind": obs.get("helper_kind"),
            })

    if ncfc_by_addr:
        for uo in unresolved_objects:
            uhex = str(uo.get("address_hex") or "").upper()
            if uhex and uhex in ncfc_by_addr:
                uo["ncfc_match"] = ncfc_by_addr[uhex]

    _indent_xml(root)
    xml_text = '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n"

    provenance_report = {
        "schema": SCHEMA_RESOLUTION_V1,
        "output_schema_version": DATA_MODEL_VERSION,
        "protocol_profile": effective_profile,
        "target_rom_sha256": decoded_sha,
        "ecuid": ecuid,
        "xmlid": xmlid,
        "preview_only": True,
        "emitted_tables": emitted_records,
        "code_twin_matches": resolution.get("code_twin_matches", []),
    }
    if resolution.get("table_binding_decisions"):
        provenance_report["table_binding_decisions"] = resolution["table_binding_decisions"]
    if ncfc_meta is not None:
        provenance_report["ncfc"] = ncfc_meta
    unresolved_report = {
        "schema": SCHEMA_UNRESOLVED_V1,
        "output_schema_version": DATA_MODEL_VERSION,
        "target_rom_sha256": decoded_sha,
        "unresolved_count": len(unresolved_objects),
        "unresolved_items": unresolved_objects,
        "unpromoted_scalar_candidates": unpromoted_scalars,
    }
    if ncfc_meta is not None:
        unresolved_report["ncfc"] = ncfc_meta
        unresolved_report["missing_expected_families_sample"] = list(
            (ncfc_meta.get("expected_set_accounting") or {}).get("missing_expected_families_sample") or []
        )
    validation_report = validate_romraider_xml(
        xml_text,
        rom_size=decoded_size or None,
        emitted_records=emitted_records,
        require_complete_axes=True,
        require_inline_scaling=True,
    )
    validation_report.setdefault("summary", {})["protocol_profile"] = effective_profile
    return xml_text, provenance_report, validation_report, unresolved_report


# ---------------------------------------------------------------------------
# WO70103: evidence-gated 1D XML preview.
#
# A one-dimensional candidate is emitted ONLY when every required check below
# is PROVEN from target-side evidence: exact address, storage width/type, count,
# extent, axis/lookup convention, reader mechanics and consumer path. Donor
# payload/structural similarity can never satisfy a missing target check, and
# no donor name/unit/conversion/axis label is ever promoted (raw/generic naming
# and Raw_* scalings only). The released EL19A 1.2 definition is never touched;
# this writes a separate preview bundle under EVIDENCE/EL19A_XML_PREVIEW.
# ---------------------------------------------------------------------------

SCHEMA_XML_PREVIEW_V1 = "el19a-1d-evidence-gated-xml-preview-v1"
PREVIEW_DEFAULT_OUTDIR = Path("EVIDENCE/EL19A_XML_PREVIEW")
PREVIEW_XML_NAME = "EL19A_1D_preview.xml"

REQUIRED_ONE_D_CHECKS: Tuple[str, ...] = (
    "address",
    "storage_type",
    "count",
    "extent",
    "axis_lookup_convention",
    "reader_mechanics",
    "consumer",
)


def _preview_table_type(is_scalar: bool) -> str:
    """RomRaider 1D is a single scalar cell; a 1D array is a 2D table with one axis."""
    return "1D" if is_scalar else "2D"


def _axis_points_from_gate(check: dict) -> List[str]:
    """Deterministic axis <data> points from a PROVEN axis/lookup check."""
    model = check.get("axis_model") or {}
    kind = str(model.get("kind") or "")
    count = int(model.get("point_count") or 0)
    if kind == "explicit_axis":
        pts = model.get("points")
        if isinstance(pts, list) and pts:
            return [str(p) for p in pts]
        return []
    if kind == "implicit_uniform":
        start = int(model.get("start") or 0)
        step_num = model.get("step_numerator")
        step_den = model.get("step_denominator")
        step = (float(step_num) / float(step_den)) if (step_num is not None and step_den) else float(model.get("step") or 1)
        out: List[str] = []
        for i in range(max(count, 0)):
            v = start + i * step
            out.append(str(int(v)) if float(v).is_integer() else repr(v))
        return out
    return []


def generate_evidence_gated_1d_preview(
    stage3_report: dict,
    *,
    out_dir: Path = PREVIEW_DEFAULT_OUTDIR,
    xml_name: str = PREVIEW_XML_NAME,
    romid_override: Optional[dict] = None,
) -> dict:
    """Build a deterministic, evidence-gated 1D preview bundle from a Stage 3 report.

    Returns a result dict; the caller persists the returned files. No input file
    (including the released 1.2 XML) is modified.
    """
    records = stage3_report.get("records", [])
    target = stage3_report.get("target", {})
    decoded_sha = target.get("decoded_rom_sha256") or ""
    ecuid = (romid_override or {}).get("ecuid") or "EL19A"
    memmodel = (romid_override or {}).get("memmodel") or "SH7058"
    xmlid = (romid_override or {}).get("xmlid") or f"PREVIEW_1D_{ecuid}_{(decoded_sha or '00000000')[:8]}"

    root = ET.Element("roms")
    rom_el = ET.SubElement(root, "rom")
    romid_el = ET.SubElement(rom_el, "romid")
    for k, v in {
        "xmlid": xmlid,
        "internalidaddress": (romid_override or {}).get("internalidaddress") or "0x00000",
        "internalidstring": (romid_override or {}).get("internalidstring") or ecuid,
        "ecuid": ecuid,
        "make": (romid_override or {}).get("make") or "Nissan",
        "model": (romid_override or {}).get("model") or "SH705x_Target_1DPreview",
        "memmodel": memmodel,
        "endian": "Big",
        "filesize": "0kb",
    }.items():
        ET.SubElement(romid_el, k).text = str(v)
    rom_el.append(ET.Comment(
        f" WO70103 EVIDENCE-GATED 1D PREVIEW ({SCHEMA_XML_PREVIEW_V1}) | "
        f"decoded_sha256={decoded_sha} | PREVIEW ONLY, NOT A RELEASE BASELINE "
    ))

    declared_scalings: Dict[str, dict] = {sspec["name"]: dict(sspec) for sspec in RAW_SCALINGS.values()}

    emitted: List[dict] = []
    held: List[dict] = []
    used_names: Dict[str, int] = defaultdict(int)

    for rec in records:
        gate = (rec.get("evidence_dimensions") or {}).get("one_d_gate_input") or {}
        addr_hex = rec.get("address_hex") or (gate.get("address_hex"))
        if not gate.get("is_one_dimensional"):
            continue  # only 1D candidates are in scope for this preview
        checks = gate.get("checks") or {}
        failed = [n for n in REQUIRED_ONE_D_CHECKS if (checks.get(n) or {}).get("status") != "PROVEN"]
        if failed:
            held.append({
                "address": rec.get("address"),
                "address_hex": addr_hex,
                "geometry": rec.get("geometry"),
                "hold_status": (rec.get("integrated_confidence") or {}).get("hold_status"),
                "failed_checks": failed,
                "check_statuses": {n: (checks.get(n) or {}).get("status") for n in REQUIRED_ONE_D_CHECKS},
                "reason": "one or more required target-side checks are not PROVEN",
            })
            continue

        is_scalar = bool(gate.get("is_scalar"))
        etype = gate.get("element_type") or "uint16"
        dim1 = int(gate.get("dim1") or 1)
        dim2 = int(gate.get("dim2") or 1)
        count = int(gate.get("count") or (dim1 * dim2))
        raw_sc = RAW_SCALINGS.get(etype, RAW_SCALINGS["uint16"])
        scaling_name = raw_sc["name"]
        t_type = _preview_table_type(is_scalar)

        # Raw/generic naming only: donor semantics are never used here.
        base_name = f"RAW_{addr_hex}_{rec.get('helper_kinds') or 'TBL'}_{etype}_{dim1}x{dim2}"
        used_names[base_name] += 1
        final_name = base_name if used_names[base_name] == 1 else f"{base_name} #{used_names[base_name]}"

        t_attrs = {
            "name": final_name,
            "category": "WO70103 Evidence-Gated 1D Preview (Raw)",
            "type": t_type,
            "scaling": scaling_name,
            "storageaddress": addr_hex,
            "storagetype": etype if etype in RAW_SCALINGS else "uint16",
            "endian": "big",
        }
        if t_type == "2D":
            # RomRaider 2D single-axis: sizey = element count, one Static Y Axis.
            t_attrs["sizey"] = str(count)
        else:
            t_attrs["sizex"] = "1"
            t_attrs["sizey"] = "1"
        tbl_el = ET.SubElement(rom_el, "table", t_attrs)
        _append_inline_scaling(tbl_el, scaling_name, declared_scalings)

        axis_points: List[str] = []
        if t_type == "2D":
            axis_points = _axis_points_from_gate(checks.get("axis_lookup_convention") or {})
            st = "Static Y Axis"
            ax_el = ET.SubElement(tbl_el, "table", {
                "name": f"Implicit Axis ({addr_hex})",
                "type": st,
                "scaling": "Raw_UWORD",
                "storagetype": "uint16",
                "endian": "big",
                "sizey": str(count),
            })
            _append_inline_scaling(ax_el, "Raw_UWORD", declared_scalings)
            pts = axis_points if axis_points else [str(i) for i in range(count)]
            for p in pts:
                ET.SubElement(ax_el, "data").text = str(p)

        emitted.append({
            "xml_name": final_name,
            "address": rec.get("address"),
            "address_hex": addr_hex,
            "geometry": rec.get("geometry"),
            "element_type": etype,
            "count": count,
            "table_type": t_type,
            "scaling": scaling_name,
            "name_source": "raw_placeholder",
            "axis_points": len(axis_points),
            "is_target_proof": False,
        })

    _indent_xml(root)
    xml_text = '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n"
    validation = validate_romraider_xml(
        xml_text,
        emitted_records=emitted,
        require_inline_scaling=True,
    )

    one_d_total = sum(1 for r in records if ((r.get("evidence_dimensions") or {}).get("one_d_gate_input") or {}).get("is_one_dimensional"))
    eligible_total = sum(1 for r in records if (r.get("integrated_confidence") or {}).get("preview_eligible_1d"))
    coverage_audit = {
        "one_dimensional_candidates": one_d_total,
        "preview_eligible_by_gate": eligible_total,
        "emitted": len(emitted),
        "held": len(held),
        "coverage_gap": max(one_d_total - len(emitted) - len(held), 0),
        "note": (
            "Emitted rows require all seven target-side checks PROVEN. Held rows are 1D "
            "candidates blocked by at least one unproven check. Donor/structural similarity "
            "never substitutes for a missing target check."
        ),
    }

    result = {
        "schema": SCHEMA_XML_PREVIEW_V1,
        "target_rom_sha256": decoded_sha,
        "xmlid": xmlid,
        "preview_only": True,
        "is_target_proof": False,
        "out_dir": str(out_dir),
        "xml_name": xml_name,
        "xml_text": xml_text,
        "emitted": emitted,
        "held": held,
        "validation": validation,
        "coverage_audit": coverage_audit,
        "pinned_baseline": (stage3_report.get("evidence_integration") or {}).get("pinned_baseline", {}),
    }
    return result


def write_evidence_gated_1d_bundle(result: dict, out_dir: Optional[Path] = None) -> Dict[str, str]:
    """Persist the preview XML, manifest, validation, coverage audit and held report."""
    base = Path(out_dir or result["out_dir"])
    base.mkdir(parents=True, exist_ok=True)
    xml_path = base / result["xml_name"]
    manifest_path = base / "EL19A_1D_preview_manifest.json"
    validation_path = base / "EL19A_1D_preview_validation.json"
    audit_path = base / "EL19A_1D_preview_coverage_audit.json"
    held_path = base / "EL19A_1D_preview_held_and_excluded.json"
    report_path = base / "EL19A_1D_preview_report.md"

    xml_path.write_text(result["xml_text"], encoding="utf-8", newline="\n")
    xml_sha = hashlib.sha256(result["xml_text"].encode("utf-8")).hexdigest()
    validation_path.write_text(json.dumps(result["validation"], indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")

    manifest = {
        "schema": SCHEMA_XML_PREVIEW_V1,
        "preview_only": True,
        "is_target_proof": False,
        "target_rom_sha256": result["target_rom_sha256"],
        "xmlid": result["xmlid"],
        "files": {
            xml_path.name: {"sha256": xml_sha, "bytes": len(result["xml_text"].encode("utf-8"))},
        },
        "emitted_count": len(result["emitted"]),
        "held_count": len(result["held"]),
        "pinned_baseline": result.get("pinned_baseline", {}),
        "policy": "raw/generic naming and Raw_* scalings only; no donor semantics promoted",
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    audit_path.write_text(json.dumps(result["coverage_audit"], indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    held_path.write_text(json.dumps({"held": result["held"]}, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")

    lines = [
        "# EL19A Evidence-Gated 1D XML Preview (WO70103)",
        "",
        f"- **Schema:** `{SCHEMA_XML_PREVIEW_V1}`",
        f"- **Target SHA-256:** `{result['target_rom_sha256']}`",
        f"- **Preview only:** `true` (not a release baseline; released 1.2 XML untouched)",
        f"- **Emitted 1D tables:** {len(result['emitted'])}",
        f"- **Held 1D candidates:** {len(result['held'])}",
        f"- **Structural validation valid:** {result['validation'].get('valid')}",
        "",
        "Every emitted object required all seven target-side checks PROVEN "
        "(address, storage_type, count, extent, axis_lookup_convention, reader_mechanics, consumer). "
        "Donor/structural similarity never substitutes for a missing target check, and no donor "
        "name/unit/conversion/axis label is promoted.",
        "",
        "## Coverage audit",
        "",
        f"- one_dimensional_candidates: {result['coverage_audit']['one_dimensional_candidates']}",
        f"- preview_eligible_by_gate: {result['coverage_audit']['preview_eligible_by_gate']}",
        f"- emitted: {result['coverage_audit']['emitted']}",
        f"- held: {result['coverage_audit']['held']}",
        "",
    ]
    if result["held"]:
        lines.append("## Held 1D candidates (address — failed checks)")
        lines.append("")
        for h in result["held"]:
            lines.append(f"- `{h['address_hex']}` ({h.get('geometry')}) — {', '.join(h['failed_checks'])}")
        lines.append("")
    report_path.write_text("\n".join(lines), encoding="utf-8", newline="\n")

    return {
        "xml": str(xml_path),
        "manifest": str(manifest_path),
        "validation": str(validation_path),
        "coverage_audit": str(audit_path),
        "held": str(held_path),
        "report": str(report_path),
        "xml_sha256": xml_sha,
    }


SUPPORTED_STORAGE_WIDTHS = {"uint8": 1, "int8": 1, "uint16": 2, "int16": 2}


def _storage_width(storagetype: Optional[str]) -> int:
    return SUPPORTED_STORAGE_WIDTHS.get((storagetype or "").strip().lower(), 0)


def _parse_int_attr(raw: Optional[str], default: int) -> Optional[int]:
    if raw is None or not str(raw).strip():
        return default
    try:
        return int(str(raw).strip(), 0)
    except ValueError:
        return None


def validate_romraider_xml(
    xml_text: str,
    *,
    rom_size: Optional[int] = None,
    emitted_records: Optional[List[dict]] = None,
    rom_bytes: Optional[bytes] = None,
    require_complete_axes: bool = False,
    require_inline_scaling: bool = False,
) -> dict:
    """Validate structure, scaling refs, unique names, bounds, nested axis extents and overlaps.

    Structural diagnostics only. Payload decoding, monotonicity, flat/pointer-like
    heuristics, known-bad matches and reader-orientation checks live in
    `audit_romraider_xml`, which calls this function and reuses its result.
    """
    errors: List[dict] = []
    warnings: List[dict] = []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        return {
            "schema": SCHEMA_VALIDATION_V1,
            "valid": False,
            "errors": [{"code": "xml_parse_error", "message": str(exc)}],
            "warnings": [],
            "summary": {"table_count": 0, "axis_count": 0},
        }

    rom_el = root.find(".//rom")
    if rom_el is None:
        errors.append({"code": "missing_rom_element", "message": "Missing <rom> root element"})
        return {"schema": SCHEMA_VALIDATION_V1, "valid": False, "errors": errors,
                "warnings": warnings, "summary": {"table_count": 0, "axis_count": 0}}

    romid = rom_el.find("./romid")
    if romid is None or romid.findtext("./ecuid") is None:
        errors.append({"code": "missing_romid_ecuid", "message": "Missing <romid>/<ecuid>"})

    root_scaling_elements = rom_el.findall("./scaling")
    declared_scalings = {s.attrib.get("name") for s in root_scaling_elements if s.attrib.get("name")}
    if require_inline_scaling and root_scaling_elements:
        errors.append({
            "code": "root_level_scalings_not_supported",
            "count": len(root_scaling_elements),
        })

    def _check_inline_scaling(element: ET.Element, table_name: str, axis_name: Optional[str], scale_ref: str) -> None:
        inline = element.findall("./scaling")
        label = {"table": table_name}
        if axis_name is not None:
            label["axis"] = axis_name
        if not scale_ref:
            if inline:
                errors.append({"code": "unexpected_inline_scaling", **label, "count": len(inline)})
            return
        names = [item.attrib.get("name", "") for item in inline]
        if len(inline) == 0:
            errors.append({
                "code": "missing_inline_scaling",
                **label,
                "scaling": scale_ref,
            })
        elif len(inline) > 1:
            errors.append({
                "code": "duplicate_inline_scaling",
                **label,
                "scaling": scale_ref,
                "inline_names": names,
            })
        elif names[0] != scale_ref:
            errors.append({
                "code": "inline_scaling_name_mismatch",
                **label,
                "scaling": scale_ref,
                "inline_name": names[0],
            })

    seen_names: Dict[str, int] = defaultdict(int)
    spans: List[Tuple[int, int, str]] = []
    axis_spans: List[Tuple[int, int, str]] = []
    top_tables = rom_el.findall("./table")
    axis_count = 0

    for tbl in top_tables:
        tname = tbl.attrib.get("name", "")
        seen_names[tname] += 1
        sc_ref = tbl.attrib.get("scaling", "")
        if require_inline_scaling:
            _check_inline_scaling(tbl, tname, None, sc_ref)
        elif sc_ref and sc_ref not in declared_scalings:
            inline_names = {item.attrib.get("name") for item in tbl.findall("./scaling")}
            if sc_ref not in inline_names:
                errors.append({"code": "missing_scaling_ref", "table": tname, "scaling": sc_ref})

        sa_s = tbl.attrib.get("storageaddress", "")
        st = tbl.attrib.get("storagetype", "uint16")
        width = _storage_width(st)
        try:
            sa = int(sa_s, 16)
        except ValueError:
            errors.append({"code": "invalid_storageaddress", "table": tname, "storageaddress": sa_s})
            continue
        sx = _parse_int_attr(tbl.attrib.get("sizex"), 1)
        sy = _parse_int_attr(tbl.attrib.get("sizey"), 1)
        if width <= 0 or sx is None or sy is None or sx <= 0 or sy <= 0:
            errors.append({"code": "invalid_table_geometry", "table": tname, "storagetype": st,
                           "sizex": tbl.attrib.get("sizex"), "sizey": tbl.attrib.get("sizey")})
            continue
        end_ex = sa + sx * sy * width
        if rom_size is not None and end_ex > rom_size:
            errors.append({"code": "out_of_rom_bounds", "table": tname, "storageaddress": sa_s,
                           "end_exclusive": end_ex, "rom_size": rom_size})
        spans.append((sa, end_ex, tname))

        has_x_axis = False
        has_y_axis = False
        seen_axis_names: Dict[str, int] = defaultdict(int)
        for ch in tbl.findall("./table"):
            axis_count += 1
            cname = ch.attrib.get("name", "")
            seen_axis_names[cname] += 1
            csc = ch.attrib.get("scaling", "")
            if require_inline_scaling:
                _check_inline_scaling(ch, tname, cname, csc)
            elif csc and csc not in declared_scalings:
                inline_names = {item.attrib.get("name") for item in ch.findall("./scaling")}
                if csc not in inline_names:
                    errors.append({"code": "missing_axis_scaling_ref", "table": tname,
                                   "axis": cname, "scaling": csc})
            atype = ch.attrib.get("type", "")
            if atype in ("X Axis", "Static X Axis"):
                has_x_axis = True
            elif atype in ("Y Axis", "Static Y Axis"):
                has_y_axis = True
            cst = ch.attrib.get("storagetype")
            csx = _parse_int_attr(ch.attrib.get("sizex"), 1)
            csy = _parse_int_attr(ch.attrib.get("sizey"), 1)
            if csx is None or csy is None or csx <= 0 or csy <= 0:
                errors.append({"code": "invalid_axis_geometry", "table": tname, "axis": cname,
                               "sizex": ch.attrib.get("sizex"), "sizey": ch.attrib.get("sizey")})
                continue
            if cst and _storage_width(cst) <= 0:
                errors.append({"code": "unsupported_axis_storagetype", "table": tname,
                               "axis": cname, "storagetype": cst})
                continue
            is_x_axis = atype in ("X Axis", "Static X Axis")
            declared_len = csx if is_x_axis else csy
            parent_len = sx if is_x_axis else sy
            if declared_len != parent_len:
                warnings.append({"code": "axis_length_mismatch", "table": tname, "axis": cname,
                                 "axis_type": atype, "declared_length": declared_len,
                                 "parent_dimension": parent_len})
            if require_complete_axes and atype.startswith("Static"):
                data_count = len(ch.findall("./data"))
                if data_count != declared_len:
                    errors.append({
                        "code": "static_axis_data_count_mismatch",
                        "table": tname,
                        "axis": cname,
                        "data_count": data_count,
                        "declared_length": declared_len,
                    })
            csa_s = ch.attrib.get("storageaddress", "")
            if csa_s:
                try:
                    csa = int(csa_s, 16)
                except ValueError:
                    errors.append({"code": "invalid_axis_storageaddress", "table": tname,
                                   "axis": cname, "storageaddress": csa_s})
                    continue
                cwidth = _storage_width(cst or "uint8") or 1
                cend = csa + csx * csy * cwidth
                if rom_size is not None and cend > rom_size:
                    errors.append({"code": "axis_out_of_rom_bounds", "table": tname, "axis": cname,
                                   "storageaddress": csa_s, "end_exclusive": cend, "rom_size": rom_size})
                axis_spans.append((csa, cend, f"{tname}/{cname}"))

        if require_complete_axes:
            tbl_type = tbl.attrib.get("type", "")
            if tbl_type == "3D" and not (has_x_axis and has_y_axis):
                errors.append({
                    "code": "missing_required_table_axes",
                    "table": tname,
                    "table_type": tbl_type,
                    "has_x_axis": has_x_axis,
                    "has_y_axis": has_y_axis,
                })
            elif tbl_type == "2D" and not has_y_axis:
                errors.append({
                    "code": "missing_required_table_axes",
                    "table": tname,
                    "table_type": tbl_type,
                    "has_x_axis": has_x_axis,
                    "has_y_axis": has_y_axis,
                })

        for aname, acnt in sorted(seen_axis_names.items()):
            if aname and acnt > 1:
                warnings.append({"code": "duplicate_axis_name", "table": tname, "axis": aname,
                                 "count": acnt})

    for tname, cnt in sorted(seen_names.items()):
        if cnt > 1:
            errors.append({"code": "duplicate_table_name", "table": tname, "count": cnt})

    # Detect overlapping table extents
    spans_sorted = sorted(spans, key=lambda x: (x[0], x[1]))
    for idx in range(len(spans_sorted) - 1):
        s1, e1, n1 = spans_sorted[idx]
        s2, e2, n2 = spans_sorted[idx + 1]
        if s2 < e1:
            warnings.append({"code": "overlapping_table_extents", "table_a": n1, "span_a": [s1, e1],
                             "table_b": n2, "span_b": [s2, e2]})

    # Axis extents: an exactly shared span is a legal shared axis, a partial overlap is a diagnostic
    axis_sorted = sorted(axis_spans, key=lambda x: (x[0], x[1], x[2]))
    for idx in range(len(axis_sorted) - 1):
        s1, e1, n1 = axis_sorted[idx]
        s2, e2, n2 = axis_sorted[idx + 1]
        if s2 < e1 and (s1, e1) != (s2, e2):
            warnings.append({"code": "overlapping_axis_extents", "axis_a": n1, "span_a": [s1, e1],
                             "axis_b": n2, "span_b": [s2, e2]})

    raw_count = sum(1 for r in (emitted_records or []) if r.get("semantic_confidence") == "unknown_raw_only")
    prov_count = sum(1 for r in (emitted_records or []) if r.get("semantic_confidence") == "provisional_donor_lead")
    cons_count = sum(1 for r in (emitted_records or []) if r.get("semantic_confidence") == "sh7058_consensus_lead")
    ver_count = sum(1 for r in (emitted_records or []) if r.get("semantic_confidence") == "target_verified")

    return {
        "schema": SCHEMA_VALIDATION_V1,
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "summary": {
            "table_count": len(top_tables),
            "axis_count": axis_count,
            "declared_scaling_count": len(declared_scalings),
            "overlap_warning_count": len(warnings),
            "target_verified_count": ver_count,
            "sh7058_consensus_lead_count": cons_count,
            "provisional_donor_lead_count": prov_count,
            "unknown_raw_only_count": raw_count,
        },
    }


def _assert_safe_output_dir(out_dir: Path) -> None:
    resolved_parts = [p.upper() for p in Path(out_dir).resolve().parts]
    if "CALIBRATIONS" in resolved_parts:
        raise ValueError(f"Refusing to write preview exports into protected CALIBRATIONS directory: {out_dir}")


def write_preview_bundle(
    out_dir: Path,
    stem: str,
    catalogue: dict,
    resolution: dict,
    *,
    rom_bytes: Optional[bytes] = None,
    allow_provisional_donor_names: bool = False,
    allow_provisional_donor_scalings: bool = False,
    allow_sh7058_consensus: bool = False,
    separate_const_flat: bool = False,
    protocol_profile: Optional[str] = None,
    skip_trivial: bool = False,
    include_scalars: bool = False,
    ncfc_report: Optional[dict] = None,
    expected_catalog_coverage: Optional[dict] = None,
    strict: bool = True,
) -> dict:
    """Build and validate in memory, then atomically write all 4 preview artifacts."""
    out_p = Path(out_dir)
    _assert_safe_output_dir(out_p)
    xml_text, prov, val, unres = generate_romraider_preview(
        catalogue,
        resolution,
        rom_bytes=rom_bytes,
        allow_provisional_donor_names=allow_provisional_donor_names,
        allow_provisional_donor_scalings=allow_provisional_donor_scalings,
        allow_sh7058_consensus=allow_sh7058_consensus,
        separate_const_flat=separate_const_flat,
        protocol_profile=protocol_profile,
        skip_trivial=skip_trivial,
        include_scalars=include_scalars,
        ncfc_report=ncfc_report,
        expected_catalog_coverage=expected_catalog_coverage,
    )
    if strict and not val["valid"]:
        raise ValueError(f"Preview XML failed strict validation: {val['errors']}")

    xml_path = out_p / f"{stem}.preview.xml"
    prov_path = out_p / f"{stem}.provenance.json"
    val_path = out_p / f"{stem}.validation.json"
    unres_path = out_p / f"{stem}.unresolved.json"

    atomic_write_text(xml_path, xml_text)
    atomic_write_json(prov_path, prov)
    atomic_write_json(val_path, val)
    atomic_write_json(unres_path, unres)
    return {
        "xml_path": str(xml_path),
        "provenance_path": str(prov_path),
        "validation_path": str(val_path),
        "unresolved_path": str(unres_path),
        "validation": val,
    }


# ---------------------------------------------------------------------------
# 3. Read-only XML Audit (WO70056)
# ---------------------------------------------------------------------------

SCHEMA_AUDIT_V1 = "sh705x-xml-audit-v1"
FLAT_DATA_METHOD = "all decoded elements share one value"
POINTER_LIKE_METHOD = "unsigned element value in [0x1000, rom_size) and 4-byte aligned"
POINTER_LIKE_THRESHOLD = 0.75
POINTER_LIKE_MIN_ELEMENTS = 4


def _sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _canonical_hex(value: int) -> str:
    return f"0x{value:05X}"


def _address_space_for(value: int) -> str:
    return "ram" if value >= 0xFFFF0000 else "rom_ea"


def _decode_storage(rom: bytes, offset: int, count: int, storagetype: str) -> Optional[List[int]]:
    """Decode big-endian elements for a supported raw storage type; None when undecodable."""
    width = _storage_width(storagetype)
    if width <= 0 or count <= 0 or offset < 0 or offset + count * width > len(rom):
        return None
    if width == 1:
        raw = rom[offset:offset + count]
        if storagetype.strip().lower() == "int8":
            return [b - 256 if b > 127 else b for b in raw]
        return list(raw)
    fmt = ">%dh" % count if storagetype.strip().lower() == "int16" else ">%dH" % count
    return list(struct.unpack_from(fmt, rom, offset))


def _monotonicity(values: List[int]) -> str:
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


def _index_reader_source(reader_source, rom_sha, reader_source_sha256, unavailable):
    """Index reader observations only when the source is pinned to the supplied ROM bytes."""
    src = reader_source or {}
    info = {
        "status": "absent",
        "schema": src.get("schema"),
        "source_sha256": reader_source_sha256,
        "declared_target_rom_sha256": src.get("target_rom_sha256"),
        "rom_sha256": rom_sha,
        "observation_count": 0,
        "address_count": 0,
    }
    if not reader_source:
        unavailable.append({
            "code": "reader_source_absent",
            "detail": "No hash-validated target reader source supplied; axis orientation versus "
                      "reader argument order is UNVERIFIED.",
        })
        return info, {}
    if rom_sha is None:
        info["status"] = "unverifiable_no_rom"
        unavailable.append({
            "code": "reader_source_unverifiable",
            "detail": "Reader orientation is validated against the target ROM SHA-256; no ROM bytes "
                      "were supplied, so no orientation evidence was applied.",
        })
        return info, {}
    if src.get("target_rom_sha256") != rom_sha:
        info["status"] = "hash_mismatch"
        unavailable.append({
            "code": "reader_source_hash_mismatch",
            "detail": "Reader source target_rom_sha256 does not match the supplied ROM; orientation "
                      "evidence was not applied.",
        })
        return info, {}
    index = {}
    for obs in src.get("observations", []) or []:
        try:
            addr = int(str(obs.get("address", "")), 16)
        except ValueError:
            continue
        key = _canonical_hex(addr)
        entry = index.setdefault(key, {
            "address": addr,
            "address_hex": key,
            "address_space": _address_space_for(addr),
            "observations": [],
        })
        entry["observations"].append({k: obs[k] for k in (
            "reader_id", "call_pc", "helper_hex", "axis1_address", "axis2_address", "axis_order",
        ) if obs.get(k) is not None})
    for entry in index.values():
        entry["observations"].sort(key=lambda o: json.dumps(o, sort_keys=True))
    info["status"] = "hash_validated"
    info["observation_count"] = sum(len(v["observations"]) for v in index.values())
    info["address_count"] = len(index)
    return info, index


def _index_known_bad(config, rom_sha, config_sha, unavailable):
    """Index known-bad addresses only from a configuration pinned to the supplied ROM bytes."""
    info = {
        "status": "absent",
        "source_sha256": config_sha,
        "declared_target_rom_sha256": (config or {}).get("target_rom_sha256"),
        "entry_count": 0,
        "addresses": [],
    }
    if not config:
        return info, []
    entries = config.get("entries") or []
    info["entry_count"] = len(entries)
    if rom_sha is None:
        info["status"] = "unverifiable_no_rom"
        unavailable.append({
            "code": "known_bad_unverifiable",
            "detail": "Known-bad input is pinned to a target ROM SHA-256; no ROM bytes were supplied, "
                      "so no known-bad rule was applied.",
        })
        return info, []
    if config.get("target_rom_sha256") != rom_sha:
        info["status"] = "hash_mismatch"
        unavailable.append({
            "code": "known_bad_hash_mismatch",
            "detail": "Known-bad input target_rom_sha256 does not match the supplied ROM; no "
                      "known-bad rule was applied.",
        })
        return info, []
    resolved = []
    for entry in entries:
        try:
            addr = int(str(entry.get("address", "")), 16)
        except ValueError:
            continue
        resolved.append({"address": addr, "address_hex": _canonical_hex(addr),
                         "reason": entry.get("reason")})
    resolved.sort(key=lambda e: e["address"])
    info["status"] = "hash_validated"
    info["addresses"] = [e["address_hex"] for e in resolved]
    return info, resolved


def _axis_orientation(xml_axes, observations):
    """Compare XML axis order with reader argument order; never transposes the source XML."""
    if not observations:
        return "unverified", "no_hash_validated_reader_observation"
    xml_by_role = {a["role"]: a for a in xml_axes if a.get("address") is not None}
    xml_axis1 = xml_by_role.get("axis1", {}).get("address")
    xml_axis2 = xml_by_role.get("axis2", {}).get("address")
    for obs in observations:
        order = obs.get("axis_order")
        if isinstance(order, list) and len(order) == 2:
            try:
                read1, read2 = int(str(order[0]), 16), int(str(order[1]), 16)
            except ValueError:
                continue
        elif obs.get("axis1_address") is not None:
            try:
                read1 = int(str(obs["axis1_address"]), 16)
                read2 = None
                if obs.get("axis2_address") is not None:
                    read2 = int(str(obs["axis2_address"]), 16)
            except ValueError:
                continue
        else:
            continue
        if read2 is None:
            if xml_axis1 == read1:
                return "consistent", "reader_axis_argument_order_matches_xml_order"
            if xml_axis2 == read1:
                return "swapped", "reader_axis_argument_order_is_transposed_versus_xml"
            continue
        if xml_axis1 == read1 and (xml_axis2 is None or xml_axis2 == read2):
            return "consistent", "reader_axis_argument_order_matches_xml_order"
        if xml_axis1 == read2 and (xml_axis2 is None or xml_axis2 == read1):
            return "swapped", "reader_axis_argument_order_is_transposed_versus_xml"
    return "unresolved", "reader_axis_addresses_do_not_match_xml_axes"


def audit_romraider_xml(
    xml_text: str,
    *,
    rom_bytes: Optional[bytes] = None,
    rom_size: Optional[int] = None,
    reader_source: Optional[dict] = None,
    reader_source_sha256: Optional[str] = None,
    known_bad_config: Optional[dict] = None,
    known_bad_sha256: Optional[str] = None,
    swapxy: str = "auto",
) -> dict:
    """Read-only, deterministic RomRaider XML audit.

    Structural diagnostics come from `validate_romraider_xml`. Optional target-ROM bytes add
    payload decoding, axis length/monotonicity and flat/pointer-like heuristics; known-bad and
    reader-orientation checks apply only when their inputs are pinned to the same ROM SHA-256.
    Nothing is repaired and the source XML is never rewritten or transposed.
    """
    if swapxy not in ("auto", "keep", "swap"):
        raise ValueError(f"swapxy must be 'auto', 'keep' or 'swap' (got {swapxy!r})")
    xml_sha = _sha256_hex(xml_text.encode("utf-8"))
    rom_sha = _sha256_hex(rom_bytes) if rom_bytes is not None else None
    size = rom_size if rom_size is not None else (len(rom_bytes) if rom_bytes is not None else None)
    base = validate_romraider_xml(xml_text, rom_size=size, rom_bytes=rom_bytes)
    errors = list(base["errors"])
    warnings = list(base["warnings"])
    unavailable: List[dict] = []
    if rom_bytes is None:
        unavailable.append({
            "code": "rom_absent",
            "detail": "No target ROM supplied; no payload, monotonicity, flat-data or pointer-like "
                      "diagnostic was computed.",
        })
    reader_info, reader_index = _index_reader_source(reader_source, rom_sha, reader_source_sha256, unavailable)
    known_bad_info, known_bad_entries = _index_known_bad(known_bad_config, rom_sha, known_bad_sha256, unavailable)

    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        root = None
    rom_el = root.find(".//rom") if root is not None else None
    tables: List[dict] = []
    if rom_el is not None:
        for tbl in rom_el.findall("./table"):
            name = tbl.attrib.get("name", "")
            try:
                sa = int(tbl.attrib.get("storageaddress", ""), 16)
            except ValueError:
                sa = None
            st = tbl.attrib.get("storagetype", "uint16")
            width = _storage_width(st)
            sx = _parse_int_attr(tbl.attrib.get("sizex"), 1)
            sy = _parse_int_attr(tbl.attrib.get("sizey"), 1)
            count = sx * sy if (sx and sy) else None
            nbytes = count * width if (count and width) else None
            end_ex = sa + nbytes if (sa is not None and nbytes) else None
            rec = {
                "name": name,
                "address": sa,
                "address_hex": _canonical_hex(sa) if sa is not None else None,
                "address_space": _address_space_for(sa) if sa is not None else None,
                "type": tbl.attrib.get("type"),
                "scaling": tbl.attrib.get("scaling"),
                "storagetype": st,
                "storage_width": width or None,
                "sizex": sx,
                "sizey": sy,
                "element_count": count,
                "byte_length": nbytes,
                "end_exclusive": end_ex,
                "in_rom_bounds": (end_ex <= size) if (end_ex is not None and size is not None) else None,
                "payload_status": "unavailable_no_rom",
                "distinct_value_count": None,
                "flat": None,
                "pointer_like": None,
                "known_bad_matches": [],
                "axes": [],
                "orientation": "unverified",
                "orientation_basis": "no_hash_validated_reader_source",
            }
            if rom_bytes is not None and count and width > 0 and sa is not None:
                values = _decode_storage(rom_bytes, sa, count, st)
                if values is None:
                    rec["payload_status"] = "out_of_bounds"
                else:
                    rec["payload_status"] = "decoded"
                    rec["distinct_value_count"] = len(set(values))
                    rec["flat"] = len(set(values)) <= 1
                    if rec["flat"]:
                        warnings.append({
                            "code": "flat_table_payload", "table": name,
                            "address_hex": rec["address_hex"], "method": FLAT_DATA_METHOD,
                        })
                    if width >= 2 and count >= POINTER_LIKE_MIN_ELEMENTS:
                        hits = sum(1 for v in values if 0x1000 <= v < len(rom_bytes) and v % 4 == 0)
                        fraction = hits / float(count)
                        is_pointer_like = fraction >= POINTER_LIKE_THRESHOLD
                        rec["pointer_like"] = {
                            "is_pointer_like": is_pointer_like,
                            "method": POINTER_LIKE_METHOD,
                            "threshold": POINTER_LIKE_THRESHOLD,
                            "fraction": round(fraction, 4),
                        }
                        if is_pointer_like:
                            warnings.append({
                                "code": "pointer_like_payload", "table": name,
                                "address_hex": rec["address_hex"], "method": POINTER_LIKE_METHOD,
                                "threshold": POINTER_LIKE_THRESHOLD, "fraction": round(fraction, 4),
                            })
            for kb in known_bad_entries:
                if sa is not None and end_ex is not None and sa <= kb["address"] < end_ex:
                    rec["known_bad_matches"].append(dict(kb))
                    warnings.append({
                        "code": "known_bad_address_present", "table": name,
                        "address_hex": kb["address_hex"], "reason": kb["reason"],
                    })

            axis_els = tbl.findall("./table")
            for ch in axis_els:
                atype = ch.attrib.get("type")
                is_x_axis = atype in ("X Axis", "Static X Axis")
                role = "axis1" if (is_x_axis or len(axis_els) == 1) else "axis2"
                try:
                    csa = int(ch.attrib.get("storageaddress", ""), 16)
                except ValueError:
                    csa = None
                cst = ch.attrib.get("storagetype")
                csx = _parse_int_attr(ch.attrib.get("sizex"), 1)
                csy = _parse_int_attr(ch.attrib.get("sizey"), 1)
                axis_len = (csx if is_x_axis else csy) if (csx and csy) else None
                ax = {
                    "name": ch.attrib.get("name"),
                    "axis_type": atype,
                    "role": role,
                    "address": csa,
                    "address_hex": _canonical_hex(csa) if csa is not None else None,
                    "storagetype": cst,
                    "declared_length": axis_len,
                    "payload_status": "static_grid_no_storage" if csa is None else "unavailable_no_rom",
                    "decoded_length": None,
                    "monotonicity": None,
                }
                if csa is not None and cst and axis_len and rom_bytes is not None:
                    decoded = _decode_storage(rom_bytes, csa, axis_len, cst)
                    if decoded is None:
                        ax["payload_status"] = "out_of_bounds"
                    else:
                        ax["payload_status"] = "decoded"
                        ax["decoded_length"] = len(decoded)
                        ax["monotonicity"] = _monotonicity(decoded)
                        if ax["monotonicity"] == "non_monotonic":
                            warnings.append({
                                "code": "non_monotonic_axis", "table": name,
                                "axis": ax["name"], "address_hex": ax["address_hex"],
                                "monotonicity": "non_monotonic",
                            })
                rec["axes"].append(ax)

            obs_key = rec["address_hex"]
            observations = reader_index.get(obs_key, {}).get("observations", []) if obs_key else []
            orient, basis = _axis_orientation(rec["axes"], observations)
            if swapxy == "swap" and orient in ("consistent", "swapped"):
                flipped = "swapped" if orient == "consistent" else "consistent"
                warnings.append({"code": "swapxy_override_applied", "table": name,
                                 "reported_from": orient, "reported_to": flipped})
                basis = basis + "; swapxy=swap override applied to the reported orientation only"
                orient = flipped
            elif swapxy == "keep":
                basis = basis + "; swapxy=keep asserts the source XML axis order"
            for ax in rec["axes"]:
                ax["orientation"] = orient
                ax["orientation_basis"] = basis
            rec["orientation"] = orient
            rec["orientation_basis"] = basis
            tables.append(rec)

    address_index: Dict[str, dict] = {}
    for rec in tables:
        if rec["address_hex"]:
            entry = address_index.setdefault(rec["address_hex"], {"roles": [], "names": []})
            if "table" not in entry["roles"]:
                entry["roles"].append("table")
            entry["names"].append(rec["name"])
        for ax in rec["axes"]:
            if ax["address_hex"]:
                entry = address_index.setdefault(ax["address_hex"], {"roles": [], "names": []})
                if "axis" not in entry["roles"]:
                    entry["roles"].append("axis")
                entry["names"].append(ax["name"])

    all_axes = [ax for rec in tables for ax in rec["axes"]]
    payload_counts = defaultdict(int)
    for rec in tables:
        payload_counts[rec["payload_status"]] += 1
    axis_payload_counts = defaultdict(int)
    for ax in all_axes:
        axis_payload_counts[ax["payload_status"]] += 1
    orientation_counts = defaultdict(int)
    for rec in tables:
        orientation_counts[rec["orientation"]] += 1

    doc = {
        "schema": SCHEMA_AUDIT_V1,
        "output_schema_version": DATA_MODEL_VERSION,
        "read_only": True,
        "xml_modified": False,
        "inputs": {
            "xml_sha256": xml_sha,
            "rom_sha256": rom_sha,
            "rom_size_bytes": size,
            "reader_source_sha256": reader_source_sha256,
            "known_bad_sha256": known_bad_sha256,
            "swapxy": swapxy,
        },
        "valid": not errors,
        "errors": errors,
        "warnings": warnings,
        "unavailable_evidence": unavailable,
        "reader_source": reader_info,
        "known_bad_config": known_bad_info,
        "tables": tables,
        "address_index": address_index,
        "summary": {
            "table_count": len(tables),
            "axis_count": len(all_axes),
            "error_count": len(errors),
            "warning_count": len(warnings),
            "unavailable_count": len(unavailable),
            "table_payload_status_counts": dict(sorted(payload_counts.items())),
            "axis_payload_status_counts": dict(sorted(axis_payload_counts.items())),
            "flat_table_count": sum(1 for rec in tables if rec["flat"]),
            "pointer_like_table_count": sum(
                1 for rec in tables if rec["pointer_like"] and rec["pointer_like"]["is_pointer_like"]),
            "known_bad_hit_count": sum(len(rec["known_bad_matches"]) for rec in tables),
            "axis_monotonic_count": sum(
                1 for ax in all_axes if ax["monotonicity"] not in (None, "non_monotonic")),
            "axis_non_monotonic_count": sum(1 for ax in all_axes if ax["monotonicity"] == "non_monotonic"),
            "orientation_counts": dict(sorted(orientation_counts.items())),
        },
    }
    return doc


# Deferred to break the workbench <-> xml-export import cycle, so this module (and its
# synthetic tests) can be imported directly as well as through the workbench CLI.
from nissan_sh705x_workbench import load_any_rom, parse_nissan_metadata  # noqa: E402


def xml_audit_main(argv: Optional[List[str]] = None) -> int:
    """Read-only `xml-audit` command: deterministic JSON plus a concise console summary."""
    ap = argparse.ArgumentParser(
        prog="xml-audit",
        description="Read-only RomRaider XML structural and payload audit (WO70056)",
    )
    ap.add_argument("--xml", required=True, help="RomRaider definition XML to audit (never modified)")
    ap.add_argument("--rom", help="Optional target ROM (.bin/.zip/.s19/.hex/.dat) for payload checks")
    ap.add_argument("--reader-source", help="Optional JSON reader-observation source pinned by target ROM SHA-256")
    ap.add_argument("--known-bad", help="Optional JSON known-bad address configuration pinned by target ROM SHA-256")
    ap.add_argument("--swapxy", choices=["auto", "keep", "swap"], default="auto",
                    help="Reported axis orientation override; never rewrites the source XML")
    ap.add_argument("--json-out", help="Write deterministic audit JSON here instead of stdout")
    args = ap.parse_args(argv)

    xml_text = Path(args.xml).read_text(encoding="utf-8")
    rom_bytes = load_any_rom(Path(args.rom)) if args.rom else None
    reader_doc = reader_sha = None
    if args.reader_source:
        raw = Path(args.reader_source).read_bytes()
        reader_sha = _sha256_hex(raw)
        reader_doc = json.loads(raw.decode("utf-8"))
    known_doc = known_sha = None
    if args.known_bad:
        raw = Path(args.known_bad).read_bytes()
        known_sha = _sha256_hex(raw)
        known_doc = json.loads(raw.decode("utf-8"))

    doc = audit_romraider_xml(
        xml_text,
        rom_bytes=rom_bytes,
        reader_source=reader_doc,
        reader_source_sha256=reader_sha,
        known_bad_config=known_doc,
        known_bad_sha256=known_sha,
        swapxy=args.swapxy,
    )
    payload = json.dumps(doc, indent=2, sort_keys=True) + "\n"
    if args.json_out:
        atomic_write_text(Path(args.json_out), payload)
    else:
        sys.stdout.write(payload)
    summary = doc["summary"]
    sys.stderr.write(
        "xml-audit: tables={} axes={} errors={} warnings={} unavailable={} valid={}\n".format(
            summary["table_count"], summary["axis_count"], summary["error_count"],
            summary["warning_count"], summary["unavailable_count"], doc["valid"],
        )
    )
    if getattr(args, "axis_isolation_jsonl", None):
        from lib.romtool.axis_isolation import load_axis_isolation_summary
        iso_sum = load_axis_isolation_summary(args.axis_isolation_jsonl)
        iso_out = Path(args.out_dir) / f"{args.stem}_axis_isolation_provenance.json"
        iso_out.write_text(json.dumps(iso_sum, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        doc["axis_isolation_summary"] = iso_sum
        if args.json_out:
            atomic_write_text(Path(args.json_out), json.dumps(doc, indent=2, sort_keys=True) + "\n")
    return 0 if doc["valid"] else 1


# ---------------------------------------------------------------------------
# Standalone CLI
# ---------------------------------------------------------------------------

def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="SH705x Milestone 4 resolver & preview-first RomRaider XML exporter")
    ap.add_argument("--catalogue", help="Milestone 2 per-address catalogue JSON path")
    ap.add_argument("--rom", help="Optional target ROM (.bin/.zip/.s19/.hex/.dat) to scan directly or enrich <romid>")
    ap.add_argument("--ref-index", help="Optional Milestone 3 reference index JSON path")
    ap.add_argument("--a2l-matches", help="Optional a2l_structural_matcher --json-out JSON path")
    ap.add_argument("--exemplar-matches", help="Optional context scanner exemplar_matches.json artifact")
    ap.add_argument("--out-dir", required=True, help="Output directory (never CALIBRATIONS/)")
    ap.add_argument("--stem", required=True, help="Filename stem for preview bundle")
    ap.add_argument("--allow-provisional-donor-names", action="store_true", help="Include [PROVISIONAL] donor table names (still keeps Raw scaling)")
    ap.add_argument("--sh7058-consensus", help="Optional JSON map of SH7058 donor consensus / M4R quarantine entries keyed by address hex")
    ap.add_argument("--allow-sh7058-consensus", action="store_true", help="Opt-in promotion of non-quarantined SH7058 consensus names & scalings")
    ap.add_argument("--separate-const-flat", action="store_true", help="Route <=2-distinct-byte constant surfaces into [System & Non-Tunable // Constant Surfaces]")
    ap.add_argument(
        "--protocol-profile",
        choices=list(VALID_PROTOCOL_PROFILES),
        default=None,
        help="Explicit export protocol preset (`pre-dec5-conservative` strict default vs `dec5-shift` consensus+quarantine)",
    )
    ap.add_argument("--skip-trivial", action="store_true", help="Move <=2-distinct-byte constant blobs to unresolved report")
    ap.add_argument("--include-scalars", action="store_true", help="Emit classified 1D scalar <table/> entries from sh705x_semantic_context")
    ap.add_argument("--no-strict", action="store_true", help="Write preview bundle even if validation reports errors")
    ap.add_argument(
        "--axis-isolation-jsonl",
        help="Optional axis_isolation.jsonl for structural binding provenance (non-promoting).",
    )
    ap.add_argument(
        "--table-binding-decisions",
        help="Optional table_binding_decisions.json (sh705x-table-binding-decisions-v1) that authoritatively controls axis binding consumption.",
    )
    args = ap.parse_args(argv)

    if not args.catalogue and not args.rom:
        ap.error("Supply at least one of --catalogue or --rom")

    if args.protocol_profile == PROTOCOL_PRE_DEC5_CONSERVATIVE and (
        args.allow_sh7058_consensus or args.separate_const_flat
    ):
        ap.error("--protocol-profile pre-dec5-conservative cannot be combined with --allow-sh7058-consensus or --separate-const-flat")

    rom_bytes = load_any_rom(Path(args.rom)) if args.rom else None
    if args.catalogue:
        catalogue = json.loads(Path(args.catalogue).read_text(encoding="utf-8"))
    else:
        assert rom_bytes is not None
        helpers = discover_helpers(rom_bytes)
        calls = extract_calls(rom_bytes, helpers)
        scan_doc = build_scan_export(args.rom, rom_bytes, helpers, calls)
        catalogue = to_per_address_catalogue(scan_doc)
        catalogue["implicit_grids"] = {f"0x{k:05X}": v for k, v in extract_implicit_grids(rom_bytes, helpers).items()}

    crossref = None
    if args.ref_index:
        ref_idx = json.loads(Path(args.ref_index).read_text(encoding="utf-8"))
        crossref = match_target_against_index(catalogue, ref_idx, target_rom=rom_bytes)
    if args.a2l_matches:
        a2l_doc = json.loads(Path(args.a2l_matches).read_text(encoding="utf-8"))
        a2l_addrs = a2l_doc.get("addresses", {})
        if crossref is None:
            crossref = {"candidates": {}}
        cands_map = crossref.setdefault("candidates", {})
        for addr_hex, leads in a2l_addrs.items():
            entry = cands_map.setdefault(addr_hex, {})
            entry.setdefault("a2l_same_address_hits", []).extend(leads)

    exemplar_matches = None
    if args.exemplar_matches:
        exemplar_matches = json.loads(Path(args.exemplar_matches).read_text(encoding="utf-8"))
        if exemplar_matches.get("schema") != "nissan-exemplar-match-v1":
            ap.error("--exemplar-matches has an unsupported schema")
        target_sha = str(
            ((catalogue.get("manifest") or {}).get("input") or {}).get("decoded_rom_sha256") or ""
        ).lower()
        if str(exemplar_matches.get("target_rom_sha256") or "").lower() != target_sha:
            ap.error("--exemplar-matches target ROM SHA-256 does not match --catalogue")

    sh7058_cons = json.loads(Path(args.sh7058_consensus).read_text(encoding="utf-8")) if args.sh7058_consensus else None

    binding_doc = None
    binding_path = None
    if args.table_binding_decisions:
        binding_path = Path(args.table_binding_decisions)
    elif getattr(args, "axis_isolation_jsonl", None):
        sibling = Path(args.axis_isolation_jsonl).with_name("table_binding_decisions.json")
        if sibling.is_file():
            binding_path = sibling
    if binding_path is not None:
        from lib.romtool.axis_isolation import (
            index_table_binding_decisions,
            load_table_binding_decisions,
        )
        loaded = load_table_binding_decisions(binding_path)
        if loaded.get("present"):
            binding_doc = index_table_binding_decisions(loaded)

    resolution = resolve_candidate_evidence(
        catalogue,
        crossref,
        sh7058_consensus=sh7058_cons,
        exemplar_matches=exemplar_matches,
        table_binding_decisions=binding_doc,
        table_binding_decisions_path=str(binding_path) if binding_path is not None else None,
    )
    result = write_preview_bundle(
        Path(args.out_dir),
        args.stem,
        catalogue,
        resolution,
        rom_bytes=rom_bytes,
        allow_provisional_donor_names=args.allow_provisional_donor_names,
        allow_sh7058_consensus=args.allow_sh7058_consensus,
        separate_const_flat=args.separate_const_flat,
        protocol_profile=args.protocol_profile,
        skip_trivial=args.skip_trivial,
        strict=not args.no_strict,
    )
    print(
        f"Exported preview XML ({result['validation']['summary']['table_count']} tables, "
        f"valid={result['validation']['valid']}) -> {result['xml_path']}"
    )
    if args.include_scalars and rom_bytes is not None:
        from sh705x_semantic_context import build_semantic_context_report  # noqa: E402

        ctx = build_semantic_context_report(rom_bytes, rom_label=Path(args.rom).name if args.rom else args.stem)
        scalar_classes = {"scalar_compare", "scalar_bitmask", "scalar_arith", "scalar_direct_read"}
        xml_path = Path(result["xml_path"])
        tree = ET.parse(xml_path)
        rom_el = tree.getroot().find(".//rom")
        if rom_el is not None:
            existing_addrs = {t.get("storageaddress") for t in rom_el.findall("table") if t.get("storageaddress")}
            added = 0
            for sc in ctx.get("scalar_candidates", []):
                uclass = sc.get("usage_class")
                addr_hex = sc.get("address_hex")
                if uclass not in scalar_classes or not addr_hex or addr_hex in existing_addrs:
                    continue
                stype = sc.get("inferred_storage") or "uint16"
                raw_sc = RAW_SCALINGS.get(stype, RAW_SCALINGS["uint16"])
                sc_tbl = ET.SubElement(
                    rom_el,
                    "table",
                    {
                        "name": f"RAW_{addr_hex}_1D_{uclass}_{stype}",
                        "category": f"Raw Discovered Scalars ({uclass})",
                        "type": "1D",
                        "scaling": raw_sc["name"],
                        "storageaddress": addr_hex,
                        "storagetype": stype,
                        "endian": "big",
                        "sizex": "1",
                        "sizey": "1",
                    },
                )
                ET.SubElement(sc_tbl, "scaling", {k: str(v) for k, v in raw_sc.items()})
                existing_addrs.add(addr_hex)
                added += 1
            ET.indent(tree, space="  ")
            tree.write(xml_path, encoding="utf-8", xml_declaration=True)
            print(f"Appended {added} classified 1D scalar tables -> {xml_path}")
    if getattr(args, "axis_isolation_jsonl", None):
        from lib.romtool.axis_isolation import load_axis_isolation_summary
        iso_sum = load_axis_isolation_summary(args.axis_isolation_jsonl)
        iso_out = Path(args.out_dir) / f"{args.stem}_axis_isolation_provenance.json"
        iso_out.write_text(json.dumps(iso_sum, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        # record non-promoting provenance sidecar only; XML semantics unchanged
        prov_path = Path(args.out_dir) / f"{args.stem}.provenance.json"
        if prov_path.exists():
            prov = json.loads(prov_path.read_text(encoding="utf-8"))
            prov["axis_isolation_summary"] = iso_sum
            atomic_write_json(prov_path, prov)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
