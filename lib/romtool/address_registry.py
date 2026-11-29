"""Read-only, processor-neutral address-registry loading and validation.

The module deliberately treats address domains, duplicate placements, evidence
classes and unresolved metadata as first-class data. It never rewrites source
records or assigns calibration semantics.
"""
from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple


_SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")
_GIT_BLOB_RE = re.compile(r"^[0-9a-fA-F]{40}$")
_TARGET_CLASSES = {"TARGET_CANDIDATE", "TARGET_SUPPLEMENTAL_OBJECT"}
_DEFINITION_CLASSES = {"DEFINITION_ONLY_REFERENCE"}
_DONOR_CLASSES = {"CROSS_ARCH_DONOR", "cross_arch_donor", "DONOR_REFERENCE"}
_STORAGE_WIDTHS = {
    "uint8": 1, "int8": 1, "sbyte": 1, "ubyte": 1,
    "uint16": 2, "int16": 2, "sword": 2, "uword": 2,
    "uint32": 4, "int32": 4,
}


class AddressRegistryError(ValueError):
    """Raised when a registry cannot be safely loaded."""


def normalize_address(value: Any, width_bits: int = 32) -> int:
    """Return the numeric value of an address without assigning an address domain.

    Integers and explicit hexadecimal strings are accepted. Plain digit strings
    are interpreted as decimal; callers that mean hexadecimal must include 0x.
    """
    if isinstance(value, bool):
        raise ValueError("boolean is not an address")
    if isinstance(value, int):
        number = value
    elif isinstance(value, str):
        text = value.strip().replace("_", "")
        if not text:
            raise ValueError("empty address")
        if text.lower().startswith("0x"):
            number = int(text[2:], 16)
        else:
            number = int(text, 10)
    else:
        raise ValueError("address must be an integer or string")
    if width_bits <= 0:
        raise ValueError("width_bits must be positive")
    if number < 0 or number >= (1 << width_bits):
        raise ValueError("address is outside the configured unsigned width")
    return number


def format_address(value: Any, width_bits: int = 32) -> str:
    """Format an address as a fixed-width uppercase hexadecimal value."""
    number = normalize_address(value, width_bits=width_bits)
    digits = (width_bits + 3) // 4
    return "0x" + format(number, "0{}X".format(digits))


def _parse_nonnegative_int(value: Any) -> Optional[int]:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return None
    try:
        result = int(value)
    except (TypeError, ValueError):
        return None
    return result if result >= 0 else None


def _record_class(record: Mapping[str, Any]) -> str:
    return str(record.get("registry_record_class") or record.get("record_class") or "")


def _record_address(record: Mapping[str, Any]) -> Optional[int]:
    """Resolve only the numeric component; address-space resolution is separate."""
    value = record.get("address_numeric")
    if value not in (None, ""):
        if isinstance(value, bool):
            raise ValueError("address_numeric cannot be boolean")
        number = int(value)
    elif record.get("address_normalized") not in (None, ""):
        number = normalize_address(record["address_normalized"])
    elif record.get("address") not in (None, ""):
        number = normalize_address(record["address"])
    else:
        return None
    if number < 0 or number >= (1 << 32):
        raise ValueError("address is outside unsigned 32-bit range")
    normalized = record.get("address_normalized")
    if normalized not in (None, "") and normalize_address(normalized) != number:
        raise ValueError("address_numeric and address_normalized disagree")
    raw = record.get("address")
    if raw not in (None, "") and normalize_address(raw) != number:
        raise ValueError("address and numeric address disagree")
    return number


def _storage_width(record: Mapping[str, Any]) -> Optional[int]:
    width = _parse_nonnegative_int(record.get("element_width_bytes"))
    if width:
        return width
    storage = str(record.get("element_type") or record.get("storage_type") or "").lower()
    return _STORAGE_WIDTHS.get(storage)


