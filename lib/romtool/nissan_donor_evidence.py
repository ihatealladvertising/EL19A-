"""Pinned, source-stratified donor evidence support for Nissan SH705x research."""
from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Optional

MR20_COHORT_PATH = Path("EVIDENCE/NISSAN_ROM_FAMILY_INDEX/MR20_STRUCTURAL_REFERENCE_COHORT_2026-12-21.json")
MR20_COHORT_GIT_BLOB_SHA1 = "5904bbed5ed94f55053095f61743eb41be524c57"
FIVE_A2L_MANIFEST_PATH = Path("EVIDENCE/V4Y713_DONOR_INGEST/five_a2l_donor_manifest_v1.json")
FIVE_A2L_MANIFEST_GIT_BLOB_SHA1 = "770757422aa2d19fa0992c275298e85c2a363d4d"
M4R_DIR = Path("EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP")
M4R_RELATIONAL_MANIFEST = M4R_DIR / "m4r_relational_a2l_manifest_v1.json"
M4R_RELATIONAL_MANIFEST_GIT_BLOB_SHA1 = "adfd521818daf270575c8bc626427e67443ae802"
M4R_AXIS_MANIFEST = M4R_DIR / "m4r_axis_catalogue_manifest_v1.json"
M4R_AXIS_MANIFEST_GIT_BLOB_SHA1 = "756a172447d6f3f79cd0afb41610c0f653c7e334"
M4R_CROSSWALK_MANIFEST = M4R_DIR / "el19a_m4r_axis_crosswalk_manifest_v1.json"
M4R_CROSSWALK_MANIFEST_GIT_BLOB_SHA1 = "bfbe669fb5d17557014c60f2c4ed9e1f1758b162"
M4R_GRAPH_PATH = Path("EVIDENCE/EMS3110_M4R_CALIBRATION_SIGNAL_GRAPH_V1.tsv")
M4R_GRAPH_GIT_BLOB_SHA1 = "db996b9dd32dfab051c283f7837e87622ddba8da"
M4R_GRAPH_BYTE_LENGTH = 11_354_021
M4R_GRAPH_EDGE_COUNT = 35_950
M4R_FUNCTION_DEF_EDGE_COUNT = 12_979
M4R_FUNCTION_REF_EDGE_COUNT = 8
M4R_SOURCE_ID_TO_KEY = {
    "m4r_ems3110_rd9a": "M4R-746",
    "m4r_ems3110_rd96": "M4R-712",
}
# The relational inventory and KB importer use different containers for M4R-712.
# Keep this distinction explicit; matching A2L declarations does not imply
# calibration-container equivalence.
M4R_KB_LOADER_CALIBRATION_PATHS = {
    "M4R-746": Path("EVIDENCE/renault new/m4r/D9A0201653_DOSMOT.S19"),
    "M4R-712": Path("EVIDENCE/renault new/m4r/m4r_2/D96C002553_B_ED_2.S19"),
}


def _default_root() -> Path:
    return Path(__file__).resolve().parents[2]


def git_blob_sha1(path: Path) -> str:
    size = path.stat().st_size
    digest = hashlib.sha1()
    digest.update(b"blob " + str(size).encode("ascii") + b"\0")
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _pinned_json(root: Path, relative: Path, expected_blob_sha1: str) -> tuple[Optional[dict], dict]:
    path = root / relative
    info = {
        "path": relative.as_posix(), "status": "MISSING",
        "expected_git_blob_sha1": expected_blob_sha1, "git_blob_sha1": None,
    }
    if not path.is_file():
        return None, info
    actual = git_blob_sha1(path)
    info["git_blob_sha1"] = actual
    if actual != expected_blob_sha1:
        info["status"] = "PIN_MISMATCH"
        return None, info
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        info["status"] = "INVALID_JSON"
        info["error"] = str(exc)
        return None, info
    info["status"] = "VERIFIED"
    info["schema"] = document.get("schema")
    return document, info


