"""MasterROM-centred Nissan application context.

MasterROM_ID is an application-group key, not a ROM-image or firmware identity.
Decoded ROM SHA-256 remains the image key. This module adds a deterministic,
provenance-preserving application layer over the existing family index.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional, Sequence

from .evidence_graph import build_graph_snapshot, write_graph_snapshot
from .external_nissan_catalogue import build_external_catalogue_context

SCHEMA = "nissan-masterrom-application-context-v1"
PART_NUMBER_RE = re.compile(r"(?<![A-Z0-9])23710[-_ ]?([A-Z0-9]{5})(?![A-Z0-9])", re.I)
DEFAULT_CONTEXT_NAME = "nissan_masterrom_application_context.json.gz"
LEGACY_CONTEXT_NAME = "nissan_masterrom_application_context.json"
DEFAULT_CONTEXT_PATH = f"EVIDENCE/NISSAN_ROM_FAMILY_INDEX/{DEFAULT_CONTEXT_NAME}"


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_context(path: str | Path) -> dict[str, Any]:
    """Load the application context from plain JSON or deterministic gzip JSON.

    The published default is ``nissan_masterrom_application_context.json.gz``.
    If the requested path is missing, the sibling compressed/plain form is tried
    so existing checkouts and callers keep working during migration.
    """
    requested = Path(path)
    candidate = requested
    if not candidate.exists():
        if candidate.name.endswith(".json.gz"):
            sibling = candidate.with_name(candidate.name[:-3])
        else:
            sibling = candidate.with_name(candidate.name + ".gz")
        if sibling.exists():
            candidate = sibling
        else:
            raise FileNotFoundError(
                f"MasterROM application context not found: {requested} "
                f"(also checked {sibling})"
            )
    payload = candidate.read_bytes()
    if payload[:2] == b"\x1f\x8b":
        payload = gzip.decompress(payload)
    return json.loads(payload.decode("utf-8"))


def load_tsv(path: str | Path) -> list[dict[str, str]]:
    with open(path, "r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def _value(row: Mapping[str, Any], *names: str) -> str:
    for name in names:
        value = row.get(name)
        if value is not None and str(value).strip():
            return str(value).strip()
    return ""


def _norm(value: Any) -> str:
    return str(value or "").strip().upper()


def _yes(value: Any) -> bool:
    return _norm(value) in {"YES", "Y", "TRUE", "1"}


def _split(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, (list, tuple, set)):
        return [str(item).strip() for item in value if str(item).strip()]
    return [item.strip() for item in re.split(r"[;\r\n]", str(value)) if item.strip()]


def _paths(image: Mapping[str, Any]) -> list[str]:
    return sorted(set(_split(image.get("source_paths", image.get("source_path", [])))))


def _image_id(image: Mapping[str, Any]) -> str:
    return _value(image, "image_id", "imageId")


def _rom_code(row: Mapping[str, Any]) -> str:
    return _norm(_value(row, "ROM_ID_Normalized", "ROM_ID_AsListed", "rom_code"))


def _master_id(row: Mapping[str, Any]) -> str:
    value = _value(row, "MasterROM_ID", "master_rom_id")
    if not value and _yes(_value(row, "IsMasterROM", "is_master_rom")):
        value = _value(row, "ROM_ID_Normalized", "ROM_ID_AsListed", "rom_code")
    return _norm(value)


def extract_ecm_part_numbers(source_path: str) -> list[dict[str, str]]:
    """Extract complete 23710xxxxx tokens, preserving raw token and suffix."""
    rows = []
    for match in PART_NUMBER_RE.finditer(str(source_path)):
        suffix = match.group(1).upper()
        rows.append({
            "part_number": "23710" + suffix,
            "part_number_raw": match.group(0),
            "part_number_suffix": suffix,
            "namespace": "NISSAN_ECM_PART_NUMBER",
            "source_path": str(source_path),
            "match_start": str(match.start()),
            "match_end": str(match.end()),
        })
    return rows


def _claim(row: Mapping[str, Any], source_type: str) -> dict[str, Any]:
    return {
        "source_type": source_type,
        "source_line": _value(row, "SourceLine", "source_line", "source_row"),
        "source_path": _value(row, "SourcePath", "source_path"),
        "source_url": _value(row, "SourceURL", "source_url"),
        "model": _value(row, "Model", "model"),
        "make": _value(row, "Make", "make"),
        "vehicle_year_raw": _value(row, "VehicleYear", "vehicle_year", "YearText", "year_text"),
        "engine_code": _value(row, "EngineCode", "engine_code", "EngineText", "engine_text"),
        "transmission": _value(row, "Transmission", "transmission"),
        "raw_record": dict(row),
    }


def _conflicts(claims: Sequence[Mapping[str, Any]]) -> list[str]:
    fields = ("model", "make", "vehicle_year_raw", "engine_code", "transmission")
    return [
        field for field in fields
        if len({str(row.get(field, "")).strip() for row in claims if str(row.get(field, "")).strip()}) > 1
    ]


def build_masterrom_application_context(
    image_rows: Iterable[Mapping[str, Any]],
    rom_code_rows: Iterable[Mapping[str, Any]],
    master_group_rows: Iterable[Mapping[str, Any]],
    vehicle_rows: Iterable[Mapping[str, Any]] = (),
    ecu_fid_rows: Iterable[Mapping[str, Any]] = (),
    input_sources: Optional[Mapping[str, Mapping[str, str]]] = None,
    relationship_rows: Iterable[Mapping[str, Any]] = (),
    identifier_rows: Iterable[Mapping[str, Any]] = (),
    external_catalogue_rows: Iterable[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    """Build a lossless MasterROM context from canonical family/catalogue rows."""
    images = [dict(row) for row in image_rows]
    codes = [dict(row) for row in rom_code_rows]
    groups = [dict(row) for row in master_group_rows]
    vehicles = [dict(row) for row in vehicle_rows]
    ecu_rows = [dict(row) for row in ecu_fid_rows]
    family_relationships = [dict(row) for row in relationship_rows]
    identifiers = [dict(row) for row in identifier_rows]
    source_pins = {key: dict(value) for key, value in (input_sources or {}).items()}

    code_index: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in codes:
        if _rom_code(row):
            code_index[_rom_code(row)].append(row)

    app_claims: dict[str, list[dict[str, Any]]] = defaultdict(list)
    app_members: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in groups:
        master = _master_id(row)
        if master:
            app_claims[master].append(_claim(row, "UPREV_MASTER_GROUP"))
    for row in vehicles:
        master = _master_id(row)
        if master:
            app_claims[master].append(_claim(row, "NISSAN_ROM_VEHICLE_CATALOG"))
    for row in codes:
        code, master = _rom_code(row), _master_id(row)
        if code and master:
            app_members[master].append({
                "rom_code": code,
                "rom_code_raw": _value(row, "ROM_ID_AsListed", "ROM_ID_Normalized"),
                "is_master_rom": _yes(_value(row, "IsMasterROM", "is_master_rom")),
                "source_line": _value(row, "SourceLine", "source_line"),
                "source_path": _value(row, "SourcePath", "source_path"),
                "source_url": _value(row, "SourceURL", "source_url"),
            })

    applications = []
    for master in sorted(set(app_claims) | set(app_members)):
        claims = sorted(
            app_claims.get(master, []),
            key=lambda row: (row["source_type"], row["source_line"], row["source_path"], canonical_json(row["raw_record"])),
        )
        members = sorted(
            app_members.get(master, []),
            key=lambda row: (row["rom_code"], row["source_line"], row["source_path"]),
        )
        applications.append({
            "application_id": "masterrom:" + master,
            "master_rom_id": master,
            "claims": claims,
            "rom_code_memberships": members,
            "claim_count": len(claims),
            "rom_code_row_count": len(members),
            "distinct_rom_code_count": len({row["rom_code"] for row in members}),
            "metadata_conflict_fields": _conflicts(claims),
        })

    occurrences: list[dict[str, Any]] = []
    for image in images:
        for path in _paths(image):
            for found in extract_ecm_part_numbers(path):
                occurrences.append({
                    **found,
                    "image_id": _image_id(image),
                    "decoded_rom_sha256": _value(image, "decoded_rom_sha256"),
                })

    by_part: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in occurrences:
        by_part[row["part_number"]].append(row)

    part_numbers = []
    part_links = []
    master_match_parts, variant_match_parts = set(), set()
    ambiguous_parts, missing_master_parts = set(), set()
    for part in sorted(by_part):
        code_rows = list(code_index.get(part[5:], []))
        masters = sorted({_master_id(row) for row in code_rows if _master_id(row)})
        if not code_rows:
            disposition = "NO_EXACT_UPREV_ROM_CODE_MATCH"
        elif not masters:
            disposition = "EXACT_ROM_CODE_WITHOUT_MASTER_LINK"
            missing_master_parts.add(part)
        elif len(masters) > 1:
            disposition = "EXACT_ROM_CODE_AMBIGUOUS_APPLICATION"
            ambiguous_parts.add(part)
        elif len(code_rows) > 1:
            disposition = "EXACT_ROM_CODE_MULTIROW_SAME_APPLICATION"
        else:
            disposition = (
                "EXACT_MASTER_ROM_CODE_MATCH"
                if _yes(_value(code_rows[0], "IsMasterROM", "is_master_rom"))
                else "EXACT_VARIANT_ROM_CODE_MATCH"
            )
        if masters and len(masters) == 1:
            if any(_yes(_value(row, "IsMasterROM", "is_master_rom")) for row in code_rows):
                master_match_parts.add(part)
            else:
                variant_match_parts.add(part)

        match_records = [{
            "rom_code_id": "uprev-rom:" + _rom_code(row),
            "rom_code": _rom_code(row),
            "rom_code_raw": _value(row, "ROM_ID_AsListed", "ROM_ID_Normalized"),
            "master_rom_id": _master_id(row),
            "application_id": "masterrom:" + _master_id(row) if _master_id(row) else "",
            "is_master_rom": _yes(_value(row, "IsMasterROM", "is_master_rom")),
            "source_line": _value(row, "SourceLine", "source_line"),
            "source_path": _value(row, "SourcePath", "source_path"),
            "source_url": _value(row, "SourceURL", "source_url"),
            "raw_code_record": dict(row),
        } for row in code_rows]
        part_numbers.append({
            "part_number_id": "nissan-ecm-part:" + part,
            "part_number": part,
            "part_number_suffix": part[5:],
            "namespace": "NISSAN_ECM_PART_NUMBER",
            "match_disposition": disposition,
            "candidate_master_rom_ids": masters,
            "matching_rom_code_records": match_records,
            "occurrences": sorted(by_part[part], key=lambda row: (row["image_id"], row["source_path"])),
        })

        for occurrence in sorted(by_part[part], key=lambda row: (row["image_id"], row["source_path"])):
            rows_to_emit = code_rows or [None]
            for code_row in rows_to_emit:
                code = _rom_code(code_row) if code_row else ""
                master = _master_id(code_row) if code_row else ""
                is_master = _yes(_value(code_row, "IsMasterROM", "is_master_rom")) if code_row else None
                part_links.append({
                    "image_id": occurrence["image_id"],
                    "decoded_rom_sha256": occurrence["decoded_rom_sha256"],
                    "source_path": occurrence["source_path"],
                    "part_number": part,
                    "part_number_raw": occurrence["part_number_raw"],
                    "part_number_suffix": occurrence["part_number_suffix"],
                    "part_number_id": "nissan-ecm-part:" + part,
                    "rom_code": code,
                    "rom_code_id": "uprev-rom:" + code if code else "",
                    "master_rom_id": master,
                    "application_id": "masterrom:" + master if master else "",
                    "is_master_rom": is_master,
                    "link_status": (
                        "NO_EXACT_UPREV_ROM_CODE_MATCH" if not code_row
                        else "EXACT_MASTER_CODE_MATCH" if is_master
                        else "EXACT_VARIANT_CODE_MATCH" if master
                        else "EXACT_CODE_WITHOUT_MASTER_LINK"
                    ),
                    "match_basis": "EXACT_PART_NUMBER_SUFFIX_TO_UPREV_ROM_CODE",
                    "code_source_line": _value(code_row, "SourceLine", "source_line") if code_row else "",
                    "code_source_url": _value(code_row, "SourceURL", "source_url") if code_row else "",
                })

    # A separate, exact FID -> ECU/FID inventory -> ECUID -> ROM-code chain.
    ecu_by_fid: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in ecu_rows:
        fid = _norm(_value(row, "FID", "fid"))
        if fid:
            ecu_by_fid[fid].append(row)
    fid_links = []
    for image in images:
        image_id = _image_id(image)
        for fid in sorted({_norm(value) for value in _split(image.get("nissan_fid_values", image.get("fid_values", []))) if _norm(value)}):
            ecu_matches = ecu_by_fid.get(fid, [])
            if not ecu_matches:
                fid_links.append({
                    "image_id": image_id, "fid_id": "nissan-fid:" + fid, "fid": fid,
                    "ecuid_id": "", "ecuid": "", "rom_code_id": "", "application_id": "",
                    "master_rom_id": "", "link_status": "NO_EXACT_ECU_FID_INVENTORY_MATCH",
                    "match_basis": "EXACT_BINARY_FID_TO_ECU_FID_CATALOGUE",
                })
                continue
            for ecu in ecu_matches:
                ecuid = _norm(_value(ecu, "ECUID", "ecuid"))
                rom_matches = code_index.get(ecuid, []) if ecuid else []
                if not rom_matches:
                    fid_links.append({
                        "image_id": image_id, "fid_id": "nissan-fid:" + fid, "fid": fid,
                        "ecuid_id": "nissan-ecuid:" + ecuid if ecuid else "", "ecuid": ecuid,
                        "rom_code_id": "", "application_id": "", "master_rom_id": "",
                        "link_status": "FID_MATCH_ECUID_NOT_IN_ROM_CODE_CROSSWALK",
                        "match_basis": "EXACT_FID_TO_ECU_INVENTORY; ECUID_NO_EXACT_ROM_CODE_MATCH",
                        "ecu_source_line": _value(ecu, "SourceLine", "source_line"),
                        "ecu_source_url": _value(ecu, "SourceURL", "source_url"),
                    })
                else:
                    for code_row in rom_matches:
                        code, master = _rom_code(code_row), _master_id(code_row)
                        fid_links.append({
                            "image_id": image_id, "fid_id": "nissan-fid:" + fid, "fid": fid,
                            "ecuid_id": "nissan-ecuid:" + ecuid, "ecuid": ecuid,
                            "rom_code_id": "uprev-rom:" + code,
                            "application_id": "masterrom:" + master if master else "",
                            "master_rom_id": master,
                            "link_status": "EXACT_FID_ECUID_ROM_CODE_CHAIN" if master else "ECUID_CODE_WITHOUT_MASTER_LINK",
                            "match_basis": "EXACT_BINARY_FID_TO_ECU_INVENTORY_THEN_EXACT_ECUID_TO_ROM_CODE",
                            "ecu_source_line": _value(ecu, "SourceLine", "source_line"),
                            "ecu_source_url": _value(ecu, "SourceURL", "source_url"),
                            "code_source_line": _value(code_row, "SourceLine", "source_line"),
                            "code_source_url": _value(code_row, "SourceURL", "source_url"),
                        })

    # Reuse the family index's own exact UPREV_ROM_CODE identifier links as
    # an independent application-membership route. Prefix candidates and FID
    # rows are deliberately excluded here; FID/ECUID is handled above.
    identifier_application_links = []
    for identifier in identifiers:
        namespace = _norm(_value(identifier, "identifier_namespace"))
        status = _norm(_value(identifier, "link_status"))
        if namespace != "UPREV_ROM_CODE" or status not in {
            "EXACT_CATALOGUE_CODE_MATCH", "EXACT_CATALOGUE_CODE_VIA_ECUID"
        }:
            continue
        image_id = _image_id(identifier)
        code = _norm(_value(identifier, "normalized_identifier", "identifier"))
        code_matches = code_index.get(code, []) if code else []
        if not code_matches:
            identifier_application_links.append({
                "image_id": image_id,
                "rom_code_id": "uprev-rom:" + code if code else "",
                "rom_code": code,
                "application_id": "",
                "master_rom_id": "",
                "is_master_rom": None,
                "link_status": "EXACT_IMAGE_ROM_CODE_NOT_IN_CURRENT_CROSSWALK",
                "match_basis": "EXISTING_EXACT_UPREV_ROM_CODE_IDENTIFIER_LINK",
                "identifier_link_status": _value(identifier, "link_status"),
                "identifier_link_basis": _value(identifier, "link_basis"),
                "identifier_source_line": _value(identifier, "source_line"),
                "identifier_source_paths": _value(identifier, "source_paths"),
            })
            continue
        for code_row in code_matches:
            master = _master_id(code_row)
            is_master = _yes(_value(code_row, "IsMasterROM", "is_master_rom"))
            identifier_application_links.append({
                "image_id": image_id,
                "rom_code_id": "uprev-rom:" + code,
                "rom_code": code,
                "application_id": "masterrom:" + master if master else "",
                "master_rom_id": master,
                "is_master_rom": is_master,
                "link_status": (
                    "EXACT_UPREV_CODE_TO_MASTERROM_APPLICATION"
                    if master else "EXACT_UPREV_CODE_WITHOUT_MASTERROM_ID"
                ),
                "match_basis": "EXACT_IMAGE_UPREV_ROM_CODE_LINK_TO_MASTERROM",
                "identifier_link_status": _value(identifier, "link_status"),
                "identifier_link_basis": _value(identifier, "link_basis"),
                "identifier_source_line": _value(identifier, "source_line"),
                "identifier_source_paths": _value(identifier, "source_paths"),
                "code_source_line": _value(code_row, "SourceLine", "source_line"),
                "code_source_url": _value(code_row, "SourceURL", "source_url"),
            })

    links_by_image: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in part_links + fid_links + identifier_application_links:
        if row.get("application_id"):
            links_by_image[row["image_id"]].append(row)
    image_context = []
    image_context_by_id: dict[str, dict[str, Any]] = {}
    application_image_memberships: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for image in sorted(images, key=_image_id):
        image_id = _image_id(image)
        links = links_by_image.get(image_id, [])
        app_ids = sorted({row["application_id"] for row in links if row.get("application_id")})
        membership_records = []
        for link in sorted(links, key=lambda row: (
            row.get("application_id", ""), row.get("match_basis", ""),
            row.get("part_number", ""), row.get("rom_code", ""), row.get("fid", ""),
            row.get("ecuid", ""), row.get("source_path", ""),
        )):
            membership = {
                "image_id": image_id,
                "decoded_rom_sha256": _value(image, "decoded_rom_sha256"),
                "application_id": link.get("application_id", ""),
                "master_rom_id": link.get("master_rom_id", ""),
                "membership_basis": link.get("match_basis", ""),
                "link_status": link.get("link_status", ""),
                "source_path": link.get("source_path", ""),
                "part_number": link.get("part_number", ""),
                "rom_code": link.get("rom_code", ""),
                "fid": link.get("fid", ""),
                "ecuid": link.get("ecuid", ""),
                "identifier_namespace": link.get("identifier_namespace", "UPREV_ROM_CODE" if link.get("rom_code") and not link.get("part_number") else ""),
                "identifier": link.get("identifier", ""),
                "identifier_link_status": link.get("identifier_link_status", ""),
                "identifier_link_basis": link.get("identifier_link_basis", ""),
                "identifier_source_line": link.get("identifier_source_line", ""),
                "identifier_source_paths": link.get("identifier_source_paths", ""),
                "is_master_rom": link.get("is_master_rom"),
            }
            membership_records.append(membership)
            if membership["application_id"]:
                application_image_memberships[membership["application_id"]].append(membership)
        image_context_row = {
            "image_id": image_id,
            "decoded_rom_sha256": _value(image, "decoded_rom_sha256"),
            "source_paths": _paths(image),
            "candidate_application_ids": app_ids,
            "candidate_master_rom_ids": [value.split(":", 1)[1] for value in app_ids],
            "application_disposition": (
                "RESOLVED_UNIQUE_APPLICATION" if len(app_ids) == 1
                else "AMBIGUOUS_MULTIPLE_APPLICATIONS" if len(app_ids) > 1
                else "NO_EXACT_APPLICATION_LINK"
            ),
            "link_count": len(links),
            "link_bases": sorted({row["match_basis"] for row in links}),
            "application_memberships": membership_records,
        }
        image_context.append(image_context_row)
        image_context_by_id[image_id] = image_context_row

    for application in applications:
        memberships = sorted(
            application_image_memberships.get(application["application_id"], []),
            key=lambda row: (
                row["image_id"], row["membership_basis"], row["part_number"],
                row["rom_code"], row["fid"], row["ecuid"], row["source_path"],
            ),
        )
        application["image_memberships"] = memberships
        application["image_count"] = len({row["image_id"] for row in memberships})

    # Join the pre-existing technical ROM-family relationships to both
    # application endpoints. This produces an application-pair matrix without
    # modifying or collapsing the underlying image-pair evidence.
    application_pair_aggregates: dict[tuple[str, str], dict[str, Any]] = {}
    family_relationship_context = []
    unresolved_family_relationship_count = 0
    candidate_expansion_count = 0
    for relation in sorted(family_relationships, key=lambda row: (
        _value(row, "image_a"), _value(row, "image_b"), _value(row, "relationship_types", "relationship_type")
    )):
        image_a = _value(relation, "image_a")
        image_b = _value(relation, "image_b")
        endpoint_a = image_context_by_id.get(image_a, {})
        endpoint_b = image_context_by_id.get(image_b, {})
        apps_a = list(endpoint_a.get("candidate_application_ids", []))
        apps_b = list(endpoint_b.get("candidate_application_ids", []))
        types = sorted(set(_split(_value(relation, "relationship_types", "relationship_type"))))
        if not apps_a or not apps_b:
            disposition = "UNRESOLVED_APPLICATION_ENDPOINT"
            unresolved_family_relationship_count += 1
        elif len(apps_a) > 1 or len(apps_b) > 1:
            disposition = "AMBIGUOUS_APPLICATION_CANDIDATE_EXPANSION"
        else:
            disposition = "RESOLVED_UNIQUE_APPLICATION_PAIR"
        enriched_relation = {
            "image_a": image_a,
            "image_b": image_b,
            "application_ids_a": apps_a,
            "application_ids_b": apps_b,
            "master_rom_ids_a": [value.split(":", 1)[1] for value in apps_a],
            "master_rom_ids_b": [value.split(":", 1)[1] for value in apps_b],
            "application_relationship_disposition": disposition,
            "relationship_types": types,
            "source_relationship": relation,
        }
        family_relationship_context.append(enriched_relation)
        if apps_a and apps_b:
            pairs = {
                tuple(sorted((app_a, app_b)))
                for app_a in apps_a for app_b in apps_b
            }
            if len(pairs) > 1:
                candidate_expansion_count += 1
            for app_a, app_b in sorted(pairs):
                aggregate = application_pair_aggregates.setdefault((app_a, app_b), {
                    "application_id_a": app_a,
                    "application_id_b": app_b,
                    "master_rom_id_a": app_a.split(":", 1)[1],
                    "master_rom_id_b": app_b.split(":", 1)[1],
                    "source_relationship_row_count": 0,
                    "supporting_image_pairs": set(),
                    "relationship_type_counts": defaultdict(int),
                    "ambiguous_source_row_count": 0,
                })
                aggregate["source_relationship_row_count"] += 1
                aggregate["supporting_image_pairs"].add((image_a, image_b))
                if disposition == "AMBIGUOUS_APPLICATION_CANDIDATE_EXPANSION":
                    aggregate["ambiguous_source_row_count"] += 1
                for relationship_type in types:
                    aggregate["relationship_type_counts"][relationship_type] += 1

    application_relationship_matrix = []
    for key in sorted(application_pair_aggregates):
        aggregate = application_pair_aggregates[key]
        application_relationship_matrix.append({
            "application_id_a": aggregate["application_id_a"],
            "application_id_b": aggregate["application_id_b"],
            "master_rom_id_a": aggregate["master_rom_id_a"],
            "master_rom_id_b": aggregate["master_rom_id_b"],
            "source_relationship_row_count": aggregate["source_relationship_row_count"],
            "supporting_image_pair_count": len(aggregate["supporting_image_pairs"]),
            "relationship_type_counts": dict(sorted(aggregate["relationship_type_counts"].items())),
            "ambiguous_source_row_count": aggregate["ambiguous_source_row_count"],
            "evidence_boundary": "AGGREGATED_EXISTING_ROM_IMAGE_RELATIONSHIPS_NOT_FIRMWARE_OR_CALIBRATION_EQUIVALENCE",
        })

    graph_records = []
    for image in image_context:
        graph_records.append({
            "record_type": "rom_image",
            "image_id": image["image_id"],
            "decoded_rom_sha256": image["decoded_rom_sha256"],
        })
    for app in applications:
        graph_records.append({
            "record_type": "masterrom_application",
            "application_id": app["application_id"],
            "master_rom_id": app["master_rom_id"],
            "claims": app["claims"],
        })
    for membership in (
        row for image in image_context for row in image.get("application_memberships", [])
    ):
        graph_records.append({
            "record_type": "image_application_membership",
            "image_id": membership["image_id"],
            "application_id": membership["application_id"],
            "membership_basis": membership["membership_basis"],
            "link_status": membership["link_status"],
            "part_number": membership["part_number"],
            "rom_code": membership["rom_code"],
            "fid": membership["fid"],
            "ecuid": membership["ecuid"],
        })
    for relation in family_relationship_context:
        source_relation = relation["source_relationship"]
        graph_records.append({
            "record_type": "rom_family_relationship",
            "image_a": relation["image_a"],
            "image_b": relation["image_b"],
            "relationship_types": relation["relationship_types"],
            "application_ids_a": relation["application_ids_a"],
            "application_ids_b": relation["application_ids_b"],
            "application_relationship_disposition": relation["application_relationship_disposition"],
            "source_relationship": source_relation,
        })
    for matrix_row in application_relationship_matrix:
        graph_records.append({
            "record_type": "masterrom_application_relationship",
            "application_id_a": matrix_row["application_id_a"],
            "application_id_b": matrix_row["application_id_b"],
            "relationship_type_counts": matrix_row["relationship_type_counts"],
            "source_relationship_row_count": matrix_row["source_relationship_row_count"],
            "supporting_image_pair_count": matrix_row["supporting_image_pair_count"],
            "ambiguous_source_row_count": matrix_row["ambiguous_source_row_count"],
            "evidence_boundary": matrix_row["evidence_boundary"],
        })
    for part in part_numbers:
        graph_records.append({
            "record_type": "ecm_part_number",
            "part_number_id": part["part_number_id"],
            "part_number": part["part_number"],
            "namespace": part["namespace"],
            "match_disposition": part["match_disposition"],
        })
    for row in codes:
        code, master = _rom_code(row), _master_id(row)
        if code:
            graph_records.append({
                "record_type": "uprev_rom_code_membership",
                "rom_code_id": "uprev-rom:" + code,
                "application_id": "masterrom:" + master if master else "",
                "rom_code": code,
                "is_master_rom": _yes(_value(row, "IsMasterROM", "is_master_rom")),
                "source_line": _value(row, "SourceLine", "source_line"),
            })
    for row in part_links:
        graph_records.append({
            "record_type": "part_number_image_application_link",
            "image_id": row["image_id"], "part_number_id": row["part_number_id"],
            "rom_code_id": row["rom_code_id"], "application_id": row["application_id"],
            "link_status": row["link_status"], "source_path": row["source_path"],
        })
    for row in identifier_application_links:
        graph_records.append({
            "record_type": "exact_image_rom_code_application_link",
            "image_id": row["image_id"],
            "rom_code_id": row["rom_code_id"],
            "application_id": row["application_id"],
            "link_status": row["link_status"],
            "match_basis": row["match_basis"],
            "identifier_link_basis": row.get("identifier_link_basis", ""),
        })
    for row in fid_links:
        graph_records.append({
            "record_type": "fid_ecuid_application_link",
            "image_id": row["image_id"], "fid_id": row["fid_id"], "ecuid_id": row["ecuid_id"],
            "rom_code_id": row["rom_code_id"], "application_id": row["application_id"],
            "link_status": row["link_status"], "match_basis": row["match_basis"],
        })

    matched_parts = {row["part_number"] for row in part_numbers if row["match_disposition"] != "NO_EXACT_UPREV_ROM_CODE_MATCH"}
    external_catalogue = build_external_catalogue_context(external_catalogue_rows, images)
    graph_records.extend(external_catalogue["graph_records"])
    context = {
        "schema": SCHEMA,
        "identity_rules": {
            "rom_image_key": "decoded_rom_sha256",
            "application_key": "MasterROM_ID",
            "part_number_namespace": "NISSAN_ECM_PART_NUMBER",
            "rom_code_namespace": "UPREV_ROM_CODE",
            "fid_namespace": "NISSAN_FID",
            "ecuid_namespace": "NISSAN_ECUID",
            "part_number_join": "exact 23710 suffix -> ROM_ID_Normalized/ROM_ID_AsListed",
            "application_join": "matched ROM-code row -> explicit MasterROM_ID; master self-reference only when IsMasterROM is YES",
            "fid_join": "exact image FID -> ECU/FID inventory FID -> exact ECUID -> ROM code; no part-number fallback",
        },
        "input_sources": source_pins,
        "summary": {
            "image_count": len(images),
            "application_count": len(applications),
            "rom_code_row_count": len(codes),
            "master_group_row_count": len(groups),
            "vehicle_catalogue_row_count": len(vehicles),
            "ecu_fid_catalogue_row_count": len(ecu_rows),
            "part_number_occurrence_count": len(occurrences),
            "distinct_part_number_count": len(part_numbers),
            "part_numbers_with_exact_rom_code": len(matched_parts),
            "part_numbers_with_unique_application": sum(1 for row in part_numbers if len(row["candidate_master_rom_ids"]) == 1),
            "part_numbers_with_master_code_match": len(master_match_parts),
            "part_numbers_with_variant_code_match": len(variant_match_parts),
            "part_numbers_with_ambiguous_application": len(ambiguous_parts),
            "part_numbers_with_code_but_no_master_link": len(missing_master_parts),
            "part_numbers_without_exact_rom_code": len(part_numbers) - len(matched_parts),
            "part_number_link_row_count": len(part_links),
            "fid_ecuid_application_link_row_count": len(fid_links),
            "exact_image_rom_code_application_link_row_count": len(identifier_application_links),
            "family_relationship_row_count": len(family_relationships),
            "family_relationships_with_unresolved_application_endpoint": unresolved_family_relationship_count,
            "family_relationships_expanding_ambiguous_application_candidates": candidate_expansion_count,
            "masterrom_relationship_pair_count": len(application_relationship_matrix),
            "images_with_one_application": sum(1 for row in image_context if row["application_disposition"] == "RESOLVED_UNIQUE_APPLICATION"),
            "images_with_multiple_applications": sum(1 for row in image_context if row["application_disposition"] == "AMBIGUOUS_MULTIPLE_APPLICATIONS"),
            "images_without_exact_application": sum(1 for row in image_context if row["application_disposition"] == "NO_EXACT_APPLICATION_LINK"),
            "external_catalogue": external_catalogue["summary"],
        },
        "external_catalogue": external_catalogue,
        "applications": applications,
        "part_numbers": part_numbers,
        "part_number_links": sorted(part_links, key=lambda row: (row["image_id"], row["part_number"], row["source_path"], row["rom_code"], row["code_source_line"])),
        "fid_ecuid_application_links": sorted(fid_links, key=lambda row: (row["image_id"], row["fid"], row["ecuid"], row["rom_code_id"], row.get("ecu_source_line", ""))),
        "identifier_application_links": sorted(identifier_application_links, key=lambda row: (row["image_id"], row["rom_code"], row.get("identifier_source_line", ""), row["master_rom_id"])),
        "images": image_context,
        "family_relationship_context": family_relationship_context,
        "application_relationship_matrix": application_relationship_matrix,
        "graph_records": graph_records,
    }
    context["context_sha256"] = sha256_bytes(canonical_json(context).encode("utf-8"))
    return context


def resolve_image_application_context(
    context: Mapping[str, Any],
    image_id: str = "",
    decoded_rom_sha256: str = "",
) -> dict[str, Any]:
    """Resolve an observation to application context by exact image identity only.

    Neither filenames, part-number-looking strings, model names nor structural
    relationships are used as fallback image identity.
    """
    image_id = str(image_id or "").strip()
    decoded_rom_sha256 = str(decoded_rom_sha256 or "").strip().lower()
    if not image_id and not decoded_rom_sha256:
        return {
            "resolution_status": "IMAGE_IDENTITY_MISSING",
            "image_id": "",
            "decoded_rom_sha256": "",
            "candidate_application_ids": [],
            "candidate_master_rom_ids": [],
            "application_disposition": "NO_EXACT_APPLICATION_LINK",
            "application_memberships": [],
            "context_sha256": context.get("context_sha256", ""),
        }

    images = list(context.get("images") or [])
    by_id = [row for row in images if image_id and row.get("image_id") == image_id]
    by_sha = [
        row for row in images
        if decoded_rom_sha256
        and str(row.get("decoded_rom_sha256") or "").strip().lower() == decoded_rom_sha256
    ]
    if image_id and not by_id:
        status = "IMAGE_ID_NOT_FOUND"
        candidates = []
    elif decoded_rom_sha256 and not by_sha:
        status = "DECODED_SHA256_NOT_FOUND"
        candidates = []
    elif image_id and decoded_rom_sha256:
        by_id_keys = {(row.get("image_id"), str(row.get("decoded_rom_sha256") or "").lower()) for row in by_id}
        by_sha_keys = {(row.get("image_id"), str(row.get("decoded_rom_sha256") or "").lower()) for row in by_sha}
        if not (by_id_keys & by_sha_keys):
            status = "IMAGE_IDENTITY_CONFLICT"
            candidates = []
        else:
            keys = by_id_keys & by_sha_keys
            candidates = [
                row for row in images
                if (row.get("image_id"), str(row.get("decoded_rom_sha256") or "").lower()) in keys
            ]
            status = "EXACT_IMAGE_ID_AND_SHA256_MATCH"
    elif image_id:
        candidates = by_id
        status = "EXACT_IMAGE_ID_MATCH"
    else:
        candidates = by_sha
        status = "EXACT_DECODED_SHA256_MATCH"

    if len(candidates) != 1:
        if candidates:
            status = "AMBIGUOUS_IMAGE_IDENTITY"
        return {
            "resolution_status": status,
            "image_id": image_id,
            "decoded_rom_sha256": decoded_rom_sha256,
            "candidate_image_ids": sorted({str(row.get("image_id", "")) for row in candidates}),
            "candidate_application_ids": [],
            "candidate_master_rom_ids": [],
            "application_disposition": "NO_EXACT_APPLICATION_LINK",
            "application_memberships": [],
            "context_sha256": context.get("context_sha256", ""),
        }

    image = candidates[0]
    app_ids = sorted(set(image.get("candidate_application_ids") or []))
    return {
        "resolution_status": status,
        "image_id": image.get("image_id", ""),
        "decoded_rom_sha256": image.get("decoded_rom_sha256", ""),
        "candidate_application_ids": app_ids,
        "candidate_master_rom_ids": list(image.get("candidate_master_rom_ids") or []),
        "application_disposition": image.get("application_disposition", "NO_EXACT_APPLICATION_LINK"),
        "application_memberships": list(image.get("application_memberships") or []),
        "context_sha256": context.get("context_sha256", ""),
    }


def attach_application_context(
    context: Mapping[str, Any],
    observation: Mapping[str, Any],
    image_id_field: str = "image_id",
    sha256_field: str = "decoded_rom_sha256",
    output_field: str = "masterrom_context",
) -> dict[str, Any]:
    """Copy and annotate an arbitrary tool observation using exact ROM identity."""
    output = dict(observation)
    output[output_field] = resolve_image_application_context(
        context,
        image_id=str(observation.get(image_id_field) or ""),
        decoded_rom_sha256=str(observation.get(sha256_field) or ""),
    )
    return output


def attach_observations_to_masterrom(
    context: Mapping[str, Any],
    observations: Iterable[Mapping[str, Any]],
    master_rom_id: str,
    image_id_field: str = "image_id",
    sha256_field: str = "decoded_rom_sha256",
    include_ambiguous: bool = False,
) -> list[dict[str, Any]]:
    """Attach observations and select a MasterROM application without guessing.

    By default only uniquely assigned images are selected. Set
    include_ambiguous=True to retain candidate rows where the requested
    MasterROM_ID is one of several explicit candidates.
    """
    target_id = _norm(master_rom_id)
    if not target_id:
        raise ValueError("master_rom_id must be non-empty")
    target = "masterrom:" + target_id
    output = []
    for observation in observations:
        annotated = attach_application_context(
            context, observation, image_id_field=image_id_field, sha256_field=sha256_field
        )
        resolved = annotated["masterrom_context"]
        candidates = resolved.get("candidate_application_ids", [])
        if target not in candidates:
            continue
        if not include_ambiguous and resolved.get("application_disposition") != "RESOLVED_UNIQUE_APPLICATION":
            continue
        output.append(annotated)
    return output


def attach_jsonl_file(
    context: Mapping[str, Any],
    input_path: str | Path,
    output_path: str | Path,
    image_id_field: str = "image_id",
    sha256_field: str = "decoded_rom_sha256",
    master_rom_id: str = "",
    include_ambiguous: bool = False,
) -> dict[str, int]:
    """Annotate JSONL tool output and atomically replace the destination."""
    source = Path(input_path)
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    total = 0
    emitted = 0
    matched = 0
    tmp = target.with_name(target.name + ".tmp")
    try:
        with source.open("r", encoding="utf-8") as stream, tmp.open("w", encoding="utf-8", newline="\n") as dest:
            for line_number, line in enumerate(stream, start=1):
                if not line.strip():
                    continue
                try:
                    observation = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ValueError("{} line {} is invalid JSON: {}".format(source, line_number, exc)) from exc
                if not isinstance(observation, Mapping):
                    raise ValueError("{} line {} is not a JSON object".format(source, line_number))
                total += 1
                if master_rom_id:
                    rows = attach_observations_to_masterrom(
                        context, [observation], master_rom_id,
                        image_id_field=image_id_field,
                        sha256_field=sha256_field,
                        include_ambiguous=include_ambiguous,
                    )
                    if rows:
                        annotated = rows[0]
                    else:
                        annotated = None
                else:
                    annotated = attach_application_context(
                        context, observation,
                        image_id_field=image_id_field,
                        sha256_field=sha256_field,
                    )
                    if annotated["masterrom_context"].get("candidate_application_ids"):
                        matched += 1
                if annotated is not None:
                    dest.write(json.dumps(annotated, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")
                    emitted += 1
                    if master_rom_id:
                        matched += 1
        tmp.replace(target)
    finally:
        if tmp.exists():
            tmp.unlink()
    return {"input_observation_count": total, "output_observation_count": emitted, "matched_application_observation_count": matched}


def context_graph_source(context: Mapping[str, Any]) -> dict[str, Any]:
    digest = str(context.get("context_sha256") or "")
    if not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("context must contain a lowercase SHA-256 context_sha256")
    return {
        "source_id": "nissan-masterrom-application-context",
        "source_path": "nissan_masterrom_application_context.json",
        "source_hash": digest,
        "evidence_class": "catalogue",
        "records": list(context.get("graph_records") or []),
    }


def write_context(
    context: Mapping[str, Any],
    out_dir: str | Path,
    *,
    include_graph: bool = True,
) -> dict[str, Any]:
    output = Path(out_dir)
    output.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(context, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
    compressed = gzip.compress(payload, compresslevel=9, mtime=0)
    target = output / DEFAULT_CONTEXT_NAME
    target.write_bytes(compressed)
    manifest: dict[str, Any] = {
        "schema": SCHEMA + "-manifest",
        "context_sha256": context.get("context_sha256"),
        "summary": context.get("summary", {}),
        "storage": {
            "format": "gzip",
            "compression_level": 9,
            "gzip_mtime": 0,
            "uncompressed_name": LEGACY_CONTEXT_NAME,
        },
        "outputs": {
            target.name: {
                "bytes": len(compressed),
                "sha256": sha256_bytes(compressed),
                "uncompressed_bytes": len(payload),
                "uncompressed_sha256": sha256_bytes(payload),
            }
        },
        "input_sources": context.get("input_sources", {}),
    }
    if include_graph:
        graph_dir = output / "nissan_masterrom_application_graph"
        graph_snapshot = build_graph_snapshot([context_graph_source(context)])
        graph_manifest = write_graph_snapshot(graph_snapshot, graph_dir)
        manifest["application_graph"] = {
            "directory": graph_dir.name,
            "manifest": graph_manifest,
        }
    else:
        manifest["application_graph"] = {
            "status": "not_published",
            "reason": (
                "Graph JSONL exceeds ordinary repository blob limits; it is "
                "regenerated deterministically from the published context."
            ),
        }
    manifest_bytes = (json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
    (output / "nissan_masterrom_application_context_manifest.json").write_bytes(manifest_bytes)
    return manifest


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Build/query MasterROM-centred Nissan application context")
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build")
    build.add_argument("--family-index-json", default="EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_family_index.json")
    build.add_argument("--vehicle-catalog", default="EVIDENCE/NISSAN_ROM_VEHICLE_CATALOG_2026-11-27.tsv")
    build.add_argument("--ecu-fid-catalog", default="EVIDENCE/NISSAN_ECU_FID_CATALOG_2026-11-27.tsv")
    build.add_argument("--external-catalogue-tsv", default="EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_external_catalogue_claims.tsv")
    build.add_argument("--out-dir", default="EVIDENCE/NISSAN_ROM_FAMILY_INDEX")
    build.add_argument(
        "--skip-graph",
        action="store_true",
        help="Do not build the large graph JSONL; publish the gzip context and manifest only.",
    )
    query = commands.add_parser("query")
    query.add_argument("--context-json", default=DEFAULT_CONTEXT_PATH)
    query.add_argument("--master-rom-id")
    query.add_argument("--part-number")
    query.add_argument("--image-id")
    query.add_argument("--rom-code")
    attach = commands.add_parser("attach", help="attach exact MasterROM context to arbitrary tool JSONL observations")
    attach.add_argument("--context-json", default=DEFAULT_CONTEXT_PATH)
    attach.add_argument("--input-jsonl", required=True)
    attach.add_argument("--output-jsonl", required=True)
    attach.add_argument("--image-id-field", default="image_id")
    attach.add_argument("--sha256-field", default="decoded_rom_sha256")
    attach.add_argument("--master-rom-id")
    attach.add_argument("--include-ambiguous", action="store_true")
    args = parser.parse_args(argv)
    if args.command == "build":
        family_path, vehicle_path, ecu_path = map(Path, (args.family_index_json, args.vehicle_catalog, args.ecu_fid_catalog))
        family = json.loads(family_path.read_text(encoding="utf-8"))
        sources = {
            key: {"path": path.as_posix(), "sha256": sha256_file(path), "bytes": str(path.stat().st_size)}
            for key, path in (("family_index", family_path), ("vehicle_catalog", vehicle_path), ("ecu_fid_catalog", ecu_path))
        }
        context = build_masterrom_application_context(
            family.get("images", []), family.get("master_rom_codes", []), family.get("master_rom_groups", []),
            load_tsv(vehicle_path), load_tsv(ecu_path), sources,
            relationship_rows=family.get("relationships", []),
            identifier_rows=family.get("identifiers", []),
            external_catalogue_rows=load_tsv(args.external_catalogue_tsv) if Path(args.external_catalogue_tsv).is_file() else [],
        )
        if Path(args.external_catalogue_tsv).is_file():
            sources["external_catalogue"] = {
                "path": Path(args.external_catalogue_tsv).as_posix(),
                "sha256": sha256_file(args.external_catalogue_tsv),
                "bytes": str(Path(args.external_catalogue_tsv).stat().st_size),
            }
            context["input_sources"] = sources
            context["context_sha256"] = sha256_bytes(
                canonical_json({key: value for key, value in context.items() if key != "context_sha256"}).encode("utf-8")
            )
        manifest = write_context(context, args.out_dir, include_graph=not args.skip_graph)
        print(json.dumps({"summary": context["summary"], "context_sha256": context["context_sha256"], "manifest": manifest}, indent=2, sort_keys=True))
        return 0

    context = load_context(args.context_json)
    if args.command == "attach":
        summary = attach_jsonl_file(
            context,
            args.input_jsonl,
            args.output_jsonl,
            image_id_field=args.image_id_field,
            sha256_field=args.sha256_field,
            master_rom_id=args.master_rom_id or "",
            include_ambiguous=args.include_ambiguous,
        )
        print(json.dumps({"summary": summary, "output": str(args.output_jsonl)}, indent=2, sort_keys=True))
        return 0

    result: dict[str, Any] = {}
    if args.master_rom_id:
        key = _norm(args.master_rom_id)
        result["applications"] = [row for row in context["applications"] if row["master_rom_id"] == key]
    if args.part_number:
        key = re.sub(r"[^A-Z0-9]", "", _norm(args.part_number))
        result["part_numbers"] = [row for row in context["part_numbers"] if re.sub(r"[^A-Z0-9]", "", row["part_number"]) == key]
    if args.image_id:
        result["images"] = [row for row in context["images"] if row["image_id"] == args.image_id]
    if args.rom_code:
        key = _norm(args.rom_code)
        links = [row for row in context.get("identifier_application_links", []) if row.get("rom_code") == key]
        result["identifier_application_links"] = links
        app_ids = sorted({row["application_id"] for row in links if row.get("application_id")})
        result["applications"] = [
            row for row in context["applications"] if row["application_id"] in app_ids
        ]
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
