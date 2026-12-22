"""Read-only, donor-only Nissan calibration template library provider."""
from __future__ import annotations

import csv
import hashlib
import json
import re
import struct
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Optional


LIBRARY_SCHEMA = "nissan-calibration-template-library-v0.1"
MATCH_SCHEMA = "nissan-template-library-match-v1"
MANIFEST_NAME = "nissan_template_library_manifest_v0_1.json"
MANIFEST_SHA256 = "200af608f75681269ffc53b034c9cf279ea6da17f7218feb3e38d670d19650dd"
INPUT_FILES = {
    "table_definitions": "table_definition_registry_v1.tsv",
    "table_rom_assignments": "table_rom_assignment_registry_v1.tsv",
    "verified_labels": "verified_label_links_v1.tsv",
}
OUTPUT_FILES = {
    "table_families": "nissan_table_family_profiles_v0_1.tsv",
    "geometry_variants": "nissan_table_geometry_variants_v0_1.tsv",
    "payload_exemplars": "nissan_payload_exemplar_index_v0_1.tsv",
    "axis_templates": "nissan_axis_value_templates_v0_1.tsv",
    "axis_occurrences": "nissan_axis_template_occurrences_v0_1.tsv",
    "family_cooccurrence": "nissan_table_family_cooccurrence_v0_1.tsv",
}
_STORAGE_FORMATS = {
    "uint8": ">B",
    "ubyte": ">B",
    "int8": ">b",
    "sbyte": ">b",
    "uint16": ">H",
    "uword": ">H",
    "int16": ">h",
    "sword": ">h",
    "uint32": ">I",
    "ulong": ">I",
    "int32": ">i",
    "slong": ">i",
}
_COHORT_PROCESSORS = {
    "SH7058_1MiB": "SH7058",
    "SH7055_512KiB": "SH7055",
}
_EXACT_ASSIGNMENT_TIERS = {
    "EXACT_FID_IDENTITY_ONLY",
    "EXACT_FID_PLUS_BYTE_AND_GEOMETRY",
}


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


_TEXT_SUFFIXES = {".json", ".jsonl", ".md", ".tsv", ".csv", ".txt"}


def _canonical_bytes(path: Path) -> bytes:
    """Read repository-canonical bytes, normalising CRLF text in memory only."""
    data = path.read_bytes()
    if path.suffix.lower() in _TEXT_SUFFIXES:
        return data.replace(b"\r\n", b"\n")
    return data


def _json_value(value: str, *, fallback: Any) -> Any:
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return fallback


def _integer(value: Any) -> Optional[int]:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        return int(text, 0)
    except ValueError:
        try:
            return int(text)
        except ValueError:
            return None


def _processor_family(value: Any) -> str:
    profile = re.sub(r"[^A-Z0-9]", "", str(value or "").upper())
    for family in ("SH7058", "SH7055"):
        if profile.startswith(family):
            return family
    return ""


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


def _verified_rows(
    library_dir: Path,
    manifest: dict,
    *,
    manifest_group: str,
    folder: str,
    expected: dict[str, str],
) -> dict[str, list[dict[str, str]]]:
    rows_by_key: dict[str, list[dict[str, str]]] = {}
    for key, filename in expected.items():
        manifest_key = key if manifest_group == "inputs" else filename
        metadata = (manifest.get(manifest_group) or {}).get(manifest_key)
        if not isinstance(metadata, dict):
            raise ValueError(f"Template-library manifest is missing {manifest_group}.{manifest_key}")
        if metadata.get("path", filename) != filename:
            raise ValueError(f"Unexpected template-library path for {manifest_group}.{manifest_key}")
        path = library_dir / folder / filename
        if not path.is_file():
            raise FileNotFoundError(f"Missing template-library file: {path}")
        content = _canonical_bytes(path)
        if len(content) != metadata.get("bytes") or _sha256(content) != metadata.get("sha256"):
            raise ValueError(f"Template-library hash/size mismatch: {path}")
        rows = list(csv.DictReader(content.decode("utf-8").splitlines(), delimiter="\t"))
        expected_rows = metadata.get("rows")
        if expected_rows is not None and len(rows) != expected_rows:
            raise ValueError(f"Template-library row-count mismatch: {path}")
        rows_by_key[key] = rows
    return rows_by_key


