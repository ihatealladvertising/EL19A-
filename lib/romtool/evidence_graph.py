"""Deterministic, lossless evidence-graph core for cross-ROM calibration intelligence.

This module consumes already-loaded, provenance-bearing source records. It does
not scan ROMs, infer calibration semantics, or replace the v1.0 catalogue.
"""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any, Iterable, Mapping

GRAPH_SCHEMA = "sh705x-evidence-graph-v1"
REFERENCE_FIELDS = {
    "artifact_id": "rom_artifact",
    "obj_id": "calibration_object",
    "call_id": "reader_call",
    "ev_id": "evidence",
    "concept_id": "calibration_concept",
    "instance_id": "calibration_instance",
    "conv_id": "axis_conversion",
    "image_id": "rom_image",
    "image_a": "rom_image",
    "image_b": "rom_image",
    "application_id": "masterrom_application",
    "application_id_a": "masterrom_application",
    "application_id_b": "masterrom_application",
    "part_number_id": "ecm_part_number",
    "rom_code_id": "uprev_rom_code",
    "fid_id": "nissan_fid",
    "ecuid_id": "nissan_ecuid",
    "vehicle_application_id": "nissan_vehicle_application",
    "catalogue_part_number_id": "nissan_catalogue_part_number",
    "superseded_part_number_id": "nissan_catalogue_part_number",
    "instance_a": "calibration_instance",
    "instance_b": "calibration_instance",
    "query_instance": "calibration_instance",
    "donor_instance": "calibration_instance",
    "instances": "calibration_instance",
    "before_instance": "calibration_instance",
    "after_instance": "calibration_instance",
    "source_observation_ids": "table_observation",
    "table_observation_a": "table_observation",
    "table_observation_b": "table_observation",
    "candidate_id": "recognition_candidate",
    "edge_id": "calibration_lineage_edge",
    "event_id": "calibration_change_event",
    "xml_doc_id": "xml_document",
}
IDENTITY_FIELDS = (
    ("artifact_id", "rom_artifact"),
    ("obj_id", "calibration_object"),
    ("call_id", "reader_call"),
    ("ev_id", "evidence"),
    ("concept_id", "calibration_concept"),
    ("instance_id", "calibration_instance"),
    ("conv_id", "axis_conversion"),
    ("image_id", "rom_image"),
    ("application_id", "masterrom_application"),
    ("part_number_id", "ecm_part_number"),
    ("rom_code_id", "uprev_rom_code"),
    ("fid_id", "nissan_fid"),
    ("ecuid_id", "nissan_ecuid"),
    ("vehicle_application_id", "nissan_vehicle_application"),
    ("catalogue_part_number_id", "nissan_catalogue_part_number"),
    ("superseded_part_number_id", "nissan_catalogue_part_number"),
    ("candidate_id", "recognition_candidate"),
    ("edge_id", "calibration_lineage_edge"),
    ("event_id", "calibration_change_event"),
    ("observation_id", "table_observation"),
    ("pair_id", "candidate_pair"),
    ("xml_doc_id", "xml_document"),
)


