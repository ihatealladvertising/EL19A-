"""Deterministic WO90015 calibration-intelligence pilot adapter.

Consumes four pinned, already-produced evidence artifacts. It does not scan
ROMs, score candidates, infer physical semantics, or classify evolution.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import tempfile
from pathlib import Path
from typing import Any, Iterable, Mapping

from lib.romtool.evidence_graph import (
    build_graph_snapshot,
    canonical_json,
    sha256_json,
    write_graph_snapshot,
)

BASE_SCHEMA = "spec:sh705x-datamodel-v1.0.0"
EXTENSION_SCHEMA = "sh705x-calibration-intelligence-v1.1.0"
TOOL_VERSION = "0.1.0"

PILOT_INPUTS = {
    "pair_rows": (
        "EVIDENCE/wo90015/NONUNIFORM_CANDIDATE_EVIDENCE_JOIN_2026-12-04.tsv",
        "82260f6be1ab3200f87fb40327099fcf8440b371",
        {
            "pair_id", "image_a", "image_b", "rom_sha256_a", "rom_sha256_b",
            "table_observation_a", "table_observation_b", "match_basis",
            "semantic_equivalence_asserted", "cohort",
        },
    ),
    "endpoint_rows": (
        "EVIDENCE/wo90015/NONUNIFORM_CANDIDATE_ENDPOINT_EVIDENCE_2026-12-04.tsv",
        "6193cb7d7839192486cf71fcb7cbe0750dd6621c",
        {
            "cohort", "observation_id", "image_id", "rom_sha256", "source_file",
            "address_hex", "extent_bytes", "element_type", "dim1", "dim2",
            "payload_sha256", "axis_storage_descriptor_status",
            "raw_axis_payload_available", "decoded_axis_values_available",
            "axis_placement_or_pointer_available",
        },
    ),
    "xml_links": (
        "EVIDENCE/wo90015/NONUNIFORM_CANDIDATE_XML_DECLARATION_LINKS_2026-12-04.tsv",
        "87a25efa149c8a9ccf75ea51d26b3cb44438b136",
        {
            "observation_id", "xml_doc_id", "xml_independence_class",
            "xml_source_sha256", "xml_source_path", "is_target_proof",
        },
    ),
    "summary": (
        "EVIDENCE/wo90015/NONUNIFORM_CANDIDATE_EVIDENCE_SUMMARY_2026-12-04.json",
        "ee101a7e10f02c19a44fc788947fb1c7cf403fc1",
        set(),
    ),
}

INDEPENDENCE_CLASSES = {
    "independent",
    "near_duplicate",
    "inherited_xml",
    "copied_a2l",
    "unknown",
}

DIMENSIONS = (
    "application_rom_identity",
    "firmware_lineage",
    "structural_table",
    "payload",
    "function_neighborhood",
    "reader_query",
    "ram_consumer",
    "donor_metadata",
    "target_semantic_evidence",
    "variant_evolution",
)


def git_blob_sha1(payload: bytes) -> str:
    """Return the Git object SHA-1 for an exact blob byte sequence."""
    header = b"blob " + str(len(payload)).encode("ascii") + b"\0"
    return hashlib.sha1(header + payload).hexdigest()


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _text(value: Any) -> str:
    return "" if value is None else str(value).strip()


def _bool(value: Any) -> bool | None:
    text = _text(value).lower()
    if text in ("true", "1", "yes", "y"):
        return True
    if text in ("false", "0", "no", "n"):
        return False
    return None


def _int(value: Any) -> int | None:
    text = _text(value)
    if not text:
        return None
    try:
        return int(text, 0)
    except ValueError:
        try:
            return int(text, 10)
        except ValueError:
            return None


def _independence(value: Any) -> str:
    text = _text(value).lower()
    return text if text in INDEPENDENCE_CLASSES else "unknown"


def _read_tsv(payload: bytes, required_headers: set[str], source_id: str) -> list[dict[str, str]]:
    decoded = payload.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(decoded, newline=""), delimiter="\t")
    headers = set(reader.fieldnames or [])
    missing = sorted(required_headers - headers)
    if missing:
        raise ValueError("{} is missing required TSV columns: {}".format(source_id, ", ".join(missing)))
    return [dict(row) for row in reader]


def _read_pinned_inputs(root: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    loaded: dict[str, Any] = {}
    source_pins: list[dict[str, Any]] = []
    for source_id, (relative_path, expected_git_sha, required_headers) in PILOT_INPUTS.items():
        path = root / relative_path
        if not path.is_file():
            raise FileNotFoundError("required pilot input missing: {}".format(relative_path))
        payload = path.read_bytes()
        observed_git_sha = git_blob_sha1(payload)
        observed_sha256 = _sha256(payload)
        if observed_git_sha != expected_git_sha:
            raise ValueError(
                "pinned Git blob SHA-1 mismatch for {}: expected {}, observed {}".format(
                    relative_path, expected_git_sha, observed_git_sha
                )
            )
        if source_id == "summary":
            data = json.loads(payload.decode("utf-8-sig"))
        else:
            data = _read_tsv(payload, required_headers, source_id)
        loaded[source_id] = data
        source_pins.append({
            "source_id": source_id,
            "path": relative_path,
            "expected_git_blob_sha1": expected_git_sha,
            "observed_git_blob_sha1": observed_git_sha,
            "sha256": observed_sha256,
            "size_bytes": len(payload),
            "record_count": len(data) if isinstance(data, list) else 1,
        })
    return loaded, source_pins


def _artifact_id(image_id: str, rom_sha256: str) -> str:
    basename = image_id.replace(":", "_") + ".bin"
    return "rom:{}#{}".format(basename, rom_sha256)


def _instance_from_endpoint(row: Mapping[str, Any]) -> dict[str, Any]:
    image_id = _text(row.get("image_id"))
    rom_sha = _text(row.get("rom_sha256")).lower()
    payload_sha = _text(row.get("payload_sha256")).lower()
    address = _text(row.get("address_hex")) or _text(row.get("address_decimal"))
    if len(rom_sha) != 64 or len(payload_sha) != 64:
        raise ValueError("endpoint row has invalid ROM/payload SHA-256: {}".format(row.get("observation_id")))
    if not image_id or not address:
        raise ValueError("endpoint row lacks image/address identity: {}".format(row.get("observation_id")))
    artifact = _artifact_id(image_id, rom_sha)
    extent = _int(row.get("extent_bytes"))
    if extent is None or extent <= 0:
        raise ValueError("endpoint row has invalid byte extent: {}".format(row.get("observation_id")))
    element_type = _text(row.get("element_type")) or "unknown"
    dim1 = _int(row.get("dim1"))
    dim2 = _int(row.get("dim2"))
    locator = {
        "artifact_id": artifact,
        "storage_address_domain": "unknown",
        "table_address": address,
        "byte_extent": extent,
        "element_type": element_type,
        "dim1": dim1,
        "dim2": dim2,
        "payload_sha256": payload_sha,
    }
    instance_id = "calinst:" + sha256_json(locator)
    independence = "independent"
    return {
        "instance_id": instance_id,
        "obj_id": "obj:{}#{}".format(artifact, payload_sha),
        "artifact_id": artifact,
        "storage_address_domain": "unknown",
        "table_address": address,
        "byte_extent": extent,
        "element_type": element_type,
        "dim1": dim1,
        "dim2": dim2,
        "payload_sha256": payload_sha,
        "translation_provenance": "WO90015 endpoint row; storage-address domain not independently resolved",
        "resolution_status": "unresolved",
        "source_observation_ids": [_text(row.get("observation_id"))],
        "evidence_links": [{
            "ev_id": "ev:" + rom_sha,
            "source_independence": independence,
            "independence_reason": "unique decoded ROM SHA-256 identifies the source image",
        }],
    }


def _link(
    ev_id: str,
    independence: str,
    reason: str,
    source_record_id: str = "",
    source_path: str = "",
) -> dict[str, Any]:
    return {
        "ev_id": ev_id,
        "source_independence": _independence(independence),
        "independence_reason": reason,
        "source_record_id": source_record_id or None,
        "source_path": source_path or None,
    }


def _dimension(
    support: Iterable[Mapping[str, Any]] = (),
    contradiction: Iterable[Mapping[str, Any]] = (),
    unavailable_reason: str = "",
) -> dict[str, Any]:
    def unique(items: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
        by_key: dict[tuple[str, str, str], dict[str, Any]] = {}
        for item in items:
            value = dict(item)
            key = (
                _text(value.get("ev_id")),
                _text(value.get("source_independence")),
                _text(value.get("source_record_id")),
            )
            by_key[key] = value
        return [by_key[key] for key in sorted(by_key)]
    positive = unique(support)
    negative = unique(contradiction)
    unavailable = not positive and not negative
    return {
        "support": positive,
        "contradiction": negative,
        "unavailable": unavailable,
        "unavailable_reason": unavailable_reason if unavailable else None,
    }


def _parse_json_array(value: Any) -> list[Any]:
    text = _text(value)
    if not text:
        return []
    try:
        parsed = json.loads(text)
    except (TypeError, ValueError):
        return [part for part in text.split(";") if part]
    return parsed if isinstance(parsed, list) else []


def _xml_link(row: Mapping[str, Any]) -> dict[str, Any] | None:
    source_sha = _text(row.get("xml_source_sha256")).lower()
    if len(source_sha) != 64:
        return None
    independence = _independence(row.get("xml_independence_class"))
    tags = _text(row.get("xml_independence_tags"))
    reason = tags or "WO90015 XML document independence class: {}".format(independence)
    return _link(
        "ev:" + source_sha,
        independence,
        reason,
        source_record_id=_text(row.get("xml_doc_id")),
        source_path=_text(row.get("xml_source_path")),
    )


def _candidate_dimensions(
    pair: Mapping[str, Any],
    endpoint_a: Mapping[str, Any],
    endpoint_b: Mapping[str, Any],
    xml_by_observation: Mapping[str, list[Mapping[str, Any]]],
) -> dict[str, Any]:
    sha_a = _text(pair.get("rom_sha256_a")).lower()
    sha_b = _text(pair.get("rom_sha256_b")).lower()
    independence = "near_duplicate" if sha_a == sha_b else "independent"
    reason = "same decoded ROM bytes" if sha_a == sha_b else "distinct decoded ROM SHA-256 images"
    rom_a = _link("ev:" + sha_a, independence, reason, _text(pair.get("table_observation_a")))
    rom_b = _link("ev:" + sha_b, independence, reason, _text(pair.get("table_observation_b")))
    both_roms = [rom_a, rom_b]

    disposition_a = _text(pair.get("application_context_disposition_a"))
    disposition_b = _text(pair.get("application_context_disposition_b"))
    conflict_a = _text(pair.get("application_context_metadata_conflicts_a"))
    conflict_b = _text(pair.get("application_context_metadata_conflicts_b"))
    if conflict_a or conflict_b:
        application = _dimension(unavailable_reason="application metadata conflict is present; no common application assertion")
    elif disposition_a.startswith("RESOLVED_UNIQUE") and disposition_b.startswith("RESOLVED_UNIQUE"):
        application = _dimension(support=both_roms)
    else:
        application = _dimension(unavailable_reason="one or both application contexts are not uniquely resolved")

    geometry = _bool(pair.get("geometry_compatible"))
    if geometry is True:
        structural = _dimension(support=both_roms)
    elif geometry is False:
        structural = _dimension(contradiction=both_roms)
    else:
        structural = _dimension(unavailable_reason="geometry compatibility is not stated")

    payload_a = _text(pair.get("payload_sha256_a")).lower()
    payload_b = _text(pair.get("payload_sha256_b")).lower()
    if payload_a and payload_a == payload_b:
        payload = _dimension(support=both_roms)
    else:
        payload = _dimension(unavailable_reason="payloads differ or are incomplete; no normalized comparison was performed")

    reader_links: list[dict[str, Any]] = []
    for side, rom_link in (("a", rom_a), ("b", rom_b)):
        count = _int(pair.get("reader_exact_match_count_" + side)) or 0
        if count > 0:
            reader_refs = _parse_json_array(pair.get("reader_trace_refs_" + side))
            reader_pcs = _parse_json_array(pair.get("reader_call_pcs_" + side))
            detail = "exact Reader Trace match count {}; refs {}; PCs {}".format(
                count, reader_refs, reader_pcs
            )
            reader_links.append(_link(
                rom_link["ev_id"],
                rom_link["source_independence"],
                detail,
                _text(pair.get("table_observation_" + side)),
            ))
    reader = _dimension(
        support=reader_links,
        unavailable_reason="no exact target Reader Trace match in this pair",
    )

    donor_links: list[dict[str, Any]] = []
    for observation_id in (
        _text(pair.get("table_observation_a")),
        _text(pair.get("table_observation_b")),
    ):
        for xml_row in xml_by_observation.get(observation_id, []):
            link = _xml_link(xml_row)
            if link:
                donor_links.append(link)
    donor = _dimension(
        support=donor_links,
        unavailable_reason="no XML declaration links for either endpoint",
    )

    return {
        "application_rom_identity": application,
        "firmware_lineage": _dimension(unavailable_reason="no firmware/function lineage evidence in the WO90015 package"),
        "structural_table": structural,
        "payload": payload,
        "function_neighborhood": _dimension(unavailable_reason="no caller/function neighbourhood comparison in this package"),
        "reader_query": reader,
        "ram_consumer": _dimension(unavailable_reason="reader staging is not an established downstream actuator/consumer endpoint"),
        "donor_metadata": donor,
        "target_semantic_evidence": _dimension(unavailable_reason="no physical name, unit, conversion or semantic role is established"),
        "variant_evolution": _dimension(unavailable_reason="no controlled stock/year/engine/transmission evolution comparison is asserted"),
    }


def _merge_dimensions(target: dict[str, Any], incoming: Mapping[str, Any]) -> None:
    for name in DIMENSIONS:
        current = target[name]
        new = incoming[name]
        for field in ("support", "contradiction"):
            combined = list(current.get(field) or []) + list(new.get(field) or [])
            current[field] = _dimension(
                support=combined if field == "support" else current.get("support", []),
                contradiction=combined if field == "contradiction" else current.get("contradiction", []),
            )[field]
        if current.get("support") or current.get("contradiction"):
            current["unavailable"] = False
            current["unavailable_reason"] = None
        elif new.get("unavailable_reason"):
            current["unavailable"] = True
            current["unavailable_reason"] = new["unavailable_reason"]


def _candidate_id(instance_a: str, instance_b: str, match_basis: str, orientation: str = "symmetric") -> str:
    a, b = (instance_a, instance_b)
    if orientation == "symmetric" and b < a:
        a, b = b, a
    return "calrec:" + sha256_json({
        "instance_a": a,
        "instance_b": b,
        "match_basis": match_basis,
        "comparison_orientation": orientation,
    })


def _derived_source(source_id: str, source_path: str, evidence_class: str, records: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "source_id": source_id,
        "source_path": source_path,
        "source_hash": sha256_json(records),
        "evidence_class": evidence_class,
        "availability_state": "available",
        "records": records,
    }


def build_pilot_bundle(root: str | Path) -> dict[str, Any]:
    """Load pinned WO90015 inputs and build the additive bundle plus graph."""
    root_path = Path(root)
    loaded, source_pins = _read_pinned_inputs(root_path)
    pair_rows = loaded["pair_rows"]
    endpoint_rows = loaded["endpoint_rows"]
    xml_rows = loaded["xml_links"]
    summary = loaded["summary"]

    validation = summary.get("validation") or {}
    denominators = summary.get("denominators") or {}
    expected_counts = {
        "candidate_pair_rows": len(pair_rows),
        "distinct_candidate_observation_ids": len(endpoint_rows),
        "exact_xml_endpoint_links": len(xml_rows),
    }
    for key, actual in expected_counts.items():
        expected = validation.get(key)
        if expected is not None and int(expected) != actual:
            raise ValueError("{} count mismatch: summary {}, actual {}".format(key, expected, actual))
    if int(denominators.get("missing_or_mismatched_source_endpoints", 0)) != 0:
        raise ValueError("WO90015 summary reports missing or mismatched source endpoints")
    if int(validation.get("semantic_equivalence_asserted_rows", 0)) != 0:
        raise ValueError("WO90015 summary unexpectedly asserts semantic equivalence")
    if int(validation.get("xml_target_proof_true_rows", 0)) != 0:
        raise ValueError("WO90015 summary unexpectedly promotes XML to target proof")
    if any(_bool(row.get("semantic_equivalence_asserted")) is True for row in pair_rows):
        raise ValueError("a WO90015 pair row asserts semantic equivalence; refusing promotion")
    if any(_bool(row.get("calibration_semantics_promoted")) is True for row in pair_rows):
        raise ValueError("a WO90015 pair row promotes calibration semantics; refusing promotion")
    if any(_bool(row.get("is_target_proof")) is True for row in xml_rows):
        raise ValueError("an XML declaration row is marked target proof; refusing promotion")

    endpoint_by_observation: dict[str, dict[str, Any]] = {}
    instances_by_id: dict[str, dict[str, Any]] = {}
    observation_to_instance: dict[str, str] = {}
    artifacts: dict[str, dict[str, Any]] = {}
    evidence_by_id: dict[str, dict[str, Any]] = {}

    for row in endpoint_rows:
        observation_id = _text(row.get("observation_id"))
        if not observation_id or observation_id in endpoint_by_observation:
            raise ValueError("duplicate or empty endpoint observation_id: {}".format(observation_id))
        endpoint_by_observation[observation_id] = row
        instance = _instance_from_endpoint(row)
        instance_id = instance["instance_id"]
        observation_to_instance[observation_id] = instance_id
        if instance_id in instances_by_id:
            existing = instances_by_id[instance_id]
            existing["source_observation_ids"] = sorted(set(existing["source_observation_ids"] + instance["source_observation_ids"]))
            existing["evidence_links"] = _dimension(
                support=existing["evidence_links"] + instance["evidence_links"]
            )["support"]
        else:
            instances_by_id[instance_id] = instance
        artifact = instance["artifact_id"]
        artifact_row = artifacts.setdefault(artifact, {
            "artifact_id": artifact,
            "decoded_sha256": _text(row.get("rom_sha256")).lower(),
            "image_id": _text(row.get("image_id")),
            "source_paths": [],
            "cohorts": [],
        })
        source_path = _text(row.get("source_file"))
        cohort = _text(row.get("cohort"))
        if source_path and source_path not in artifact_row["source_paths"]:
            artifact_row["source_paths"].append(source_path)
        if cohort and cohort not in artifact_row["cohorts"]:
            artifact_row["cohorts"].append(cohort)
        rom_ev = "ev:" + _text(row.get("rom_sha256")).lower()
        rom_evidence = evidence_by_id.setdefault(rom_ev, {
            "ev_id": rom_ev,
            "source_path": source_path,
            "source_hash": _text(row.get("rom_sha256")).lower(),
            "evidence_class": "target",
            "extraction_method": "WO90015 exact endpoint evidence",
            "observation": "decoded ROM image identified by SHA-256; table observations are linked by tblobs ID",
            "confidence": "high",
            "status": "verified",
            "links": {"image_ids": [], "source_paths": []},
        })
        if _text(row.get("image_id")) and _text(row.get("image_id")) not in rom_evidence["links"]["image_ids"]:
            rom_evidence["links"]["image_ids"].append(_text(row.get("image_id")))
        if source_path and source_path not in rom_evidence["links"]["source_paths"]:
            rom_evidence["links"]["source_paths"].append(source_path)

    xml_by_observation: dict[str, list[dict[str, Any]]] = {}
    xml_doc_records: dict[str, dict[str, Any]] = {}
    for row in xml_rows:
        observation_id = _text(row.get("observation_id"))
        xml_by_observation.setdefault(observation_id, []).append(row)
        link = _xml_link(row)
        if link:
            ev_id = link["ev_id"]
            xml_record = xml_doc_records.setdefault(ev_id, {
                "ev_id": ev_id,
                "source_path": _text(row.get("xml_source_path")),
                "source_hash": _text(row.get("xml_source_sha256")).lower(),
                "evidence_class": "donor",
                "extraction_method": "WO90015 XML declaration crosswalk",
                "observation": "donor declaration metadata; not target proof",
                "confidence": "observed",
                "status": "declaration_only",
                "links": {"xml_doc_ids": [], "independence_classes": [], "source_paths": []},
            })
            doc_id = _text(row.get("xml_doc_id"))
            independence_class = _independence(row.get("xml_independence_class"))
            xml_path = _text(row.get("xml_source_path"))
            if doc_id and doc_id not in xml_record["links"]["xml_doc_ids"]:
                xml_record["links"]["xml_doc_ids"].append(doc_id)
            if independence_class not in xml_record["links"]["independence_classes"]:
                xml_record["links"]["independence_classes"].append(independence_class)
            if xml_path and xml_path not in xml_record["links"]["source_paths"]:
                xml_record["links"]["source_paths"].append(xml_path)

    candidates_by_id: dict[str, dict[str, Any]] = {}
    pair_rows_enriched: list[dict[str, Any]] = []
    for row in pair_rows:
        obs_a = _text(row.get("table_observation_a"))
        obs_b = _text(row.get("table_observation_b"))
        if obs_a not in observation_to_instance or obs_b not in observation_to_instance:
            raise ValueError("pair row references missing endpoint: {}".format(_text(row.get("pair_id"))))
        source_instance_a = observation_to_instance[obs_a]
        source_instance_b = observation_to_instance[obs_b]
        instance_a, instance_b = sorted((source_instance_a, source_instance_b))
        match_basis = _text(row.get("match_basis")) or "unspecified"
        candidate_id = _candidate_id(instance_a, instance_b, match_basis, "symmetric")
        dimensions = _candidate_dimensions(row, endpoint_by_observation[obs_a], endpoint_by_observation[obs_b], xml_by_observation)
        if candidate_id not in candidates_by_id:
            candidates_by_id[candidate_id] = {
                "candidate_id": candidate_id,
                "instance_a": instance_a,
                "instance_b": instance_b,
                "comparison_orientation": "symmetric",
                "role_a": "peer",
                "role_b": "peer",
                "match_basis": match_basis,
                "evidence_dimensions": dimensions,
                "overall_rank": None,
                "is_target_proof": False,
                "semantic_equivalence_asserted": False,
                "status": "unresolved",
                "abstention_reason": _text(row.get("abstention_reason")) or "structural candidate only; semantic equivalence is not asserted",
            }
        else:
            _merge_dimensions(candidates_by_id[candidate_id]["evidence_dimensions"], dimensions)
        enriched = dict(row)
        enriched["candidate_id"] = candidate_id
        enriched["instance_a"] = instance_a
        enriched["instance_b"] = instance_b
        pair_rows_enriched.append(enriched)

    endpoint_rows_enriched: list[dict[str, Any]] = []
    for row in endpoint_rows:
        enriched = dict(row)
        observation_id = _text(row.get("observation_id"))
        instance_id = observation_to_instance[observation_id]
        instance = instances_by_id[instance_id]
        enriched["instance_id"] = instance_id
        enriched["obj_id"] = instance["obj_id"]
        enriched["artifact_id"] = instance["artifact_id"]
        endpoint_rows_enriched.append(enriched)

    xml_rows_enriched: list[dict[str, Any]] = []
    for row in xml_rows:
        enriched = dict(row)
        observation_id = _text(row.get("observation_id"))
        if observation_id in observation_to_instance:
            enriched["instance_id"] = observation_to_instance[observation_id]
        source_sha = _text(row.get("xml_source_sha256")).lower()
        if len(source_sha) == 64:
            enriched["ev_id"] = "ev:" + source_sha
        xml_rows_enriched.append(enriched)

    candidates = [candidates_by_id[key] for key in sorted(candidates_by_id)]
    instances = [instances_by_id[key] for key in sorted(instances_by_id)]
    artifact_rows = [artifacts[key] for key in sorted(artifacts)]
    for row in artifact_rows:
        row["source_paths"] = sorted(row["source_paths"])
        row["cohorts"] = sorted(row["cohorts"])
    evidence_records = [evidence_by_id[key] for key in sorted(evidence_by_id)]
    evidence_records.extend(xml_doc_records[key] for key in sorted(xml_doc_records))
    for record in evidence_records:
        links = record.get("links") or {}
        for key, value in list(links.items()):
            if isinstance(value, list):
                links[key] = sorted(value)

    evidence_link_rows: list[dict[str, Any]] = []
    for instance in instances:
        for link in instance["evidence_links"]:
            evidence_link_rows.append({
                "ev_id": link["ev_id"],
                "instance_id": instance["instance_id"],
                "source_independence": link["source_independence"],
                "independence_reason": link["independence_reason"],
                "source_record_id": instance["source_observation_ids"][0] if instance["source_observation_ids"] else "",
            })
    for candidate in candidates:
        for dimension_name, dimension in candidate["evidence_dimensions"].items():
            for polarity in ("support", "contradiction"):
                for link in dimension[polarity]:
                    evidence_link_rows.append({
                        "ev_id": link["ev_id"],
                        "candidate_id": candidate["candidate_id"],
                        "dimension": dimension_name,
                        "polarity": polarity,
                        "source_independence": link["source_independence"],
                        "independence_reason": link["independence_reason"],
                        "source_record_id": link.get("source_record_id") or "",
                        "source_path": link.get("source_path") or "",
                    })

    input_by_id = {item["source_id"]: item for item in source_pins}
    raw_source_records = [
        ("wo90015_pair_rows", "pair_rows", pair_rows_enriched, "derived_target_structure"),
        ("wo90015_endpoint_rows", "endpoint_rows", endpoint_rows_enriched, "target_structure"),
        ("wo90015_xml_links", "xml_links", xml_rows_enriched, "donor_metadata"),
        ("wo90015_summary", "summary", [summary], "derived_summary"),
    ]
    graph_sources: list[dict[str, Any]] = []
    for source_id, key, records, evidence_class in raw_source_records:
        pin = input_by_id[key]
        graph_sources.append({
            "source_id": source_id,
            "source_path": pin["path"],
            "source_hash": pin["sha256"],
            "observed_hash": pin["sha256"],
            "expected_git_blob_sha1": pin["expected_git_blob_sha1"],
            "observed_git_blob_sha1": pin["observed_git_blob_sha1"],
            "evidence_class": evidence_class,
            "availability_state": "available",
            "records": records,
        })
    graph_sources.extend([
        _derived_source("derived_rom_artifacts", "derived:rom_artifacts", "target", artifact_rows),
        _derived_source("derived_calibration_instances", "derived:calibration_instances", "target_structure", instances),
        _derived_source("derived_recognition_candidates", "derived:recognition_candidates", "hypothesis", candidates),
        _derived_source("derived_evidence_links", "derived:evidence_links", "provenance", evidence_link_rows),
        _derived_source("derived_evidence_records", "derived:evidence_records", "evidence", evidence_records),
    ])
    graph = build_graph_snapshot(graph_sources)

    input_artifacts = sorted(artifacts)
    cohort_coverage = summary.get("cohort_coverage") or {}
    bundle_core = {
        "base_schema": BASE_SCHEMA,
        "extension_schema": EXTENSION_SCHEMA,
        "input_artifacts": input_artifacts,
        "source_pins": source_pins,
        "artifacts": artifact_rows,
        "evidence": evidence_records,
        "calibration_concepts": [],
        "calibration_instances": instances,
        "calibration_lineage_edges": [],
        "calibration_change_events": [],
        "recognition_candidates": candidates,
        "summary": {
            "pair_source_rows": len(pair_rows),
            "candidate_entities": len(candidates),
            "distinct_observation_endpoints": len(endpoint_rows),
            "calibration_instance_entities": len(instances),
            "xml_declaration_links": len(xml_rows),
            "rom_image_count": len(input_artifacts),
            "semantic_equivalence_asserted_candidates": sum(bool(c["semantic_equivalence_asserted"]) for c in candidates),
            "target_proof_candidates": sum(bool(c["is_target_proof"]) for c in candidates),
            "axis_storage_descriptor_observations": int(summary.get("axis_evidence", {}).get("candidate_endpoints_with_axis_storage_type_descriptors", 0)),
            "raw_axis_payload_bytes_available": int(summary.get("axis_evidence", {}).get("raw_axis_payload_bytes_available", 0)),
            "decoded_axis_value_observations": int(summary.get("axis_evidence", {}).get("decoded_axis_values_available", 0)),
            "axis_placement_observations": int(summary.get("axis_evidence", {}).get("axis_placement_or_pointer_available", 0)),
            "cohort_coverage": cohort_coverage,
            "calibration_semantics_promoted_rows": int(validation.get("calibration_semantics_promoted_rows", 0)),
            "xml_target_proof_true_rows": int(validation.get("xml_target_proof_true_rows", 0)),
        },
        "analysis_run": {
            "run_id": "run:calibration_intelligence_wo90015:" + sha256_json(source_pins)[:16],
            "tool_name": "lib.romtool.calibration_intelligence",
            "tool_version": TOOL_VERSION,
            "input_artifacts": input_artifacts,
            "output_schema_version": EXTENSION_SCHEMA,
            "arguments": {"pilot": "WO90015", "source_root": "."},
        },
    }
    bundle = dict(bundle_core)
    bundle["analysis_run"]["deterministic_id"] = sha256_json(bundle_core)
    return {
        "bundle": bundle,
        "graph": graph,
        "source_pins": source_pins,
        "summary": bundle["summary"],
    }


def _write_json_atomic(path: Path, value: Any) -> dict[str, Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
    fd, temporary = tempfile.mkstemp(prefix="." + path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    except Exception:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise
    return {"path": path.name, "bytes": len(payload), "sha256": _sha256(payload)}


def write_pilot_outputs(pilot: Mapping[str, Any], output_dir: str | Path) -> dict[str, Any]:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    bundle_result = _write_json_atomic(output / "calibration_intelligence_bundle.json", pilot["bundle"])
    graph_manifest = write_graph_snapshot(pilot["graph"], output / "graph")
    graph_manifest_bytes = (output / "graph" / "manifest.json").read_bytes()
    graph_manifest_result = {
        "path": "graph/manifest.json",
        "bytes": len(graph_manifest_bytes),
        "sha256": _sha256(graph_manifest_bytes),
    }
    graph_outputs = {
        "graph/" + name: {
            "path": "graph/" + name,
            "bytes": details["bytes"],
            "sha256": details["sha256"],
            "records": details["records"],
        }
        for name, details in graph_manifest.get("outputs", {}).items()
    }
    core = {
        "schema": "sh705x-calibration-intelligence-pilot-manifest-v1",
        "source_pins": pilot["source_pins"],
        "summary": pilot["summary"],
        "outputs": {
            "calibration_intelligence_bundle.json": bundle_result,
            **graph_outputs,
            "graph/manifest.json": graph_manifest_result,
        },
        "graph_deterministic_id": graph_manifest.get("deterministic_id"),
    }
    manifest = dict(core)
    manifest["deterministic_id"] = sha256_json(core)
    manifest_result = _write_json_atomic(output / "pilot_manifest.json", manifest)
    return {
        "manifest": manifest,
        "manifest_file": manifest_result,
        "bundle_file": bundle_result,
        "graph_manifest": graph_manifest_result,
        "graph_outputs": graph_outputs,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        pilot = build_pilot_bundle(args.root)
        result = write_pilot_outputs(pilot, args.out_dir)
    except Exception as exc:
        parser.exit(1, "calibration intelligence pilot failed: {}: {}\n".format(type(exc).__name__, exc))
    print(json.dumps({
        "status": "success",
        "summary": pilot["summary"],
        "manifest": result["manifest_file"],
        "bundle": result["bundle_file"],
        "graph_outputs": result["graph_outputs"],
    }, ensure_ascii=False, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