def _verify_output(root: Path, directory: Path, item: dict) -> dict:
    relative_name = str(item.get("path") or "")
    path = root / directory / relative_name if relative_name else None
    info = {
        "path": (directory / relative_name).as_posix() if relative_name else None,
        "status": "MISSING", "expected_sha256": item.get("sha256"),
        "expected_bytes": item.get("bytes"), "actual_sha256": None, "actual_bytes": None,
    }
    if path is None or not path.is_file():
        return info
    info["actual_bytes"] = path.stat().st_size
    info["actual_sha256"] = _sha256_file(path)
    info["status"] = (
        "VERIFIED"
        if info["actual_sha256"] == info["expected_sha256"]
        and (info["expected_bytes"] is None or info["actual_bytes"] == int(info["expected_bytes"]))
        else "OUTPUT_PIN_MISMATCH"
    )
    return info


def load_m4r_function_graph_index(
    repo_root: Optional[Path | str] = None,
    *,
    verify_pin: bool = True,
) -> dict:
    """Load exact source-key/symbol function links from the persisted EMS3110 A2L graph."""
    root = Path(repo_root) if repo_root is not None else _default_root()
    path = root / M4R_GRAPH_PATH
    summary = {
        "path": M4R_GRAPH_PATH.as_posix(),
        "expected_git_blob_sha1": M4R_GRAPH_GIT_BLOB_SHA1,
        "git_blob_sha1": None, "byte_length": None, "edge_count": 0,
        "function_definition_edge_count": 0, "function_reference_edge_count": 0,
        "characteristics_with_function_edges": 0, "source_edge_counts": {},
        "source_pairing_relation_count": 0,
    }
    if not path.is_file():
        return {"status": "MISSING", "by_source_symbol": {}, "summary": summary}
    summary["byte_length"] = path.stat().st_size
    actual_blob = git_blob_sha1(path)
    summary["git_blob_sha1"] = actual_blob
    if verify_pin and (
        actual_blob != M4R_GRAPH_GIT_BLOB_SHA1
        or path.stat().st_size != M4R_GRAPH_BYTE_LENGTH
    ):
        return {"status": "PIN_MISMATCH", "by_source_symbol": {}, "summary": summary}

    required = {
        "source_key", "from_node", "relation", "to_node", "symbol_id",
        "source_record_type", "evidence_class", "is_target_proof",
        "semantic_equivalence_asserted", "source_a2l", "note",
    }
    by_source_symbol = defaultdict(list)
    relation_counts, source_edge_counts, function_counts = Counter(), Counter(), Counter()
    seen_characteristics = set()
    invalid_flag_rows = malformed_rows = row_count = 0

    try:
        with path.open("r", encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream, delimiter="\t")
            if reader.fieldnames is None or not required.issubset(set(reader.fieldnames)):
                return {"status": "INVALID_HEADER", "by_source_symbol": {}, "summary": summary}
            for row in reader:
                row_count += 1
                source_key = str(row.get("source_key") or "")
                relation = str(row.get("relation") or "")
                relation_counts[relation] += 1
                source_edge_counts[source_key] += 1
                if str(row.get("is_target_proof") or "").strip().lower() != "false":
                    invalid_flag_rows += 1
                    continue
                if str(row.get("semantic_equivalence_asserted") or "").strip().lower() != "false":
                    invalid_flag_rows += 1
                    continue
                if relation == "CORRELATED_VARIANT_PAIR":
                    summary["source_pairing_relation_count"] += 1
                if relation not in {"FUNCTION_DEF_CHARACTERISTIC", "FUNCTION_REF_CHARACTERISTIC"}:
                    continue
                if source_key not in {"M4R-712", "M4R-746"}:
                    malformed_rows += 1
                    continue
                target_node = str(row.get("to_node") or "")
                function_node = str(row.get("from_node") or "")
                symbol = target_node.rsplit(":", 1)[-1]
                function_name = function_node.split(":FUNCTION:", 1)[-1] if ":FUNCTION:" in function_node else ""
                if not symbol or not function_name or function_name == function_node:
                    malformed_rows += 1
                    continue
                by_source_symbol[(source_key, symbol)].append({
                    "source_key": source_key, "characteristic_symbol": symbol,
                    "function_name": function_name, "relation": relation,
                    "function_node": function_node, "characteristic_node": target_node,
                    "symbol_id": str(row.get("symbol_id") or ""),
                    "source_a2l": str(row.get("source_a2l") or ""),
                    "source_record_type": str(row.get("source_record_type") or ""),
                    "evidence_class": str(row.get("evidence_class") or ""),
                    "note": str(row.get("note") or ""),
                    "is_target_proof": False, "semantic_equivalence_asserted": False,
                })
                seen_characteristics.add((source_key, symbol))
                function_counts[source_key] += 1
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        summary["error"] = str(exc)
        return {"status": "READ_ERROR", "by_source_symbol": {}, "summary": summary}

    summary.update({
        "edge_count": row_count,
        "function_definition_edge_count": relation_counts["FUNCTION_DEF_CHARACTERISTIC"],
        "function_reference_edge_count": relation_counts["FUNCTION_REF_CHARACTERISTIC"],
        "function_out_measurement_edge_count": relation_counts["FUNCTION_OUT_MEASUREMENT"],
        "characteristic_axis_edge_count": relation_counts["CHARACTERISTIC_HAS_AXIS"],
        "axis_input_measurement_edge_count": relation_counts["AXIS_INPUT_MEASUREMENT"],
        "characteristics_with_function_edges": len(seen_characteristics),
        "function_edge_counts_by_source": dict(sorted(function_counts.items())),
        "source_edge_counts": dict(sorted(source_edge_counts.items())),
        "invalid_flag_row_count": invalid_flag_rows,
        "malformed_function_edge_count": malformed_rows,
    })
    expected_counts_ok = (
        not verify_pin or (
            row_count == M4R_GRAPH_EDGE_COUNT
            and relation_counts["FUNCTION_DEF_CHARACTERISTIC"] == M4R_FUNCTION_DEF_EDGE_COUNT
            and relation_counts["FUNCTION_REF_CHARACTERISTIC"] == M4R_FUNCTION_REF_EDGE_COUNT
        )
    )
    valid = invalid_flag_rows == 0 and malformed_rows == 0 and expected_counts_ok
    return {
        "status": "VERIFIED" if valid else "GRAPH_CONTENT_VALIDATION_FAILED",
        "by_source_symbol": dict(by_source_symbol) if valid else {},
        "summary": summary,
    }