def validate_address_registry(
    data: Mapping[str, Any],
    expected_target_sha256: Optional[str] = None,
) -> Dict[str, Any]:
    """Validate the registry envelope and report errors/warnings without mutation.

    Duplicate address keys are warnings, not errors: distinct declarations and
    placements must remain separately queryable.
    """
    errors: List[str] = []
    warnings: List[str] = []

    if not isinstance(data, Mapping):
        return {
            "valid": False,
            "errors": ["registry root must be a JSON object"],
            "warnings": [],
            "record_count": 0,
        }

    for field in ("schema", "schema_version", "records", "target"):
        if field not in data:
            errors.append("missing top-level field: {}".format(field))

    if not isinstance(data.get("schema"), str) or not data.get("schema"):
        errors.append("schema must be a non-empty string")
    if not isinstance(data.get("schema_version"), str) or not data.get("schema_version"):
        errors.append("schema_version must be a non-empty string")
    target = data.get("target")
    if not isinstance(target, Mapping):
        errors.append("target must be a JSON object")
        target = {}

    target_sha = target.get("source_sha256")
    if target_sha and not _SHA256_RE.fullmatch(str(target_sha)):
        errors.append("target.source_sha256 must be a 64-character SHA-256")
    if expected_target_sha256:
        if not _SHA256_RE.fullmatch(expected_target_sha256):
            errors.append("expected_target_sha256 is malformed")
        elif str(target_sha).lower() != expected_target_sha256.lower():
            errors.append("target SHA-256 does not match expected_target_sha256")

    records = data.get("records")
    if not isinstance(records, list):
        errors.append("records must be a JSON array")
        records = []

    record_ids = set()
    address_groups: Dict[Tuple[str, int], List[str]] = defaultdict(list)
    class_counts: Counter = Counter()
    domain_counts: Counter = Counter()
    payload_count = 0
    target_count = 0

    for index, record in enumerate(records):
        prefix = "records[{}]".format(index)
        if not isinstance(record, Mapping):
            errors.append("{} must be a JSON object".format(prefix))
            continue

        record_id = str(record.get("registry_id") or record.get("candidate_id") or "")
        if not record_id:
            errors.append("{} has no registry_id or candidate_id".format(prefix))
        elif record_id in record_ids:
            errors.append("{} duplicates record id {}".format(prefix, record_id))
        else:
            record_ids.add(record_id)

        klass = _record_class(record)
        if not klass:
            errors.append("{} has no record class".format(prefix))
        class_counts[klass or "(missing)"] += 1

        try:
            numeric = _record_address(record)
        except (TypeError, ValueError) as exc:
            errors.append("{} address: {}".format(prefix, exc))
            numeric = None

        if numeric is None:
            warnings.append("{} has no numeric address".format(prefix))
        else:
            domain = str(record.get("address_space") or record.get("address_domain") or "unknown")
            address_groups[(domain, numeric)].append(record_id or prefix)
            domain_counts[domain] += 1

        is_target = klass in _TARGET_CLASSES
        is_donor = (
            klass in _DONOR_CLASSES
            or str(record.get("evidence_class") or "") == "cross_arch_donor"
            or record.get("sh705x_compatible") is False
            or record.get("is_target_proof") is False
        )
        if is_target:
            target_count += 1
            if is_donor:
                errors.append("{} marks donor/cross-architecture evidence as target proof".format(prefix))
            if not record.get("address_space"):
                errors.append("{} target record has no address_space".format(prefix))
            record_target_sha = record.get("target_rom_sha256")
            if target_sha and record_target_sha and str(record_target_sha).lower() != str(target_sha).lower():
                errors.append("{} target_rom_sha256 conflicts with the registry target".format(prefix))
            if target_sha and not record_target_sha:
                warnings.append("{} target record has no target_rom_sha256".format(prefix))
        elif is_donor and klass in _DEFINITION_CLASSES:
            errors.append("{} donor evidence cannot be labelled definition-only target reference".format(prefix))

        payload = record.get("payload_sha256")
        if payload not in (None, ""):
            if not _SHA256_RE.fullmatch(str(payload)):
                errors.append("{} payload_sha256 is malformed".format(prefix))
            else:
                payload_count += 1

        byte_length = _parse_nonnegative_int(record.get("byte_length"))
        dim1 = _parse_nonnegative_int(record.get("dim1"))
        dim2 = _parse_nonnegative_int(record.get("dim2"))
        width = _storage_width(record)
        if byte_length is not None and dim1 and dim2 and width:
            expected_length = dim1 * dim2 * width
            if byte_length != expected_length:
                errors.append(
                    "{} byte_length {} != dim1*dim2*element_width_bytes {}".format(
                        prefix, byte_length, expected_length
                    )
                )
        elif is_target and (dim1 is None or dim2 is None or width is None):
            warnings.append("{} target geometry/storage extent is incomplete".format(prefix))

    duplicate_groups = []
    for (domain, numeric), ids in sorted(address_groups.items(), key=lambda item: (item[0][0], item[0][1])):
        if len(ids) > 1:
            duplicate_groups.append({
                "address_space": domain,
                "address_normalized": format_address(numeric),
                "record_ids": ids,
                "record_count": len(ids),
            })
            warnings.append(
                "duplicate address group retained: {} {}".format(domain, format_address(numeric))
            )

    counts = data.get("counts")
    if isinstance(counts, Mapping):
        declared_total = _parse_nonnegative_int(counts.get("total_records"))
        if declared_total is not None and declared_total != len(records):
            errors.append("counts.total_records does not match records length")
        declared_target = _parse_nonnegative_int(counts.get("target_total"))
        if declared_target is not None and declared_target != target_count:
            errors.append("counts.target_total does not match target record classes")
    else:
        warnings.append("counts object is absent")

    sources = data.get("sources")
    if isinstance(sources, Mapping):
        for name, source in sources.items():
            if not isinstance(source, Mapping):
                errors.append("sources.{} must be an object".format(name))
                continue
            blob = source.get("git_blob_sha")
            if blob and not _GIT_BLOB_RE.fullmatch(str(blob)):
                errors.append("sources.{}.git_blob_sha is malformed".format(name))
    else:
        warnings.append("sources object is absent")

    return {
        "valid": not errors,
        "errors": errors,
        "warnings": warnings,
        "record_count": len(records),
        "record_id_count": len(record_ids),
        "target_record_count": target_count,
        "record_class_counts": dict(sorted(class_counts.items())),
        "address_domain_counts": dict(sorted(domain_counts.items())),
        "unique_domain_address_count": len(address_groups),
        "duplicate_address_groups": duplicate_groups,
        "records_with_payload_sha256": payload_count,
    }


