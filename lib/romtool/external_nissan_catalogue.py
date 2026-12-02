"""Post-2000 external Nissan EPC and replacement-part evidence."""
from __future__ import annotations

import hashlib
import json
import re
from collections import defaultdict
from typing import Any, Iterable, Mapping

SCHEMA = "nissan-external-ecm-catalogue-v1"
PART_TOKEN_RE = re.compile(r"(?<![A-Z0-9])(23710|23701|23703)[-_ ]?([A-Z0-9]{5})(?![A-Z0-9])", re.I)
YEAR_RE = re.compile(r"(?<!\d)(?:19|20)\d{2}(?!\d)")


def _norm(value: Any) -> str:
    return str(value or "").strip().upper()


def _value(row: Mapping[str, Any], *names: str) -> str:
    for name in names:
        value = row.get(name)
        if value is not None and str(value).strip():
            return str(value).strip()
    return ""


def _split(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, (list, tuple, set)):
        return [str(item).strip() for item in value if str(item).strip()]
    return [item.strip() for item in re.split(r"[;\r\n]", str(value)) if item.strip()]


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _sha(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def normalize_part_number(value: Any) -> str:
    """Remove punctuation only; never fuzzy-match or infer an identifier."""
    return re.sub(r"[^A-Z0-9]", "", _norm(value))


def _years(row: Mapping[str, Any]) -> list[int]:
    years: list[int] = []
    for field in ("model_year_from", "model_year_to", "catalogue_period_from", "catalogue_period_to"):
        years.extend(int(match.group(0)) for match in YEAR_RE.finditer(str(row.get(field) or "")))
    return years


def post_2000_disposition(row: Mapping[str, Any]) -> str:
    """Require an explicit date range wholly on/after 2000."""
    years = _years(row)
    if not years:
        return "EXCLUDED_NO_EXPLICIT_YEAR_OR_PERIOD"
    if min(years) >= 2000:
        return "INCLUDED_POST_2000"
    if max(years) < 2000:
        return "EXCLUDED_PRE_2000"
    return "EXCLUDED_PERIOD_CROSSES_2000_BOUNDARY"


def _namespace_id(namespace: str, part_number: str) -> str:
    prefix = {
        "NISSAN_ECM_PART_NUMBER": "nissan-ecm-part:",
        "NISSAN_ROM_DATA_ID": "nissan-rom-data:",
        "NISSAN_BLANK_ECM_PART_NUMBER": "nissan-blank-ecm:",
    }.get(namespace, "nissan-catalogue-part:")
    return prefix + part_number


def _application_identity(row: Mapping[str, Any]) -> tuple[str, dict[str, str]]:
    fields = (
        "model", "model_code", "engine_code", "market", "body", "grade",
        "transmission", "drive_type", "emission_standard", "model_year_from", "model_year_to",
        "catalogue_period_from", "catalogue_period_to", "year_basis",
    )
    identity = {field: _value(row, field) for field in fields}
    if not any(identity.values()):
        return "", identity
    return "nissan-vehicle-app:" + _sha(identity)[:24], identity


def build_external_catalogue_context(
    source_rows: Iterable[Mapping[str, Any]],
    image_rows: Iterable[Mapping[str, Any]],
) -> dict[str, Any]:
    """Retain post-2000 source claims and attach only exact part-number tokens.

    External catalogue claims never create MasterROM membership, FID/ECUID
    joins or firmware/calibration equivalence. Duplicate source rows survive.
    """
    raw_rows = [dict(row) for row in source_rows]
    included: list[dict[str, Any]] = []
    dispositions: dict[str, int] = defaultdict(int)

    for ordinal, row in enumerate(raw_rows, start=1):
        disposition = post_2000_disposition(row)
        dispositions[disposition] += 1
        if disposition != "INCLUDED_POST_2000":
            continue
        namespace = _value(row, "part_namespace")
        part_raw = _value(row, "part_number")
        normalized = normalize_part_number(part_raw)
        expected_prefix = {
            "NISSAN_ECM_PART_NUMBER": "23710",
            "NISSAN_ROM_DATA_ID": "23701",
            "NISSAN_BLANK_ECM_PART_NUMBER": "23703",
        }.get(namespace)
        if not expected_prefix or not normalized.startswith(expected_prefix) or len(normalized) != 10:
            dispositions["EXCLUDED_INVALID_PART_NAMESPACE_OR_NUMBER"] += 1
            continue

        application_id, identity = _application_identity(row)
        claim_id = _value(row, "source_record_id") or ("external-catalogue-row:" + _sha([ordinal, row])[:24])
        included.append({
            "claim_id": claim_id,
            "source_record_id": claim_id,
            "source_ordinal": ordinal,
            "source_type": _value(row, "source_type"),
            "relation_type": _value(row, "relation_type"),
            "part_namespace": namespace,
            "part_number_raw": part_raw,
            "part_number_normalized": normalized,
            "part_number_id": _namespace_id(namespace, normalized),
            "related_part_numbers_raw": _split(row.get("replaces_part_numbers")),
            "model": _value(row, "model"),
            "model_code": _value(row, "model_code"),
            "engine_code": _value(row, "engine_code"),
            "market": _value(row, "market"),
            "body": _value(row, "body"),
            "grade": _value(row, "grade"),
            "transmission": _value(row, "transmission"),
            "drive_type": _value(row, "drive_type"),
            "emission_standard": _value(row, "emission_standard"),
            "catalogue_period_from": _value(row, "catalogue_period_from"),
            "catalogue_period_to": _value(row, "catalogue_period_to"),
            "model_year_from": _value(row, "model_year_from"),
            "model_year_to": _value(row, "model_year_to"),
            "year_basis": _value(row, "year_basis"),
            "section": _value(row, "section"),
            "campaign_id": _value(row, "campaign_id"),
            "source_url": _value(row, "source_url"),
            "source_title": _value(row, "source_title"),
            "source_locator": _value(row, "source_locator"),
            "source_detail": _value(row, "source_detail"),
            "retrieved_on": _value(row, "retrieved_on"),
            "notes": _value(row, "notes"),
            "vehicle_application_id": application_id,
            "vehicle_application_identity": identity,
            "raw_record": row,
            "evidence_boundary": "CATALOGUE_PART_APPLICATION_CLAIM_NOT_FIRMWARE_EQUIVALENCE",
        })

    applications: dict[str, dict[str, Any]] = {}
    for claim in included:
        app_id = claim["vehicle_application_id"]
        if not app_id:
            continue
        group = applications.setdefault(app_id, {
            "vehicle_application_id": app_id,
            "identity": claim["vehicle_application_identity"],
            "claim_ids": [],
            "claim_count": 0,
        })
        group["claim_ids"].append(claim["claim_id"])
        group["claim_count"] += 1

    part_lookup: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for claim in included:
        part_lookup[(claim["part_namespace"], claim["part_number_normalized"])].append(claim)

    image_links: list[dict[str, Any]] = []
    for image in image_rows:
        image_id = _value(image, "image_id", "imageId")
        decoded_sha = _value(image, "decoded_rom_sha256")
        paths = _split(image.get("source_paths", image.get("source_path", [])))
        for path in paths:
            for match in PART_TOKEN_RE.finditer(path):
                prefix, suffix = match.group(1).upper(), match.group(2).upper()
                namespace = {
                    "23710": "NISSAN_ECM_PART_NUMBER",
                    "23701": "NISSAN_ROM_DATA_ID",
                    "23703": "NISSAN_BLANK_ECM_PART_NUMBER",
                }[prefix]
                normalized = prefix + suffix
                for claim in part_lookup.get((namespace, normalized), []):
                    image_links.append({
                        "image_id": image_id,
                        "decoded_rom_sha256": decoded_sha,
                        "source_path": path,
                        "part_namespace": namespace,
                        "catalogue_part_number_id": claim["part_number_id"],
                        "part_number_normalized": normalized,
                        "claim_id": claim["claim_id"],
                        "vehicle_application_id": claim["vehicle_application_id"],
                        "relation_type": claim["relation_type"],
                        "source_url": claim["source_url"],
                        "source_locator": claim["source_locator"],
                        "link_basis": "EXACT_FULL_PART_NUMBER_TOKEN_IN_IMAGE_SOURCE_PATH",
                        "evidence_boundary": "APPLICATION_METADATA_CANDIDATE_ONLY_NO_MASTERROM_OR_BINARY_EQUIVALENCE",
                    })

    supersession_links: list[dict[str, Any]] = []
    for claim in included:
        for related_raw in claim["related_part_numbers_raw"]:
            related_norm = normalize_part_number(related_raw)
            if len(related_norm) != 10:
                continue
            supersession_links.append({
                "catalogue_part_number_id": claim["part_number_id"],
                "part_namespace": claim["part_namespace"],
                "new_part_number": claim["part_number_normalized"],
                "superseded_part_number_raw": related_raw,
                "superseded_part_number_normalized": related_norm,
                "superseded_part_number_id": _namespace_id(claim["part_namespace"], related_norm),
                "relation_type": "SUPERSEDES",
                "claim_id": claim["claim_id"],
                "vehicle_application_id": claim["vehicle_application_id"],
                "source_url": claim["source_url"],
                "source_detail": claim["source_detail"],
                "evidence_boundary": "PART_CATALOGUE_SUPERSESSION_NOT_BINARY_OR_CALIBRATION_EQUIVALENCE",
            })

    graph_records: list[dict[str, Any]] = []
    for application in sorted(applications.values(), key=lambda row: row["vehicle_application_id"]):
        graph_records.append({
            "record_type": "nissan_vehicle_application",
            "vehicle_application_id": application["vehicle_application_id"],
            "identity": application["identity"],
            "claim_count": application["claim_count"],
        })
    for claim in included:
        graph_records.append({
            "record_type": "external_nissan_catalogue_claim",
            "claim_id": claim["claim_id"],
            "catalogue_part_number_id": claim["part_number_id"],
            "vehicle_application_id": claim["vehicle_application_id"],
            "relation_type": claim["relation_type"],
            "part_namespace": claim["part_namespace"],
            "source_type": claim["source_type"],
            "source_url": claim["source_url"],
            "source_locator": claim["source_locator"],
            "raw_record": claim["raw_record"],
        })
    for link in image_links:
        graph_records.append({
            "record_type": "image_external_catalogue_link",
            "image_id": link["image_id"],
            "catalogue_part_number_id": link["catalogue_part_number_id"],
            "vehicle_application_id": link["vehicle_application_id"],
            "claim_id": link["claim_id"],
            "link_basis": link["link_basis"],
        })
    for link in supersession_links:
        graph_records.append({
            "record_type": "nissan_part_supersession",
            "catalogue_part_number_id": link["catalogue_part_number_id"],
            "superseded_part_number_id": link["superseded_part_number_id"],
            "vehicle_application_id": link["vehicle_application_id"],
            "relation_type": link["relation_type"],
            "claim_id": link["claim_id"],
            "source_url": link["source_url"],
        })

    return {
        "schema": SCHEMA,
        "scope": "POST_2000_ONLY",
        "applications": sorted(applications.values(), key=lambda row: row["vehicle_application_id"]),
        "claims": included,
        "image_part_number_catalogue_links": sorted(
            image_links,
            key=lambda row: (row["image_id"], row["part_namespace"], row["part_number_normalized"], row["claim_id"], row["source_path"]),
        ),
        "supersession_links": sorted(
            supersession_links,
            key=lambda row: (row["catalogue_part_number_id"], row["superseded_part_number_normalized"], row["claim_id"]),
        ),
        "graph_records": graph_records,
        "summary": {
            "raw_source_record_count": len(raw_rows),
            "included_post_2000_claim_count": len(included),
            "excluded_pre_2000_record_count": dispositions["EXCLUDED_PRE_2000"],
            "excluded_cross_2000_period_record_count": dispositions["EXCLUDED_PERIOD_CROSSES_2000_BOUNDARY"],
            "excluded_unknown_period_record_count": dispositions["EXCLUDED_NO_EXPLICIT_YEAR_OR_PERIOD"],
            "excluded_invalid_part_record_count": dispositions["EXCLUDED_INVALID_PART_NAMESPACE_OR_NUMBER"],
            "vehicle_application_count": len(applications),
            "distinct_catalogue_part_count": len({(row["part_namespace"], row["part_number_normalized"]) for row in included}),
            "image_part_number_link_count": len(image_links),
            "distinct_images_with_catalogue_links": len({row["image_id"] for row in image_links}),
            "distinct_exact_matched_part_numbers": len({row["part_number_normalized"] for row in image_links}),
            "supersession_link_count": len(supersession_links),
            "evidence_sources": sorted({row["source_type"] for row in included}),
            "scope": "POST_2000_ONLY",
            "masterrom_membership_changed": False,
        },
    }


__all__ = ["SCHEMA", "build_external_catalogue_context", "normalize_part_number", "post_2000_disposition"]