def load_nissan_template_library(library_dir: Path | str) -> dict:
    """Load the pinned library, validating every manifest-pinned input and output."""
    root = Path(library_dir)
    manifest_path = root / "output" / MANIFEST_NAME
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Missing template-library manifest: {manifest_path}")
    manifest_bytes = _canonical_bytes(manifest_path)
    if _sha256(manifest_bytes) != MANIFEST_SHA256:
        raise ValueError(f"Template-library manifest pin mismatch: {manifest_path}")
    manifest = json.loads(manifest_bytes.decode("utf-8"))
    if manifest.get("schema") != LIBRARY_SCHEMA:
        raise ValueError("Unsupported Nissan template-library schema")

    inputs = _verified_rows(
        root, manifest, manifest_group="inputs", folder="inputs", expected=INPUT_FILES
    )
    outputs = _verified_rows(
        root, manifest, manifest_group="outputs", folder="output", expected=OUTPUT_FILES
    )

    labels_by_identity: dict[tuple[str, str, str], list[dict[str, str]]] = defaultdict(list)
    for row in inputs["verified_labels"]:
        labels_by_identity[(
            row.get("xml_doc_id", ""),
            row.get("table_index", ""),
            row.get("rom_sha256", "").lower(),
        )].append(row)
    definitions_by_decl: dict[tuple[str, str], list[dict[str, str]]] = defaultdict(list)
    for row in inputs["table_definitions"]:
        definitions_by_decl[(row.get("doc_id", ""), row.get("table_index", ""))].append(row)
    assignments_by_identity: dict[tuple[str, str, str], list[dict[str, str]]] = defaultdict(list)
    assignments_by_decl: dict[tuple[str, str], list[dict[str, str]]] = defaultdict(list)
    for row in inputs["table_rom_assignments"]:
        decl = (row.get("doc_id", ""), row.get("table_index", ""))
        assignments_by_identity[(*decl, row.get("rom_sha256", "").lower())].append(row)
        if row.get("assignment_tier") in _EXACT_ASSIGNMENT_TIERS:
            assignments_by_decl[decl].append(row)

    payload_exemplars = []
    for row in outputs["payload_exemplars"]:
        if row.get("is_target_proof", "").upper() != "FALSE":
            raise ValueError("Template library contains a target-proof payload row")
        decl = (row.get("xml_doc_id", ""), row.get("table_index", ""))
        identity = (*decl, row.get("rom_sha256", "").lower())
        payload_sha = row.get("payload_sha256", "").lower()
        address = _integer(row.get("address"))
        byte_length = _integer(row.get("byte_length"))
        strict_labels = [
            item for item in labels_by_identity.get(identity, [])
            if item.get("table_name") == row.get("table_name")
            and item.get("payload_sha256", "").lower() == payload_sha
            and _integer(item.get("address")) == address
            and _integer(item.get("byte_length")) == byte_length
            and item.get("evidence_tier") == row.get("evidence_tier")
            and item.get("identity_match_basis") == row.get("identity_match_basis")
        ]
        assignments = [
            item for item in assignments_by_identity.get(identity, [])
            if item.get("payload_sha256", "").lower() == payload_sha
            and _integer(item.get("byte_length")) == byte_length
            and (_integer(item.get("storageaddress_hex")) == address)
            and item.get("payload_geometry_verification") == "EXACT_SAME_ADDRESS_PAYLOAD_AND_GEOMETRY"
        ]
        definitions = [
            item for item in definitions_by_decl.get(decl, [])
            if item.get("table_name") == row.get("table_name")
            and item.get("xml_source_sha256", "").lower() == row.get("xml_source_sha256", "").lower()
        ]
        if len(strict_labels) != 1 or len(assignments) != 1 or len(definitions) != 1:
            raise ValueError(
                f"Strict payload exemplar lacks a unique exact geometry join: "
                f"{row.get('xml_doc_id')}:{row.get('table_index')}:{row.get('rom_sha256')}"
            )
        assignment, definition = assignments[0], definitions[0]
        element_type = (assignment.get("storagetype") or definition.get("storagetype") or "").strip().lower()
        dim1, dim2 = _integer(assignment.get("sizex")), _integer(assignment.get("sizey"))
        if dim1 is None or dim2 is None or dim1 <= 0 or dim2 <= 0:
            raise ValueError(f"Invalid strict exemplar dimensions at {row.get('address')}")
        format_code = _STORAGE_FORMATS.get(element_type)
        if format_code:
            width = struct.calcsize(format_code)
            if dim1 * dim2 * width != byte_length:
                raise ValueError(f"Strict exemplar byte-length/geometry mismatch at {row.get('address')}")
        cohort = row.get("cohort", "")
        payload_exemplars.append({
            "table_name": row.get("table_name", ""),
            "table_category": row.get("table_category", ""),
            "xml_doc_id": row.get("xml_doc_id", ""),
            "table_index": row.get("table_index", ""),
            "xml_source_sha256": row.get("xml_source_sha256", "").lower(),
            "source_rom_sha256": row.get("rom_sha256", "").lower(),
            "rom_fid": row.get("rom_fid", ""),
            "rom_source_path": row.get("rom_source_path", ""),
            "cohort": cohort,
            "processor_profile": _COHORT_PROCESSORS.get(cohort, ""),
            "address": address,
            "address_hex": row.get("address", "").upper(),
            "byte_length": byte_length,
            "payload_sha256": payload_sha,
            "element_type": element_type,
            "dim1": dim1,
            "dim2": dim2,
            "table_type": definition.get("table_type", ""),
            "scaling_units": definition.get("scaling_units", ""),
            "scaling_expression": definition.get("scaling_expression", ""),
            "evidence_tier": row.get("evidence_tier", ""),
            "identity_match_basis": row.get("identity_match_basis", ""),
            "is_target_proof": False,
        })

    axis_occurrences = []
    for row in outputs["axis_occurrences"]:
        if row.get("is_target_proof", "").upper() != "FALSE":
            raise ValueError("Template library contains a target-proof axis occurrence")
        decl = (row.get("xml_doc_id", ""), row.get("table_index", ""))
        linked_sources = []
        seen_sources = set()
        for assignment in assignments_by_decl.get(decl, []):
            rom_sha = assignment.get("rom_sha256", "").lower()
            source_key = (rom_sha, assignment.get("cohort", ""))
            if not rom_sha or source_key in seen_sources:
                continue
            seen_sources.add(source_key)
            linked_sources.append({
                "source_rom_sha256": rom_sha,
                "rom_fid": assignment.get("linked_fid", ""),
                "rom_source_path": assignment.get("rom_source_path", ""),
                "cohort": assignment.get("cohort", ""),
                "processor_profile": _COHORT_PROCESSORS.get(assignment.get("cohort", ""), ""),
            })
        axis_occurrences.append({
            **row,
            "source_roms": sorted(linked_sources, key=lambda source: (
                source["source_rom_sha256"], source["cohort"]
            )),
            "is_target_proof": False,
        })

    axis_templates = []
    for row in outputs["axis_templates"]:
        values = _json_value(row.get("values_normalized_json", ""), fallback=[])
        if not isinstance(values, list):
            raise ValueError(f"Invalid axis-vector JSON for {row.get('axis_template_id')}")
        axis_templates.append({
            **row,
            "values": values,
            "canonical_values": [_canonical_value(value) for value in values],
            "is_target_proof": False,
        })

    family_profiles = {
        row.get("table_name", ""): row
        for row in outputs["table_families"]
    }
    geometry_variants = outputs["geometry_variants"]
    cooccurrence_pairs = outputs["family_cooccurrence"]
    return {
        "schema": LIBRARY_SCHEMA,
        "manifest_sha256": MANIFEST_SHA256,
        "counts": dict(manifest.get("counts") or {}),
        "payload_exemplars": payload_exemplars,
        "axis_templates": axis_templates,
        "axis_occurrences": axis_occurrences,
        "family_profiles": family_profiles,
        "geometry_variants": geometry_variants,
        "cooccurrence_pairs": cooccurrence_pairs,
    }