def build_donor_source_registry(
    repo_root: Optional[Path | str] = None,
    *,
    m4r_function_context: Optional[dict] = None,
) -> dict:
    """Build compact source coverage while keeping CPU/application strata separate."""
    root = Path(repo_root) if repo_root is not None else _default_root()
    mr20_doc, mr20_pin = _pinned_json(root, MR20_COHORT_PATH, MR20_COHORT_GIT_BLOB_SHA1)
    five_doc, five_pin = _pinned_json(root, FIVE_A2L_MANIFEST_PATH, FIVE_A2L_MANIFEST_GIT_BLOB_SHA1)
    relational_doc, relational_pin = _pinned_json(root, M4R_RELATIONAL_MANIFEST, M4R_RELATIONAL_MANIFEST_GIT_BLOB_SHA1)
    axis_doc, axis_pin = _pinned_json(root, M4R_AXIS_MANIFEST, M4R_AXIS_MANIFEST_GIT_BLOB_SHA1)
    crosswalk_doc, crosswalk_pin = _pinned_json(root, M4R_CROSSWALK_MANIFEST, M4R_CROSSWALK_MANIFEST_GIT_BLOB_SHA1)

    cohort_rows = list((mr20_doc or {}).get("cohort") or [])
    mr20_included = [{
        "rom_id": row.get("rom_id"), "fid": row.get("fid"),
        "processor_profile": row.get("processor_profile"),
        "decoded_rom_sha256": row.get("decoded_rom_sha256"),
    } for row in cohort_rows if str(row.get("disposition") or "").lower() == "included"]
    mr20_sensitivity = [{
        "rom_id": row.get("rom_id"), "fid": row.get("fid"),
        "processor_profile": row.get("processor_profile"),
        "decoded_rom_sha256": row.get("decoded_rom_sha256"),
        "disposition": "sensitivity_only_excluded_from_primary_prevalence",
    } for row in cohort_rows if str(row.get("disposition") or "").lower() == "sensitivity_only"]
    if mr20_pin["status"] != "VERIFIED":
        mr20_status = mr20_pin["status"]
    elif len(mr20_included) != 7 or len(mr20_sensitivity) != 0 or len(cohort_rows) != 7:
        mr20_status = "COHORT_POPULATION_MISMATCH"
    else:
        mr20_status = "VERIFIED"

    relational_outputs = {}
    output_doc = (relational_doc or {}).get("outputs") or {}
    for filename in (
        "M4R_AXIS_CATALOGUE_V1.md",
        "m4r_relational_a2l_v1.jsonl.gz",
        "m4r_el19a_target_join_v1.tsv.gz",
        "m4r_axis_catalogue_v1.tsv.gz",
        "m4r_axis_catalogue_manifest_v1.json",
    ):
        item = output_doc.get(filename)
        if isinstance(item, dict):
            expected_output = {"path": filename, **item}
        elif isinstance(item, str):
            # Relational manifest v1 stores output SHA-256 pins as strings.
            expected_output = {"path": filename, "sha256": item}
        else:
            expected_output = None
        relational_outputs[filename] = (
            _verify_output(root, M4R_DIR, expected_output)
            if expected_output is not None
            else {"path": (M4R_DIR / filename).as_posix(), "status": "UNPINNED"}
        )
    axis_output = (axis_doc or {}).get("output") or {}
    axis_output_check = _verify_output(root, M4R_DIR, axis_output) if axis_output else {"status": "MISSING_AXIS_OUTPUT_PIN"}
    crosswalk_output = (crosswalk_doc or {}).get("output") or {}
    crosswalk_output_check = _verify_output(root, M4R_DIR, crosswalk_output) if crosswalk_output else {"status": "MISSING_CROSSWALK_OUTPUT_PIN"}
    crosswalk_markdown_check = _verify_output(root, M4R_DIR, {
        "path": (crosswalk_output or {}).get("markdown_path"),
        "bytes": (crosswalk_output or {}).get("markdown_bytes"),
        "sha256": (crosswalk_output or {}).get("markdown_sha256"),
    }) if (crosswalk_output or {}).get("markdown_path") else {"status": "MISSING_CROSSWALK_MARKDOWN_PIN"}

    relational_sources = list((relational_doc or {}).get("source_files") or [])
    source_input_checks = {}
    kb_loader_calibration_checks = {}
    for source in relational_sources:
        source_key = str(source.get("source_key") or "")
        a2l_path = str(source.get("a2l_path") or "")
        calibration_path = str(source.get("calibration_path") or "")
        a2l_check = _verify_output(root, Path("."), {
            "path": a2l_path, "sha256": source.get("a2l_sha256")
        }) if a2l_path else {"status": "MISSING_A2L_SOURCE_PIN"}
        calibration_check = _verify_output(root, Path("."), {
            "path": calibration_path, "sha256": source.get("calibration_container_sha256")
        }) if calibration_path else {"status": "MISSING_CALIBRATION_CONTAINER_PIN"}
        source_input_checks[source_key] = {
            "a2l_source": a2l_check,
            "relational_calibration_container": calibration_check,
            "relational_calibration_path": calibration_path,
            "relational_decoded_calibration_sha256": source.get("decoded_calibration_sha256"),
        }
        kb_path = M4R_KB_LOADER_CALIBRATION_PATHS.get(source_key)
        if kb_path:
            kb_file = root / kb_path
            kb_loader_check = {
                "path": kb_path.as_posix(),
                "status": "MISSING",
                "actual_sha256": None,
                "actual_bytes": None,
                "git_blob_sha1": None,
            }
            if kb_file.is_file():
                kb_loader_check.update({
                    "status": "PRESENT_UNPINNED",
                    "actual_sha256": _sha256_file(kb_file),
                    "actual_bytes": kb_file.stat().st_size,
                    "git_blob_sha1": git_blob_sha1(kb_file),
                })
            kb_loader_calibration_checks[source_key] = {
                "kb_loader_calibration": kb_loader_check,
                "relational_calibration_path": calibration_path,
                "same_container_path": kb_path.as_posix() == calibration_path,
                "calibration_container_equivalence_asserted": False,
                "status": (
                    "KB_LOADER_CALIBRATION_MISSING"
                    if not kb_file.is_file()
                    else "SAME_PINNED_CONTAINER"
                    if kb_path.as_posix() == calibration_path and calibration_check.get("status") == "VERIFIED"
                    else "DIFFERENT_CALIBRATION_CONTAINER_UNRESOLVED"
                    if kb_path.as_posix() != calibration_path
                    else "UNPINNED_OR_MISSING"
                ),
            }
    source_key_set_ok = {str(row.get("source_key") or "") for row in relational_sources} == {"M4R-746", "M4R-712"}
    source_inputs_verified = (
        source_key_set_ok and len(source_input_checks) == 2
        and all(
            item["a2l_source"].get("status") == "VERIFIED"
            and item["relational_calibration_container"].get("status") == "VERIFIED"
            for item in source_input_checks.values()
        )
    )
    m4r_outputs_verified = all(
        row.get("status") == "VERIFIED"
        for row in list(relational_outputs.values())
        + [axis_output_check, crosswalk_output_check, crosswalk_markdown_check]
    ) and source_inputs_verified
    m4r_manifest_status = (
        "VERIFIED"
        if all(row.get("status") == "VERIFIED" for row in (relational_pin, axis_pin, crosswalk_pin))
        and m4r_outputs_verified else "PARTIAL"
    )

    five_sources = list((five_doc or {}).get("sources") or [])
    nissan_sources = [{
        "source_key": source.get("source_key"),
        "family_role": source.get("family_role"),
        "compatibility_partition": source.get("compatibility_partition"),
        "sh705x_compatible": source.get("sh705x_compatible"),
        "independence_group": source.get("independence_group"),
        "identity_sha256": (source.get("identity") or {}).get("sha256"),
        "processor_identity": (source.get("identity") or {}).get("processor_identity"),
    } for source in five_sources]
    five_source_keys = {str(source.get("source_key") or "") for source in five_sources}
    expected_five_source_keys = {"M4R-746", "M4R-712", "JUKE-RFCC", "V6-RFCC", "V4Y713-FCC"}
    if five_pin["status"] != "VERIFIED":
        five_status = five_pin["status"]
    elif (
        int((five_doc or {}).get("logical_source_count") or 0) != 5
        or len(five_sources) != 5
        or five_source_keys != expected_five_source_keys
    ):
        five_status = "A2L_SOURCE_POPULATION_MISMATCH"
    else:
        five_status = "VERIFIED"
    graph = m4r_function_context or {"status": "NOT_SUPPLIED", "graph": {}}
    graph_status = str(graph.get("status") or "NOT_SUPPLIED")
    graph_summary = graph.get("graph") or {}
    rel_counts = (relational_doc or {}).get("counts") or {}
    cross_counts = (crosswalk_doc or {}).get("comparison") or {}
    m4r_sources = [row for row in nissan_sources if row.get("source_key") in {"M4R-746", "M4R-712"}]
    m4r = {
        "status": "VERIFIED" if m4r_manifest_status == "VERIFIED" and graph_status == "VERIFIED" and len(m4r_sources) == 2 else "PARTIAL",
        "compatibility_partition": "CROSS_ARCH_DONOR", "processor_profile": "EMS3110",
        "sh705x_compatible": False, "architecture_transfer_allowed": False,
        "semantic_hypotheses_usable": True, "is_target_proof": False,
        "semantic_equivalence_asserted": False,
        "source_count": len(m4r_sources),
        "source_keys": [row.get("source_key") for row in m4r_sources],
        "sources": m4r_sources,
        "independence_group": "M4R-RD8-RELATED-VARIANTS",
        "independence_rule": "M4R-746 and M4R-712 are related variants, not independent corroborating votes.",
        "counts": {
            "relational_records": rel_counts.get("relational_records", 0),
            "characteristics": rel_counts.get("characteristics", 0),
            "measurements": rel_counts.get("measurements", 0),
            "axis_pts": rel_counts.get("axis_pts", 0),
            "characteristic_axis_reference_edges": rel_counts.get("axis_catalogue_characteristic_reference_edges", 0),
            "functions": sum(
                int(source.get("functions") or 0)
                for source in (relational_doc or {}).get("source_files") or []
            ),
        },
        "target_join": {
            "rows": rel_counts.get("target_join_rows", 0),
            "target_addresses_joined": rel_counts.get("target_addresses_joined", 0),
            "target_candidate_records": rel_counts.get("target_candidate_records", 0),
            "status": "RELATIONAL_CANDIDATE_JOIN_ONLY_NOT_TARGET_SEMANTIC_PROOF",
        },
        "axis_crosswalk": {
            "pair_rows": cross_counts.get("pair_rows", 0),
            "target_axes": cross_counts.get("distinct_axis_addresses_in_query_register", 0),
            "target_axes_with_reader_context": cross_counts.get("target_axes_linked_to_reader_register", 0),
            "exact_raw_vector_compatible_pairs": (cross_counts.get("classification_counts") or {}).get("EXACT_RAW_VECTOR_COMPATIBLE_REPRESENTATION", 0),
            "status": "SOURCE_SCOPED_STRUCTURAL_CROSSWALK_ONLY",
        },
        "function_graph": {
            "status": graph_status,
            "edge_count": graph_summary.get("edge_count", 0),
            "function_definition_edge_count": graph_summary.get("function_definition_edge_count", 0),
            "function_reference_edge_count": graph_summary.get("function_reference_edge_count", 0),
            "function_out_measurement_edge_count": graph_summary.get("function_out_measurement_edge_count", 0),
            "characteristic_axis_edge_count": graph_summary.get("characteristic_axis_edge_count", 0),
            "characteristics_with_function_edges": graph_summary.get("characteristics_with_function_edges", 0),
            "git_blob_sha1": graph_summary.get("git_blob_sha1"),
            "path": graph_summary.get("path", M4R_GRAPH_PATH.as_posix()),
            "interpretation": "A2L source-declaration relationships only; not an EMS3110 runtime call graph or EL19A target proof.",
        },
        "manifest_status": m4r_manifest_status,
        "source_input_pins": source_input_checks,
        "source_inputs_verified": source_inputs_verified,
        "kb_loader_calibration_inputs": kb_loader_calibration_checks,
        "kb_loader_inputs_present": (
            len(kb_loader_calibration_checks) == 2
            and all(
                (item.get("kb_loader_calibration") or {}).get("status") == "PRESENT_UNPINNED"
                for item in kb_loader_calibration_checks.values()
            )
        ),
        "output_pins": relational_outputs,
        "axis_output_pin": axis_output_check,
        "crosswalk_output_pin": crosswalk_output_check,
        "crosswalk_markdown_output_pin": crosswalk_markdown_check,
    }
    mr20 = {
        "status": mr20_status, "processor_profile": "SH705828N",
        "comparison_policy": "cross_generation_structural_only_against_SH705822N; not_same_processor_compatibility_or_semantic_equivalence",
        "included_reference_count": len(mr20_included),
        "sensitivity_only_reference_count": len(mr20_sensitivity),
        "included_references": mr20_included,
        "sensitivity_only_references": mr20_sensitivity,
        "manifest_pin": mr20_pin, "primary_prevalence_uses_included_only": True,
    }
    nissan_family = {
        "status": five_status,
        "logical_source_count": int((five_doc or {}).get("logical_source_count") or 0),
        "sources": nissan_sources,
        "compatibility_rules": list((five_doc or {}).get("compatibility_rules") or []),
        "sources_remain_partitioned": True,
    }
    all_verified = (
        mr20_status == "VERIFIED" and m4r_manifest_status == "VERIFIED"
        and m4r.get("status") == "VERIFIED" and five_status == "VERIFIED"
    )
    return {
        "schema": "nissan-donor-source-coverage-v1",
        "status": "VERIFIED" if all_verified else "PARTIAL",
        "mr20_structural_reference": mr20,
        "m4r_ems3110_relational": m4r,
        "nissan_five_a2l_strata": nissan_family,
        "manifest_pins": {
            "mr20_cohort": mr20_pin, "five_a2l_donor_corpus": five_pin,
            "m4r_relational_export": relational_pin, "m4r_axis_catalogue": axis_pin,
            "m4r_el19a_axis_crosswalk": crosswalk_pin,
        },
        "evidence_boundary": {
            "donor_rows_are_target_proof": False,
            "semantic_equivalence_asserted": False,
            "donor_units_or_scalings_promoted": False,
            "donor_address_join_performed": False,
            "mr20_and_m4r_denominators_combined": False,
            "correlated_variants_counted_as_independent": False,
            "excluded_mr20_sensitivity_source_counted_in_primary_prevalence": False,
        },
    }