def load_address_registry(
    path: Any,
    expected_target_sha256: Optional[str] = None,
) -> Dict[str, Any]:
    """Load and validate a JSON registry. Source file is opened read-only."""
    registry_path = Path(path)
    try:
        with registry_path.open("r", encoding="utf-8") as stream:
            data = json.load(stream)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise AddressRegistryError("cannot read registry {}: {}".format(registry_path, exc)) from exc

    report = validate_address_registry(data, expected_target_sha256=expected_target_sha256)
    if not report["valid"]:
        raise AddressRegistryError("; ".join(report["errors"]))
    return data


def query_address(
    registry_data: Mapping[str, Any],
    address: Any,
    address_space: Optional[str] = None,
    record_class: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Return all records at an address; optional domain/class filters are exact.

    The function intentionally returns a list, never a single preferred record.
    """
    numeric = normalize_address(address)
    matches: List[Dict[str, Any]] = []
    for record in registry_data.get("records", []):
        if not isinstance(record, Mapping):
            continue
        try:
            record_numeric = _record_address(record)
        except (TypeError, ValueError):
            continue
        if record_numeric != numeric:
            continue
        domain = str(record.get("address_space") or record.get("address_domain") or "")
        klass = _record_class(record)
        if address_space is not None and domain != address_space:
            continue
        if record_class is not None and klass != record_class:
            continue
        matches.append(dict(record))
    return matches


def validate_source_crosswalk(
    path: Any,
    registry_data: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """Validate a TSV source crosswalk while retaining flagged malformed source rows."""
    crosswalk_path = Path(path)
    errors: List[str] = []
    warnings: List[str] = []
    required = {
        "source_id", "source_path", "source_git_blob_sha", "source_record_class",
        "raw_address", "address_normalized", "parse_status", "raw_record",
    }
    source_counts: Counter = Counter()
    record_classes: Counter = Counter()
    parse_warnings: List[Dict[str, str]] = []
    row_count = 0

    try:
        stream = crosswalk_path.open("r", encoding="utf-8", newline="")
    except OSError as exc:
        return {
            "valid": False,
            "errors": ["cannot open source crosswalk {}: {}".format(crosswalk_path, exc)],
            "warnings": [],
            "row_count": 0,
        }

    with stream:
        reader = csv.DictReader(stream, delimiter="\\t")
        fieldnames = reader.fieldnames or []
        missing = sorted(required.difference(fieldnames))
        if missing:
            errors.append("source crosswalk missing required columns: {}".format(", ".join(missing)))

        try:
            for line_no, row in enumerate(reader, start=2):
                row_count += 1
                if None in row:
                    errors.append("source crosswalk line {} has more fields than the header".format(line_no))
                    continue
                if any(value is None for value in row.values()):
                    errors.append("source crosswalk line {} has fewer fields than the header".format(line_no))
                    continue
                source_id = row.get("source_id", "")
                source_counts[source_id] += 1
                record_classes[row.get("source_record_class", "")] += 1
                blob = row.get("source_git_blob_sha", "")
                if blob and not _GIT_BLOB_RE.fullmatch(blob):
                    errors.append("source crosswalk line {} has malformed Git blob SHA".format(line_no))
                if row.get("parse_status") != "OK":
                    parse_warnings.append({
                        "line": str(line_no),
                        "source_id": source_id,
                        "status": row.get("parse_status", ""),
                        "raw_address": row.get("raw_address", ""),
                    })
                    if not row.get("raw_record"):
                        errors.append("source crosswalk line {} drops a flagged raw source record".format(line_no))
                if row.get("source_record_class") == "DONOR_PAYLOAD_CORROBORATION_ROW":
                    if row.get("address_role") == "target_proof":
                        errors.append("donor crosswalk row is incorrectly typed as target proof at line {}".format(line_no))
        except csv.Error as exc:
            errors.append("source crosswalk TSV parse error: {}".format(exc))

    declared = None
    expected_counts = None
    if isinstance(registry_data, Mapping):
        companions = registry_data.get("companion_outputs", {})
        source_meta = companions.get("source_crosswalk", {}) if isinstance(companions, Mapping) else {}
        declared = _parse_nonnegative_int(source_meta.get("data_rows")) if isinstance(source_meta, Mapping) else None
        expected_counts = source_meta.get("source_record_counts") if isinstance(source_meta, Mapping) else None
    if declared is not None and declared != row_count:
        errors.append("source crosswalk row count {} != declared {}".format(row_count, declared))
    if isinstance(expected_counts, Mapping):
        for source_id, expected in expected_counts.items():
            if source_counts.get(source_id, 0) != int(expected):
                errors.append("source crosswalk count mismatch for {}".format(source_id))
        for source_id in source_counts:
            if source_id not in expected_counts:
                warnings.append("source crosswalk has undeclared source_id {}".format(source_id))

    return {
        "valid": not errors,
        "errors": errors,
        "warnings": warnings,
        "row_count": row_count,
        "column_count": len(fieldnames) if "fieldnames" in locals() else 0,
        "source_counts": dict(sorted(source_counts.items())),
        "record_class_counts": dict(sorted(record_classes.items())),
        "preserved_parse_warnings": parse_warnings,
    }


__all__ = [
    "AddressRegistryError",
    "format_address",
    "load_address_registry",
    "normalize_address",
    "query_address",
    "validate_address_registry",
    "validate_source_crosswalk",
]
