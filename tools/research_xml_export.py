"""Research-only XML export for broad reverse-engineering discovery.

This module deliberately separates candidate inclusion from calibration authority:
- bounded table candidates can appear even when geometry or axis evidence conflicts;
- the XML contains raw identity scalings and non-semantic names only;
- all competing geometry and semantic/donor leads remain in a sidecar ledger;
- the ordinary definition exporter and its eligibility rules are not modified.
"""
from __future__ import annotations

import copy
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

TOOLS_DIR = Path(__file__).resolve().parent
ROOT_DIR = TOOLS_DIR.parent
for _path in (str(ROOT_DIR), str(TOOLS_DIR)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from romraider_xml_export import (
    PROTOCOL_PRE_DEC5_CONSERVATIVE,
    _assert_safe_output_dir,
    generate_romraider_preview,
    validate_romraider_xml,
)
from sh705x_discovery_v2 import atomic_write_json, atomic_write_text

SCHEMA_EXPLORATORY_V1 = "nissan-sh705x-exploratory-hypotheses-v1"
RESEARCH_CATEGORY = "RESEARCH ONLY - NON-TUNABLE - DO NOT USE FOR CALIBRATION"


def _bounded_variant(entry: dict, variant: dict, rom_size: int) -> bool:
    """Require an actual ROM-offset span; discovery claims alone are insufficient."""
    if not variant.get("in_bounds"):
        return False
    try:
        start = int(entry.get("address"))
        length = int(variant.get("byte_length") or 0)
        end = int(variant.get("end_exclusive") or (start + length))
    except (TypeError, ValueError):
        return False
    return 0 <= start < rom_size and length > 0 and end == start + length and end <= rom_size


def prepare_exploratory_resolution(
    resolution: dict,
    *,
    rom_size: int,
) -> Tuple[dict, dict]:
    """Make a raw-only XML view while retaining original evidence separately.

    A candidate is admitted when at least one geometry hypothesis is bounded in
    the supplied ROM. Conflicting geometries are not silently resolved: the XML
    uses one deterministic display geometry, while every alternative is recorded
    in the hypotheses sidecar. Non-ROM address spaces and unbounded spans are
    retained in that ledger but not emitted into XML.
    """
    display = copy.deepcopy(resolution)
    hypotheses: List[dict] = []
    emitted_candidate_count = 0

    for original, row in zip(
        resolution.get("resolved_candidates") or [],
        display.get("resolved_candidates") or [],
    ):
        variants = copy.deepcopy(original.get("all_geometry_variants") or [])
        addr = original.get("address")
        address_space = original.get("address_space")
        bounded = [
            variant for variant in variants
            if address_space in (None, "rom_ea", "rom_offset")
            and _bounded_variant(original, variant, rom_size)
        ]

        original_primary = original.get("primary_geometry")
        chosen = None
        if original_primary is not None:
            chosen = next(
                (v for v in bounded if v == original_primary),
                None,
            )
        if chosen is None and bounded:
            # Preserve scanner ordering: it is deterministic and is evidence,
            # not an assertion that this interpretation is semantically correct.
            chosen = bounded[0]

        if chosen is not None:
            row["primary_geometry"] = copy.deepcopy(chosen)
            row["export_eligibility"] = "eligible_research_raw"
            row["semantic_confidence"] = "research_hypothesis_only"
            # Prevent the RomRaider XML itself from inheriting any semantic
            # name, conversion, category or axis proposal.
            row["target_verified"] = None
            row["sh7058_consensus"] = None
            row["provisional_lead"] = None
            row["exemplar_match"] = None
            row["m4r_quarantined"] = False
            row["axes"] = [
                {k: v for k, v in axis.items() if k != "resolved_axis"}
                for axis in (row.get("axes") or [])
            ]
            # A conflicting axis-role proposal may contain multiple descriptors
            # for the same role. Keep one display axis per role in XML; the
            # full competing set remains in the sidecar.
            unique_axes = []
            seen_roles = set()
            for axis in row["axes"]:
                role = axis.get("role")
                if role in seen_roles:
                    continue
                seen_roles.add(role)
                unique_axes.append(axis)
            row["axes"] = unique_axes
            emitted_candidate_count += 1
        else:
            row["export_eligibility"] = (
                "excluded_non_rom_address_space"
                if address_space not in (None, "rom_ea", "rom_offset")
                else "excluded_no_bounded_geometry"
            )

        geometry_hypotheses = []
        for index, variant in enumerate(variants, start=1):
            is_bounded = (
                address_space in (None, "rom_ea", "rom_offset")
                and _bounded_variant(original, variant, rom_size)
            )
            geometry_hypotheses.append({
                "hypothesis_id": f"{original.get('address_hex', 'UNKNOWN')}:G{index}",
                "variant_index": index,
                "bounded_in_target_rom": is_bounded,
                "selected_for_xml_display": bool(chosen is not None and variant == chosen),
                "geometry": variant,
            })

        hypotheses.append({
            "candidate_id": original.get("candidate_id"),
            "address": addr,
            "address_hex": original.get("address_hex"),
            "address_space": address_space,
            "xml_status": "emitted_raw_only" if chosen is not None else "not_emitted",
            "xml_exclusion_reason": None if chosen is not None else row["export_eligibility"],
            "original_structural_confidence": original.get("structural_confidence"),
            "original_export_eligibility": original.get("export_eligibility"),
            "geometry_hypotheses": geometry_hypotheses,
            "axis_hypotheses": original.get("axes") or [],
            "semantic_hypotheses": {
                "target_verified": original.get("target_verified"),
                "sh7058_consensus": original.get("sh7058_consensus"),
                "provisional_lead": original.get("provisional_lead"),
                "exemplar_match": original.get("exemplar_match"),
                "donor_leads": original.get("donor_leads"),
            },
            "xml_semantics_promoted": False,
        })

    # Scalars get raw display entries only. Retain their original match suggestions
    # in the sidecar, rather than exposing those suggestions as XML scalings.
    original_scalars = copy.deepcopy(resolution.get("resolved_scalars") or [])
    display["resolved_scalars"] = [
        {k: v for k, v in scalar.items() if k != "resolved_scalar"}
        for scalar in (display.get("resolved_scalars") or [])
    ]

    hypotheses_doc = {
        "schema": SCHEMA_EXPLORATORY_V1,
        "output_type": "exploratory_non_tunable",
        "purpose": "Broad reverse-engineering backdrop for testing candidate tables, axes and cross-ROM hypotheses.",
        "tuning_allowed": False,
        "flash_eligible": False,
        "rom_write_eligible": False,
        "semantic_equivalence_asserted": False,
        "xml_semantics_promoted": False,
        "target_rom_sha256": resolution.get("target_rom_sha256"),
        "candidate_count": len(hypotheses),
        "candidate_emitted_raw_count": emitted_candidate_count,
        "candidate_not_emitted_count": len(hypotheses) - emitted_candidate_count,
        "geometry_hypothesis_count": sum(len(item["geometry_hypotheses"]) for item in hypotheses),
        "candidates": hypotheses,
        "scalar_hypotheses": original_scalars,
        "code_twin_hypotheses": copy.deepcopy(resolution.get("code_twin_matches") or []),
    }
    return display, hypotheses_doc


def write_exploratory_preview_bundle(
    out_dir: Path | str,
    stem: str,
    catalogue: dict,
    resolution: dict,
    *,
    rom_bytes: bytes,
    kb_match_context: Optional[dict] = None,
    include_scalars: bool = True,
    strict: bool = True,
) -> dict:
    """Write an unmistakably research-only XML plus validation and hypothesis sidecars."""
    out_p = Path(out_dir)
    _assert_safe_output_dir(out_p)
    display_resolution, hypotheses = prepare_exploratory_resolution(
        resolution,
        rom_size=len(rom_bytes),
    )

    xml_text, provenance, _base_validation, unresolved = generate_romraider_preview(
        catalogue,
        display_resolution,
        rom_bytes=rom_bytes,
        allow_provisional_donor_names=False,
        allow_provisional_donor_scalings=False,
        allow_sh7058_consensus=False,
        separate_const_flat=False,
        protocol_profile=PROTOCOL_PRE_DEC5_CONSERVATIVE,
        skip_trivial=False,
        include_scalars=include_scalars,
    )

    # Stamp the XML at every practical entry point. These labels are deliberately
    # redundant because the file must never be mistaken for a calibration release.
    root = ET.fromstring(xml_text)
    rom_el = root.find("./rom")
    if rom_el is None:
        raise ValueError("Exploratory XML has no <rom> element")
    romid = rom_el.find("./romid")
    if romid is not None:
        xmlid = romid.find("./xmlid")
        if xmlid is not None:
            xmlid.text = f"RESEARCH_ONLY_{xmlid.text or stem}"
    rom_el.insert(0, ET.Comment(
        " RESEARCH ONLY / NON-TUNABLE / NOT FLASH-ELIGIBLE / DO NOT USE TO MODIFY AN ECU. "
        "All table values and axes are raw display data; consult the hypotheses JSON. "
    ))
    for table in rom_el.findall("./table"):
        old_name = table.get("name") or "UNNAMED"
        if not old_name.startswith("RESEARCH_ONLY_"):
            table.set("name", f"RESEARCH_ONLY_{old_name}")
        table.set("category", RESEARCH_CATEGORY)
    ET.indent(root, space="  ")
    xml_text = '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n"

    provenance = copy.deepcopy(provenance)
    provenance["schema"] = "nissan-sh705x-exploratory-provenance-v1"
    provenance["output_type"] = "exploratory_non_tunable"
    provenance["tuning_allowed"] = False
    provenance["flash_eligible"] = False
    provenance["rom_write_eligible"] = False
    provenance["semantic_equivalence_asserted"] = False
    provenance["xml_semantics_promoted"] = False
    provenance["warning"] = (
        "Research-only candidate visualization. Do not use for calibration changes, tuning or flashing."
    )
    for record in provenance.get("emitted_tables") or []:
        record["output_type"] = "exploratory_non_tunable"
        record["tuning_allowed"] = False
        record["flash_eligible"] = False
        record["semantic_hypotheses_in_sidecar"] = True

    validation = validate_romraider_xml(
        xml_text,
        rom_size=len(rom_bytes),
        emitted_records=provenance.get("emitted_tables") or [],
        require_complete_axes=True,
        require_inline_scaling=True,
    )
    validation.setdefault("summary", {})["output_type"] = "exploratory_non_tunable"
    validation["summary"]["candidate_emitted_raw_count"] = len(provenance.get("emitted_tables") or [])
    validation["summary"]["tuning_allowed"] = False

    unresolved = copy.deepcopy(unresolved)
    unresolved["output_type"] = "exploratory_non_tunable"
    unresolved["tuning_allowed"] = False
    unresolved["unresolved_items"] = list(unresolved.get("unresolved_items") or [])
    unresolved["unresolved_count"] = len(unresolved["unresolved_items"])

    match_context = kb_match_context or {}
    hypotheses["kb_match_context"] = {
        "summary": match_context.get("summary"),
        "exemplar_selection": match_context.get("exemplar_selection"),
        # Preserve the entire set of matcher proposals, including alternate
        # donor names and unresolved axis/scalar suggestions, outside the XML.
        "target_verified_semantics": match_context.get("target_verified_semantics"),
        "sh7058_consensus": match_context.get("sh7058_consensus"),
        "provisional_leads": match_context.get("provisional_leads"),
        "axis_resolutions": match_context.get("axis_resolutions"),
        "scalar_resolutions": match_context.get("scalar_resolutions"),
        "template_library_match_report": match_context.get("template_library_match_report"),
    }

    if strict and not validation.get("valid"):
        raise ValueError(f"Exploratory XML failed structural validation: {validation.get('errors')}")

    paths = {
        "xml_path": out_p / f"{stem}.exploratory.xml",
        "provenance_path": out_p / f"{stem}.exploratory.provenance.json",
        "validation_path": out_p / f"{stem}.exploratory.validation.json",
        "unresolved_path": out_p / f"{stem}.exploratory.unresolved.json",
        "hypotheses_path": out_p / f"{stem}.exploratory.hypotheses.json",
    }
    atomic_write_text(paths["xml_path"], xml_text)
    atomic_write_json(paths["provenance_path"], provenance)
    atomic_write_json(paths["validation_path"], validation)
    atomic_write_json(paths["unresolved_path"], unresolved)
    atomic_write_json(paths["hypotheses_path"], hypotheses)

    return {
        **{key: str(value) for key, value in paths.items()},
        "validation": validation,
        "hypotheses_summary": {
            "candidate_count": hypotheses["candidate_count"],
            "candidate_emitted_raw_count": hypotheses["candidate_emitted_raw_count"],
            "candidate_not_emitted_count": hypotheses["candidate_not_emitted_count"],
            "geometry_hypothesis_count": hypotheses["geometry_hypothesis_count"],
        },
        "output_type": "exploratory_non_tunable",
        "tuning_allowed": False,
        "flash_eligible": False,
    }