def empty_match_report(*, reason: str = "provider_unavailable") -> dict:
    return {
        "schema": MATCH_SCHEMA,
        "status": reason,
        "target_processor_profile": None,
        "table_matches": [],
        "axis_matches": [],
        "summary": {
            "exact_payload_geometry_match_count": 0,
            "exact_axis_vector_match_count": 0,
            "name_conflict_count": 0,
        },
        "semantic_equivalence_asserted": False,
        "transfer_applied": False,
    }


def match_nissan_template_library(
    catalogue: dict,
    library: Optional[dict],
    *,
    rom_bytes: Optional[bytes],
    target_profile: Optional[dict],
) -> dict:
    """Return exact donor-side matches separately from all semantic resolution maps."""
    if not library:
        return empty_match_report()

    target_processor = _processor_family((target_profile or {}).get("processor_profile"))
    target_sha = str(
        ((catalogue.get("manifest") or {}).get("input") or {}).get("decoded_rom_sha256") or ""
    ).lower()
    report = {
        "schema": MATCH_SCHEMA,
        "status": "matched" if target_processor and rom_bytes is not None else "insufficient_target_identity",
        "target_rom_sha256": target_sha or None,
        "target_processor_profile": target_processor or None,
        "library": {
            "schema": library.get("schema"),
            "manifest_sha256": library.get("manifest_sha256"),
            "counts": dict(library.get("counts") or {}),
        },
        "table_matches": [],
        "axis_matches": [],
        "summary": {
            "exact_payload_geometry_match_count": 0,
            "exact_axis_vector_match_count": 0,
            "name_conflict_count": 0,
        },
        "semantic_equivalence_asserted": False,
        "transfer_applied": False,
    }
    if not target_processor or rom_bytes is None:
        return report

    by_payload_geometry: dict[tuple[str, int, int, str], list[dict]] = defaultdict(list)
    for source in library.get("payload_exemplars") or []:
        if source.get("processor_profile") != target_processor:
            continue
        if target_sha and source.get("source_rom_sha256") == target_sha:
            continue
        key = (
            str(source.get("payload_sha256") or "").lower(),
            int(source.get("dim1") or 0),
            int(source.get("dim2") or 0),
            str(source.get("element_type") or "").lower(),
        )
        if all(key):
            by_payload_geometry[key].append(source)

    for candidate in catalogue.get("candidates") or []:
        if candidate.get("geometry_conflict"):
            continue
        variants = candidate.get("geometry_variants") or []
        in_bounds = [variant for variant in variants if variant.get("in_bounds")]
        geometry = variants[0] if len(variants) == 1 else (in_bounds[0] if in_bounds else None)
        address = _integer(candidate.get("base"))
        if geometry is None or address is None:
            continue
        dim1, dim2 = _integer(geometry.get("dim1")), _integer(geometry.get("dim2"))
        element_type = str(geometry.get("element_type") or "").lower()
        format_code = _STORAGE_FORMATS.get(element_type)
        if not dim1 or not dim2 or not format_code:
            continue
        count = dim1 * dim2
        byte_length = count * struct.calcsize(format_code)
        end = address + byte_length
        if address < 0 or end > len(rom_bytes):
            continue
        payload_sha = _sha256(rom_bytes[address:end])
        hits = by_payload_geometry.get((payload_sha, dim1, dim2, element_type), [])
        if not hits:
            continue
        grouped_names: dict[str, list[dict]] = defaultdict(list)
        for hit in hits:
            grouped_names[str(hit.get("table_name") or "")].append(hit)
        name_variants = sorted(name for name in grouped_names if name)
        conflict = len(name_variants) > 1
        if conflict:
            report["summary"]["name_conflict_count"] += 1
        family_context = []
        cooccurrence_context = []
        for name in name_variants:
            profile = (library.get("family_profiles") or {}).get(name)
            if profile:
                family_context.append({
                    "table_name": name,
                    "strict_payload_geometry_verified_rom_count": _integer(
                        profile.get("strict_payload_geometry_verified_rom_count")
                    ),
                    "geometry_variant_count": _integer(profile.get("geometry_variant_count")),
                    "context_only": True,
                })
            for pair in library.get("cooccurrence_pairs") or []:
                if name not in (pair.get("table_name_a"), pair.get("table_name_b")):
                    continue
                cohort_count_key = (
                    "shared_sh7058_1mib_rom_count"
                    if target_processor == "SH7058"
                    else "shared_sh7055_512kib_rom_count"
                )
                support = _integer(pair.get(cohort_count_key)) or 0
                if support:
                    cooccurrence_context.append({
                        "table_name": (
                            pair.get("table_name_b")
                            if pair.get("table_name_a") == name
                            else pair.get("table_name_a")
                        ),
                        "shared_rom_count": support,
                        "source_xml_doc_count": _integer(pair.get("source_xml_doc_count")),
                        "context_only": True,
                    })
        cooccurrence_context.sort(key=lambda row: (-row["shared_rom_count"], row["table_name"]))
        source_occurrences = [{
            "table_name": hit.get("table_name"),
            "table_category": hit.get("table_category"),
            "scaling_units": hit.get("scaling_units", ""),
            "scaling_expression": hit.get("scaling_expression", ""),
            "source_rom_sha256": hit.get("source_rom_sha256"),
            "rom_fid": hit.get("rom_fid"),
            "cohort": hit.get("cohort"),
            "processor_profile": hit.get("processor_profile"),
            "source_address": hit.get("address_hex"),
            "xml_doc_id": hit.get("xml_doc_id"),
            "xml_source_sha256": hit.get("xml_source_sha256"),
            "table_index": hit.get("table_index"),
            "payload_sha256": hit.get("payload_sha256"),
            "evidence_tier": hit.get("evidence_tier"),
        } for hit in sorted(hits, key=lambda row: (
            row.get("source_rom_sha256") or "", row.get("xml_doc_id") or "",
            row.get("table_index") or "", row.get("address") or 0,
        ))]
        report["table_matches"].append({
            "target_address": address,
            "target_address_hex": str(candidate.get("base_hex") or f"0x{address:05X}").upper(),
            "target_geometry": {
                "dim1": dim1,
                "dim2": dim2,
                "element_type": element_type,
                "byte_length": byte_length,
            },
            "payload_sha256": payload_sha,
            "name_variants": name_variants,
            "name_conflict": conflict,
            "source_scaling_variants": [{
                "units": units,
                "expression": expression,
            } for units, expression in sorted({
                (
                    str(hit.get("scaling_units") or ""),
                    str(hit.get("scaling_expression") or ""),
                )
                for hit in hits
            })],
            "distinct_source_rom_count": len({hit.get("source_rom_sha256") for hit in hits}),
            "source_occurrence_count": len(hits),
            "source_occurrences": source_occurrences,
            "family_context": family_context,
            "cooccurrence_context": cooccurrence_context[:10],
            "basis": "exact_payload_and_geometry_donor_match",
            "is_target_proof": False,
            "semantic_equivalence_asserted": False,
            "transfer_applied": False,
        })

    target_names_by_table_address: dict[int, set[str]] = {}
    for table_match in report["table_matches"]:
        table_address = _integer(table_match.get("target_address"))
        if table_address is None:
            continue
        target_names_by_table_address[table_address] = (
            set(table_match.get("name_variants") or [])
            if not table_match.get("name_conflict")
            else set()
        )

    roles_by_axis_id: dict[str, set[str]] = defaultdict(set)
    table_names_by_axis_id: dict[str, set[str]] = defaultdict(set)
    for candidate in catalogue.get("candidates") or []:
        candidate_address = _integer(candidate.get("base"))
        matched_table_names = target_names_by_table_address.get(candidate_address, set())
        for link in candidate.get("axis_links") or []:
            axis_id = str(link.get("axis_id") or "")
            if axis_id and link.get("role"):
                roles_by_axis_id[axis_id].add(str(link["role"]).lower())
                table_names_by_axis_id[axis_id].update(matched_table_names)
    axis_occurrences_by_signature: dict[str, list[dict]] = defaultdict(list)
    for occurrence in library.get("axis_occurrences") or []:
        axis_occurrences_by_signature[str(occurrence.get("axis_signature_sha256") or "")].append(occurrence)
    templates_by_signature = {
        str(template.get("axis_signature_sha256") or ""): template
        for template in library.get("axis_templates") or []
    }
    axis_family_context_abstention_count = 0
    for axis in catalogue.get("axes") or []:
        address = _integer(axis.get("address"))
        count = _integer(axis.get("count"))
        storage = str(axis.get("axis_type") or axis.get("storagetype") or "").lower()
        format_code = _STORAGE_FORMATS.get(storage)
        if address is None or not count or not format_code:
            continue
        end = address + count * struct.calcsize(format_code)
        if address < 0 or end > len(rom_bytes):
            continue
        values = list(struct.unpack(f">{count}{format_code[1]}", rom_bytes[address:end]))
        target_values = [_canonical_value(value) for value in values]
        target_roles = roles_by_axis_id.get(str(axis.get("axis_id") or ""), set())
        for signature, occurrences in axis_occurrences_by_signature.items():
            template = templates_by_signature.get(signature)
            if not template or template.get("axis_value_kind") != "NUMERIC":
                continue
            source_role = str(template.get("axis_role") or "").upper().replace("STATIC ", "")
            role = "axis1" if source_role == "X AXIS" else ("axis2" if source_role == "Y AXIS" else "")
            if not role or role not in target_roles or template.get("canonical_values") != target_values:
                continue
            source_occurrences = []
            seen_source_occurrences = set()
            for occurrence in occurrences:
                if occurrence.get("is_target_proof") != False:
                    continue
                if occurrence.get("axis_role", "").upper().replace("STATIC ", "") != source_role:
                    continue
                source_roms = [
                    source for source in occurrence.get("source_roms") or []
                    if source.get("processor_profile") == target_processor
                    and source.get("source_rom_sha256") != target_sha
                ]
                if not source_roms:
                    continue
                source_key = (
                    occurrence.get("xml_doc_id"),
                    occurrence.get("table_index"),
                    occurrence.get("axis_storageaddress"),
                    occurrence.get("axis_name"),
                )
                if source_key in seen_source_occurrences:
                    continue
                seen_source_occurrences.add(source_key)
                source_occurrences.append({
                    "axis_role": occurrence.get("axis_role"),
                    "axis_name": occurrence.get("axis_name"),
                    "source_axis_address": occurrence.get("axis_storageaddress") or None,
                    "source_axis_storage": occurrence.get("axis_storagetype") or None,
                    "source_axis_scaling": occurrence.get("axis_scaling") or None,
                    "table_name": occurrence.get("table_name"),
                    "table_category": occurrence.get("table_category"),
                    "xml_doc_id": occurrence.get("xml_doc_id"),
                    "xml_source_sha256": occurrence.get("xml_source_sha256"),
                    "table_index": occurrence.get("table_index"),
                    "source_roms": source_roms,
                })
            if not source_occurrences:
                continue
            target_table_names = table_names_by_axis_id.get(
                str(axis.get("axis_id") or ""), set()
            )
            source_table_names = {
                str(source.get("table_name") or "")
                for source in source_occurrences
                if source.get("table_name")
            }
            matching_table_names = target_table_names & source_table_names
            if not matching_table_names:
                axis_family_context_abstention_count += 1
                continue
            source_occurrences = [
                source for source in source_occurrences
                if str(source.get("table_name") or "") in matching_table_names
            ]
            report["axis_matches"].append({
                "target_address": address,
                "target_address_hex": str(axis.get("address_hex") or f"0x{address:05X}").upper(),
                "target_count": count,
                "target_storage": storage,
                "target_roles": sorted(target_roles),
                "target_raw_values": values,
                "axis_template_id": template.get("axis_template_id"),
                "axis_signature_sha256": signature,
                "axis_role": template.get("axis_role"),
                "target_table_name_variants": sorted(target_table_names),
                "source_table_name_variants": sorted(source_table_names),
                "matching_table_name_variants": sorted(matching_table_names),
                "axis_name_variants": sorted({
                    str(source.get("axis_name") or "")
                    for source in source_occurrences
                    if source.get("axis_name")
                }),
                "name_conflict": len({
                    str(source.get("axis_name") or "")
                    for source in source_occurrences
                    if source.get("axis_name")
                }) > 1,
                "source_occurrences": source_occurrences,
                "basis": "exact_numeric_axis_vector_and_role_match",
                "is_target_proof": False,
                "semantic_equivalence_asserted": False,
                "transfer_applied": False,
            })

    report["table_matches"].sort(key=lambda row: row["target_address"])
    report["axis_matches"].sort(key=lambda row: row["target_address"])
    report["summary"].update({
        "exact_payload_geometry_match_count": len(report["table_matches"]),
        "exact_axis_vector_match_count": len(report["axis_matches"]),
        "axis_family_context_abstention_count": axis_family_context_abstention_count,
    })
    return report