def canonical_json(value: Any) -> str:
    """Canonical UTF-8 JSON representation used for stable content hashes."""
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_json(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def _stable_source(source: Mapping[str, Any]) -> dict[str, Any]:
    source_id = str(source.get("source_id") or "").strip()
    if not source_id:
        raise ValueError("every source requires a non-empty source_id")
    state = str(source.get("availability_state") or "available")
    if state not in ("available", "unavailable"):
        raise ValueError("availability_state must be available or unavailable")
    expected = str(source.get("expected_hash") or "").lower()
    observed = str(source.get("observed_hash") or source.get("source_hash") or "").lower()
    expected_git_blob = str(source.get("expected_git_blob_sha1") or "").lower()
    observed_git_blob = str(source.get("observed_git_blob_sha1") or "").lower()
    if state == "available" and expected and observed != expected:
        state = "unavailable"
        reason = "source_hash_mismatch"
    elif state == "available" and expected_git_blob and observed_git_blob != expected_git_blob:
        state = "unavailable"
        reason = "git_blob_sha1_mismatch"
    else:
        reason = str(source.get("reason") or "")
    if state == "unavailable" and not reason:
        reason = "provider_unavailable"
    if state == "available" and not observed:
        raise ValueError("available sources require source_hash or observed_hash")
    return {
        "source_id": source_id,
        "source_path": str(source.get("source_path") or ""),
        "source_hash": observed or None,
        "expected_hash": expected or None,
        "expected_git_blob_sha1": expected_git_blob or None,
        "observed_git_blob_sha1": observed_git_blob or None,
        "availability_state": state,
        "evidence_class": str(source.get("evidence_class") or "unknown"),
        "reason": reason,
        "records": list(source.get("records") or []) if state == "available" else [],
        "declared_record_count": len(source.get("records") or []),
    }


def build_graph_snapshot(sources: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Build a deterministic graph while retaining duplicate and unmatched rows.

    Each input is a provider/source envelope with source_id, source_hash,
    evidence_class, availability_state and records. Each record remains a
    distinct source_record node, even when byte-identical to another row.
    """
    normalized = [_stable_source(s) for s in sources]
    normalized.sort(key=lambda s: s["source_id"])
    ids = [s["source_id"] for s in normalized]
    if len(ids) != len(set(ids)):
        raise ValueError("source_id values must be unique within a snapshot")

    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    unmatched: list[dict[str, Any]] = []
    entity_ids: set[str] = set()
    entity_nodes: set[tuple[str, str]] = set()
    pending_refs: list[tuple[str, str, str, str]] = []
    source_summaries: list[dict[str, Any]] = []

    for source in normalized:
        source_node_id = "source:" + source["source_id"] + "#" + (source["source_hash"] or "unavailable")
        nodes.append({
            "node_id": source_node_id,
            "node_type": "source_artifact",
            "source_id": source["source_id"],
            "source_path": source["source_path"],
            "source_hash": source["source_hash"],
            "expected_hash": source["expected_hash"],
            "expected_git_blob_sha1": source["expected_git_blob_sha1"],
            "observed_git_blob_sha1": source["observed_git_blob_sha1"],
            "evidence_class": source["evidence_class"],
            "availability_state": source["availability_state"],
            "reason": source["reason"],
        })
        if source["availability_state"] == "unavailable":
            source_summaries.append({
                "source_id": source["source_id"],
                "source_path": source["source_path"],
                "source_hash": source["source_hash"],
                "expected_hash": source["expected_hash"],
                "expected_git_blob_sha1": source["expected_git_blob_sha1"],
                "observed_git_blob_sha1": source["observed_git_blob_sha1"],
                "availability_state": "unavailable",
                "reason": source["reason"],
                "declared_record_count": source["declared_record_count"],
                "record_count": 0,
            })
            continue

        source_count = 0
        for row_number, row in enumerate(source["records"], start=1):
            if not isinstance(row, Mapping):
                raise ValueError("{} row {} is not an object".format(source["source_id"], row_number))
            raw_row = dict(row)
            row_hash = sha256_json(raw_row)
            row_id = "row:{}:{}:{}".format(source["source_id"], row_number, row_hash)
            nodes.append({
                "node_id": row_id,
                "node_type": "source_record",
                "source_id": source["source_id"],
                "source_row": row_number,
                "source_row_sha256": row_hash,
                "evidence_class": source["evidence_class"],
                "raw_record": raw_row,
            })
            edges.append({
                "edge_id": "edge:" + sha256_json([row_id, source_node_id, "sourced_from"]),
                "source": row_id,
                "target": source_node_id,
                "relationship_type": "sourced_from",
                "status": "observed",
            })
            source_count += 1

            for field, entity_type in IDENTITY_FIELDS:
                identity = raw_row.get(field)
                if identity is None or str(identity).strip() == "":
                    continue
                identity = str(identity)
                entity_ids.add(identity)
                entity_key = (identity, entity_type)
                if entity_key not in entity_nodes:
                    entity_nodes.add(entity_key)
                    nodes.append({
                        "node_id": identity,
                        "node_type": entity_type,
                        "identity_field": field,
                        "identity_value": identity,
                        "evidence_class": source["evidence_class"],
                    })
                edges.append({
                    "edge_id": "edge:" + sha256_json([row_id, identity, "observes"]),
                    "source": row_id,
                    "target": identity,
                    "relationship_type": "observes",
                    "status": "observed",
                })

            for field, entity_type in REFERENCE_FIELDS.items():
                target = raw_row.get(field)
                if isinstance(target, (list, tuple)):
                    for index, item in enumerate(target):
                        if item is not None and str(item).strip():
                            pending_refs.append((row_id, str(item), "{}[{}]".format(field, index), entity_type))
                elif target is not None and str(target).strip():
                    pending_refs.append((row_id, str(target), field, entity_type))

            for field in ("source", "target"):
                target = raw_row.get(field)
                if isinstance(target, str) and target.startswith(
                    ("rom:", "obj:", "call:", "ev:", "calcon:", "calinst:", "conv:", "caledge:", "calevent:", "calrec:")
                ):
                    pending_refs.append((row_id, target, field, "referenced_entity"))

        source_summaries.append({
            "source_id": source["source_id"],
            "source_path": source["source_path"],
            "source_hash": source["source_hash"],
            "expected_hash": source["expected_hash"],
            "expected_git_blob_sha1": source["expected_git_blob_sha1"],
            "observed_git_blob_sha1": source["observed_git_blob_sha1"],
            "availability_state": "available",
            "reason": source["reason"],
            "declared_record_count": source["declared_record_count"],
            "record_count": source_count,
        })

    # Resolve references only against identities actually present in this snapshot.
    for row_id, target, field, entity_type in pending_refs:
        resolved = target in entity_ids
        edge = {
            "edge_id": "edge:" + sha256_json([row_id, target, field, "references"]),
            "source": row_id,
            "target": target,
            "relationship_type": "references",
            "reference_field": field,
            "target_type": entity_type,
            "status": "resolved" if resolved else "unmatched",
        }
        edges.append(edge)
        if not resolved:
            unmatched.append({
                "source_record": row_id,
                "reference_field": field,
                "target_id": target,
                "target_type": entity_type,
                "reason": "referenced_identity_not_present_in_pilot_sources",
            })

    nodes.sort(key=lambda n: (n["node_id"], n["node_type"], canonical_json(n)))
    edges.sort(key=lambda e: (e["source"], e["target"], e["relationship_type"], e["edge_id"]))
    unmatched.sort(key=lambda u: (u["source_record"], u["reference_field"], u["target_id"]))

    core = {
        "schema": GRAPH_SCHEMA,
        "source_summaries": source_summaries,
        "nodes": nodes,
        "edges": edges,
        "unmatched_references": unmatched,
    }
    return {
        **core,
        "manifest": {
            "schema": GRAPH_SCHEMA,
            "source_count": len(source_summaries),
            "available_source_count": sum(s["availability_state"] == "available" for s in source_summaries),
            "unavailable_source_count": sum(s["availability_state"] == "unavailable" for s in source_summaries),
            "source_record_count": sum(s["record_count"] for s in source_summaries),
            "node_count": len(nodes),
            "edge_count": len(edges),
            "unmatched_reference_count": len(unmatched),
            "resolved_reference_count": sum(
                edge["relationship_type"] == "references" and edge["status"] == "resolved"
                for edge in edges
            ),
            "duplicate_source_rows_preserved": True,
            "unavailable_sources_preserved": True,
            "deterministic_id": sha256_json(core),
        },
    }


def write_graph_snapshot(snapshot: Mapping[str, Any], output_dir: str | Path) -> dict[str, Any]:
    """Write deterministic JSONL graph members and a hash-pinned JSON manifest."""
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    members = {
        "nodes.jsonl": snapshot.get("nodes", []),
        "edges.jsonl": snapshot.get("edges", []),
        "unmatched_references.jsonl": snapshot.get("unmatched_references", []),
    }
    output_hashes: dict[str, dict[str, Any]] = {}
    for name, records in members.items():
        payload = "".join(canonical_json(record) + "\n" for record in records).encode("utf-8")
        digest = hashlib.sha256(payload).hexdigest()
        destination = output / name
        fd, temporary = tempfile.mkstemp(prefix="." + name + ".", suffix=".tmp", dir=str(output))
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, destination)
        except Exception:
            try:
                os.unlink(temporary)
            except OSError:
                pass
            raise
        output_hashes[name] = {"path": name, "bytes": len(payload), "sha256": digest, "records": len(records)}

    manifest = dict(snapshot.get("manifest") or {})
    manifest["outputs"] = output_hashes
    manifest_payload = json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    destination = output / "manifest.json"
    fd, temporary = tempfile.mkstemp(prefix=".manifest.", suffix=".tmp", dir=str(output))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(manifest_payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, destination)
    except Exception:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise
    return manifest


__all__ = ["GRAPH_SCHEMA", "canonical_json", "sha256_json", "build_graph_snapshot", "write_graph_snapshot"]

