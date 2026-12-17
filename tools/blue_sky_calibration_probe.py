#!/usr/bin/env python3
"""Run the Blue-Sky Calibration 1.0 EM43A evaluation probe.

The expected-positive manifest is built from the UpRev source/mirror crosswalk
and is passed only to the post-discovery trace writer. Candidate expansion starts
exclusively from the normal scanner catalogue. An optional direct-reader catalogue
is attached to the trace as a separate address-space inventory and is never
converted into file-offset candidates.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
for item in (str(ROOT), str(TOOLS)):
    if item not in sys.path:
        sys.path.insert(0, item)

from lib.romtool.blue_sky import (  # noqa: E402
    EM43A_UPREV_TARGET_FID,
    EM43A_UPREV_TARGET_ROM_SHA256,
    build_em43a_uprev_calibration_anchors,
    write_blue_sky_bundle,
)
from sh705x_rom_loader import load_any_rom, parse_nissan_metadata  # noqa: E402
from auto_define_scan import resolve_scan_alias_map  # noqa: E402
from sh7058_cross_rom_scanner import discover_helpers  # noqa: E402
from lib.romtool.processors.sh705x_direct import discover_direct_rom_reads  # noqa: E402


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read JSON input {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"JSON input must be an object: {path}")
    return value


def _empty_kb() -> dict[str, Any]:
    return {
        "schema": "nissan-sh705x-kb-v1",
        "version": "calibration-probe-empty",
        "tables": [],
        "axis_vectors": {},
        "exemplar_functions": [],
        "exemplar_source_profiles": [],
    }



def _calibration_address(value: Any):
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    if isinstance(value, str):
        try:
            return int(value, 16) if value.lower().startswith("0x") else int(value)
        except ValueError:
            return None
    return None


def _direct_reader_anchor_evidence(catalogue: dict, anchors: list[dict]) -> dict:
    """Join reader events to expected extents only after the reader scan has finished."""
    candidates = list(
        catalogue.get("direct_reader_candidates")
        or catalogue.get("candidates")
        or []
    )
    observations = list(
        catalogue.get("direct_reader_observations")
        or catalogue.get("observations")
        or []
    )
    rows = []
    for anchor in anchors:
        address = _calibration_address(anchor.get("target_file_offset"))
        size = _calibration_address(anchor.get("byte_length"))
        if address is None or size is None or size <= 0:
            continue
        end = address + size
        base_hits = [
            row for row in candidates
            if str(row.get("address_space") or "") == "file_offset"
            and _calibration_address(row.get("object_base")) == address
        ]
        read_hits = []
        for row in observations:
            if str(row.get("address_space") or "") != "file_offset":
                continue
            ea = _calibration_address(row.get("effective_ea"))
            width = _calibration_address(row.get("element_width_bytes")) or 1
            if ea is not None and ea < end and address < ea + width:
                read_hits.append(row)
        unjoined_numeric = []
        for row in candidates + observations:
            if str(row.get("address_space") or "") == "file_offset":
                continue
            base = _calibration_address(row.get("object_base"))
            ea = _calibration_address(row.get("effective_ea"))
            width = _calibration_address(row.get("element_width_bytes")) or 1
            if base == address or (ea is not None and ea < end and address < ea + width):
                unjoined_numeric.append(row)
        rows.append({
            "anchor_id": str(anchor.get("placement_kind") or "expected").upper() + "-" + f"{address:06X}",
            "placement_kind": anchor.get("placement_kind"),
            "anchor_address": f"0x{address:06X}",
            "anchor_extent": [f"0x{address:06X}", f"0x{end:06X}"],
            "mapped_file_offset_candidate_base_hits": len(base_hits),
            "mapped_file_offset_read_overlap_hits": len(read_hits),
            "mapped_reader_pcs": sorted({
                _calibration_address(row.get("reader_pc"))
                for row in base_hits + read_hits
                if _calibration_address(row.get("reader_pc")) is not None
            }),
            "mapped_alias_ids": sorted({
                str(row.get("ram_alias_id") or alias_id)
                for row in base_hits + read_hits
                for alias_id in (row.get("ram_alias_ids") or [row.get("ram_alias_id")])
                if alias_id
            }),
            "unjoined_numeric_coincidences": len(unjoined_numeric),
            "read_events_are_not_extent_proof": True,
        })
    return {
        "anchor_placement_count": len(rows),
        "exact_base_anchor_count": sum(row["mapped_file_offset_candidate_base_hits"] > 0 for row in rows),
        "read_overlap_anchor_count": sum(row["mapped_file_offset_read_overlap_hits"] > 0 for row in rows),
        "any_mapped_reader_evidence_anchor_count": sum(
            row["mapped_file_offset_candidate_base_hits"] > 0 or row["mapped_file_offset_read_overlap_hits"] > 0
            for row in rows
        ),
        "unjoined_numeric_coincidence_count": sum(row["unjoined_numeric_coincidences"] for row in rows),
        "anchors": rows,
        "candidate_extent_or_geometry_inferred": False,
        "semantic_equivalence_asserted": False,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, help="Decoded EM43A ROMData image")
    parser.add_argument("--catalogue", required=True, help="Normal scanner catalogue JSON")
    parser.add_argument("--run-manifest", required=True, help="Run manifest for the scanner catalogue")
    parser.add_argument("--out-dir", required=True, help="New output directory")
    parser.add_argument(
        "--experiment-id",
        default="TC1-EM43A-CFG-ALIAS-BASE-001",
        help="Unique append-only calibration intervention identifier",
    )
    parser.add_argument("--alias-map", help="Optional target-local alias map used by the scanner run")
    parser.add_argument(
        "--direct-reader-catalogue",
        help="Optional direct-reader catalogue; records retain their actual address-space domain.",
    )
    parser.add_argument(
        "--direct-reader-control-catalogue",
        help="Optional same-revision broad direct-reader catalogue without alias mapping, for post-scan comparison only.",
    )
    parser.add_argument(
        "--compute-direct-reader-control",
        action="store_true",
        help="Create one unaliased direct-reader control from the same ROM/helper inventory and explicit code/data bounds.",
    )
    parser.add_argument("--direct-reader-code-start", type=lambda value: int(value, 0))
    parser.add_argument("--direct-reader-data-low", type=lambda value: int(value, 0))
    parser.add_argument("--direct-reader-data-high", type=lambda value: int(value, 0))
    parser.add_argument("--min-duplicate-bytes", type=int, default=16)
    parser.add_argument("--min-distinct-byte-values", type=int, default=2)
    parser.add_argument("--short-extent-max-bytes", type=int, default=64)
    parser.add_argument(
        "--short-extent-min-distinct-values",
        type=int,
        default=4,
        help="Set to 0 to reproduce V1 without the short low-diversity suppression.",
    )
    parser.add_argument("--max-duplicates-per-pattern", type=int, default=128)
    parser.add_argument("--disable-payload-duplicates", action="store_true")
    parser.add_argument(
        "--enable-direct-reader-candidate-discovery",
        action="store_true",
        help="Form raw Blue-Sky scalar and minimum-span candidates from explicit alias-mapped direct-reader evidence.",
    )
    parser.add_argument("--direct-reader-min-scalar-sites", type=int, default=1)
    parser.add_argument("--direct-reader-min-scalar-observations", type=int, default=2)
    parser.add_argument("--direct-reader-min-vector-sites", type=int, default=2)
    parser.add_argument("--direct-reader-min-vector-offsets", type=int, default=4)
    parser.add_argument("--direct-reader-max-vector-span-bytes", type=int, default=256)
    parser.add_argument("--enable-reader-minimum-span-candidates", action="store_true")
    parser.add_argument("--enable-reader-scalar-occurrence-candidates", action="store_true")
    parser.add_argument("--reader-sample-max-occurrences", type=int, default=128)
    parser.add_argument("--reader-index-window-report")
    parser.add_argument("--enable-reader-index-window-candidates", action="store_true")
    parser.add_argument("--enable-reader-index-prefix-cluster-candidates", action="store_true")
    parser.add_argument("--reader-index-prefix-max-clusters", type=int, default=128)
    parser.add_argument("--reader-index-prefix-min-cluster-starts", type=int, default=1)
    parser.add_argument(
        "--reader-index-prefix-suppress-contained-by-helper-spans",
        "--reader-index-prefix-suppress-contained-by-existing-spans",
        dest="reader_index_prefix_suppress_contained_by_helper_spans",
        action="store_true",
        help="Suppress only four-byte prefix windows fully contained in an existing helper candidate span in explicit file_offset space",
    )
    parser.add_argument(
        "--reader-index-prefix-suppress-contained-by-payload-duplicate-spans",
        dest="reader_index_prefix_suppress_contained_by_payload_duplicate_spans",
        action="store_true",
        help="Independent control: suppress only four-byte prefix windows fully contained in exact payload-duplicate spans in explicit file_offset space",
    )
    args = parser.parse_args(argv)
    if args.reader_index_prefix_suppress_contained_by_helper_spans and args.reader_index_prefix_suppress_contained_by_payload_duplicate_spans:
        raise ValueError("helper-span and payload-duplicate containment controls must be run independently")

    rom_path = Path(args.rom)
    catalogue_path = Path(args.catalogue)
    manifest_path = Path(args.run_manifest)
    out_dir = Path(args.out_dir)
    index_window_report = _read_json(Path(args.reader_index_window_report)) if args.reader_index_window_report else None
    index_window_enabled = (
        args.enable_reader_index_window_candidates
        or args.enable_reader_index_prefix_cluster_candidates
    )
    if index_window_enabled and index_window_report is None:
        raise ValueError("reader-index-window candidates require --reader-index-window-report")
    rom = load_any_rom(rom_path)
    decoded_sha = _sha256(rom)
    if decoded_sha != EM43A_UPREV_TARGET_ROM_SHA256:
        raise ValueError(
            "calibration probe requires the pinned EM43A decoded image; "
            f"got {decoded_sha}"
        )
    metadata = parse_nissan_metadata(rom)
    fid = str(metadata.get("fid") or "")
    if fid != EM43A_UPREV_TARGET_FID:
        raise ValueError(f"calibration probe expected FID {EM43A_UPREV_TARGET_FID}; got {fid!r}")

    catalogue = _read_json(catalogue_path)
    run_manifest = _read_json(manifest_path)
    target = run_manifest.get("target") or {}
    if str(target.get("decoded_rom_sha256") or "").lower() != decoded_sha:
        raise ValueError("scanner run manifest target SHA does not match decoded ROM")
    if run_manifest.get("run_status") != "success":
        raise ValueError("scanner run manifest must report run_status=success")
    if str((catalogue.get("manifest") or {}).get("input", {}).get("decoded_rom_sha256") or "").lower() != decoded_sha:
        raise ValueError("scanner catalogue target SHA does not match decoded ROM")

    direct_reader_counts = {"candidate_count": 0, "observation_count": 0}
    direct_reader_control = None
    direct_reader_control_path = None
    if args.direct_reader_catalogue:
        direct_path = Path(args.direct_reader_catalogue)
        direct_doc = _read_json(direct_path)
        direct_candidates = list(direct_doc.get("direct_reader_candidates") or [])
        direct_observations = list(direct_doc.get("direct_reader_observations") or [])
        catalogue["direct_reader_candidates"] = direct_candidates
        catalogue["direct_reader_observations"] = direct_observations
        candidate_address_spaces = sorted({
            str(row.get("address_space") or "unknown") for row in direct_candidates
        })
        observation_address_spaces = sorted({
            str(row.get("address_space") or "unknown") for row in direct_observations
        })
        explicit_alias_candidate_count = sum(
            bool(row.get("ram_alias_ids")) and row.get("address_space") == "file_offset"
            for row in direct_candidates
        )
        explicit_alias_observation_count = sum(
            bool(row.get("ram_alias_id")) and row.get("address_space") == "file_offset"
            for row in direct_observations
        )
        direct_reader_counts = {
            "candidate_count": len(direct_candidates),
            "observation_count": len(direct_observations),
            "source_catalogue": str(direct_path),
            "candidate_address_spaces": candidate_address_spaces,
            "observation_address_spaces": observation_address_spaces,
            "explicit_alias_mapped_candidate_count": explicit_alias_candidate_count,
            "explicit_alias_mapped_observation_count": explicit_alias_observation_count,
            "unmapped_rom_ea_candidate_count": sum(
                row.get("address_space") == "rom_ea_candidate"
                for row in direct_candidates + direct_observations
            ),
            "joined_to_file_offset": bool(explicit_alias_candidate_count or explicit_alias_observation_count),
            "file_offset_join_basis": "explicit_ram_alias_translation_only",
            "object_crosswalk_consumed": False,
        }
    if args.compute_direct_reader_control:
        if any(value is None for value in (
            args.direct_reader_code_start, args.direct_reader_data_low, args.direct_reader_data_high
        )):
            raise ValueError("--compute-direct-reader-control requires explicit code-start and data-low/high values")
        helpers = discover_helpers(rom)
        raw_control_discovery = discover_direct_rom_reads(
            rom,
            code_start=args.direct_reader_code_start,
            data_low=args.direct_reader_data_low,
            data_high=args.direct_reader_data_high,
            helper_addresses=helpers.keys(),
            ram_aliases=[],
            evidence_ref="ev:blue-sky-calibration:direct-reader-unaliased-control:" + decoded_sha,
            data_window_basis=(
                "unaliased control; explicit decoded-image interval "
                "[0x{:X},0x{:X}); same target/code window/helper set as alias cohort"
            ).format(args.direct_reader_data_low, args.direct_reader_data_high),
        )
        direct_reader_control = {
            "schema": "sh705x-direct-reader-control-catalogue-v1",
            "target_identity": {"decoded_rom_sha256": decoded_sha},
            "direct_reader_candidates": list(raw_control_discovery.get("candidates") or []),
            "direct_reader_observations": list(raw_control_discovery.get("observations") or []),
            "direct_reader_discovery_summary": dict(raw_control_discovery.get("coverage") or {}),
            "direct_reader_discovery_configuration": dict(raw_control_discovery.get("configuration") or {}),
            "direct_reader_discovery_sha256": _sha256(json.dumps(
                raw_control_discovery, sort_keys=True, separators=(",", ":"), default=str
            ).encode("utf-8")),
            "aliases_applied": False,
            "object_crosswalk_consumed": False,
        }
        out_dir.mkdir(parents=True, exist_ok=True)
        direct_reader_control_path = out_dir / "direct_reader_unaliased_control.json"
        direct_reader_control_path.write_text(
            json.dumps(direct_reader_control, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    if args.direct_reader_control_catalogue:
        direct_reader_control_path = Path(args.direct_reader_control_catalogue)
        if direct_reader_control is None:
            direct_reader_control = _read_json(direct_reader_control_path)
        control_sha = str(
            direct_reader_control.get("target_identity", {}).get("decoded_rom_sha256") or decoded_sha
        ).lower()
        if control_sha != decoded_sha:
            raise ValueError("direct-reader control catalogue target SHA does not match decoded ROM")

    alias_details: dict[str, Any] = {}
    alias_map_details = None
    alias_stats = None
    if args.alias_map:
        alias_path = Path(args.alias_map)
        alias_map_json = _read_json(alias_path)
        if str(alias_map_json.get("target_rom_sha256") or "").lower() != decoded_sha:
            raise ValueError("alias map target SHA does not match decoded ROM")
        from tools.nissan_sh705x_address_aliases import validate_address_alias_map
        alias_valid, alias_errors, normalized_alias_map = validate_address_alias_map(
            alias_map_json, decoded_sha, len(rom)
        )
        if not alias_valid or normalized_alias_map is None:
            raise ValueError("calibration probe alias map validation failed: " + "; ".join(alias_errors))
        alias_details = {
            **(target.get("address_alias_map") or {}),
            "path": str(alias_path),
            "aliases": normalized_alias_map["aliases"],
            "object_crosswalk_consumed": False,
        }
        alias_map_details, alias_stats = resolve_scan_alias_map(
            [], rom, scan_type="alias-aware", address_map_path=alias_path,
            repo_root=ROOT,
        )
        alias_details.update(alias_map_details)
        alias_details["aliases"] = normalized_alias_map["aliases"]
        alias_details["object_crosswalk_consumed"] = False

    anchors = build_em43a_uprev_calibration_anchors(
        rom,
        __import__("uprev_live_sci_port").EM43A_BUILTIN_SLOT_SPECS,
    )
    if len(anchors) != 29:
        raise ValueError(f"expected 29 evaluation anchors, got {len(anchors)}")

    manifest_bytes = manifest_path.read_bytes()
    catalogue_bytes = catalogue_path.read_bytes()
    source_command = list(run_manifest.get("command_line") or [])
    flow_mode = "cfg" if "--helper-call-flow-mode" in source_command and (
        source_command[source_command.index("--helper-call-flow-mode") + 1:source_command.index("--helper-call-flow-mode") + 2] == ["cfg"]
    ) else "bounded"

    result = write_blue_sky_bundle(
        out_dir,
        "em43a_tool_calibration_1_0",
        catalogue,
        _empty_kb(),
        rom,
        metadata,
        calibration_anchors=anchors,
        calibration_context={
            "experiment_id": args.experiment_id,
            "expected_target_rom_sha256": decoded_sha,
            "scan_type": "alias-aware" if args.alias_map else "standard",
            "flow_mode": flow_mode,
            "source_scanner_run_manifest_sha256": _sha256(manifest_bytes),
            "source_scanner_catalogue_sha256": _sha256(catalogue_bytes),
            "source_scanner_deterministic_id": catalogue.get("deterministic_id"),
            "source_scanner_command_line": source_command,
            "address_alias_map": alias_details,
            "address_alias_resolution_stats": alias_stats,
            "direct_reader_inventory": direct_reader_counts,
            "payload_duplicate_parameters": {
                "enabled": not args.disable_payload_duplicates,
                "min_byte_length": args.min_duplicate_bytes,
                "min_distinct_byte_values": args.min_distinct_byte_values,
                "short_extent_max_byte_length": args.short_extent_max_bytes,
                "short_extent_min_distinct_byte_values": args.short_extent_min_distinct_values,
                "max_matches_per_pattern": args.max_duplicates_per_pattern,
            },
            "direct_reader_candidate_parameters": {
                "enabled": args.enable_direct_reader_candidate_discovery,
                "min_scalar_reader_sites": args.direct_reader_min_scalar_sites,
                "min_scalar_observations": args.direct_reader_min_scalar_observations,
                "min_vector_reader_sites": args.direct_reader_min_vector_sites,
                "min_vector_distinct_offsets": args.direct_reader_min_vector_offsets,
                "max_vector_span_bytes": args.direct_reader_max_vector_span_bytes,
            },
            "reader_index_window_candidate_parameters": {
                "enabled": index_window_enabled,
                "include_full_window": args.enable_reader_index_window_candidates,
                "include_prefix_clusters": args.enable_reader_index_prefix_cluster_candidates,
                "max_prefix_clusters": args.reader_index_prefix_max_clusters,
                "min_prefix_cluster_starts": args.reader_index_prefix_min_cluster_starts,
                "suppress_prefix_clusters_fully_contained_by_helper_spans": args.reader_index_prefix_suppress_contained_by_helper_spans,
                "suppress_prefix_clusters_fully_contained_by_payload_duplicate_spans": args.reader_index_prefix_suppress_contained_by_payload_duplicate_spans,
                "containment_controls_are_mutually_exclusive": True,
                "source_report_sha256": _sha256(Path(args.reader_index_window_report).read_bytes()) if args.reader_index_window_report else None,
                "known_good_anchor_input": False,
                "uprev_crosswalk_input": False,
                "runtime_index_domain_proven": False,
                "complete_object_extent_proven": False,
            },
            "known_good_addresses_are_not_candidate_rules": True,
            "strict_definition_profiles_unchanged": True,
        },
        payload_duplicate_options={
            "enabled": not args.disable_payload_duplicates,
            "min_byte_length": args.min_duplicate_bytes,
            "min_distinct_byte_values": args.min_distinct_byte_values,
            "short_extent_max_byte_length": args.short_extent_max_bytes,
            "short_extent_min_distinct_byte_values": args.short_extent_min_distinct_values,
            "max_matches_per_pattern": args.max_duplicates_per_pattern,
        },
        direct_reader_candidate_options={
            "enabled": args.enable_direct_reader_candidate_discovery,
            "min_scalar_reader_sites": args.direct_reader_min_scalar_sites,
            "min_scalar_observations": args.direct_reader_min_scalar_observations,
            "min_vector_reader_sites": args.direct_reader_min_vector_sites,
            "min_vector_distinct_offsets": args.direct_reader_min_vector_offsets,
            "max_vector_span_bytes": args.direct_reader_max_vector_span_bytes,
        },
        reader_sample_candidate_options={
            "enabled": args.enable_reader_minimum_span_candidates or args.enable_reader_scalar_occurrence_candidates,
            "include_minimum_span_roots": args.enable_reader_minimum_span_candidates,
            "include_scalar_occurrences": args.enable_reader_scalar_occurrence_candidates,
            "max_occurrences_per_pattern": args.reader_sample_max_occurrences,
        },
        reader_index_window_candidate_options={
            "enabled": index_window_enabled,
            "include_full_window": args.enable_reader_index_window_candidates,
            "include_prefix_clusters": args.enable_reader_index_prefix_cluster_candidates,
            "max_prefix_clusters": args.reader_index_prefix_max_clusters,
            "min_prefix_cluster_starts": args.reader_index_prefix_min_cluster_starts,
            "suppress_prefix_clusters_fully_contained_by_helper_spans": args.reader_index_prefix_suppress_contained_by_helper_spans,
            "suppress_prefix_clusters_fully_contained_by_payload_duplicate_spans": args.reader_index_prefix_suppress_contained_by_payload_duplicate_spans,
        },
        reader_index_window_report=index_window_report,
        include_scalars=False,
    )

    report = _read_json(Path(result["hypotheses_path"]))
    trace = _read_json(Path(result["calibration_trace_path"]))
    summary = {
        "schema": "sh705x-blue-sky-calibration-probe-summary-v1",
        "verification_contract": "stage counts are flattened at summary root; direct-reader candidate details are in direct_reader_candidate_summary",
        "experiment_id": args.experiment_id,
        "target_rom_sha256": decoded_sha,
        "fid": fid,
        "source_catalogue_sha256": _sha256(catalogue_bytes),
        "source_run_manifest_sha256": _sha256(manifest_bytes),
        "normal_scanner_candidate_count": len(catalogue.get("candidates") or []),
        "payload_duplicate_summary": {
            **(report.get("payload_duplicate_discovery", {}).get("summary") or {}),
            "configuration": report.get("payload_duplicate_discovery", {}).get("configuration") or {},
        },
        "direct_reader_candidate_summary": {
            **(report.get("direct_reader_candidate_discovery", {}).get("summary") or {}),
            "configuration": report.get("direct_reader_candidate_discovery", {}).get("configuration") or {},
            "roots": report.get("direct_reader_candidate_discovery", {}).get("roots") or [],
            "rejected": report.get("direct_reader_candidate_discovery", {}).get("rejected") or [],
        },
        "reader_sample_candidate_summary": {
            **(report.get("reader_sample_occurrence_discovery", {}).get("summary") or {}),
            "configuration": report.get("reader_sample_occurrence_discovery", {}).get("configuration") or {},
            "patterns": report.get("reader_sample_occurrence_discovery", {}).get("patterns") or [],
        },
        "reader_index_window_candidate_summary": {
            **(report.get("reader_index_window_occurrence_discovery", {}).get("summary") or {}),
            "configuration": report.get("reader_index_window_occurrence_discovery", {}).get("configuration") or {},
            "reader_seed": report.get("reader_index_window_occurrence_discovery", {}).get("reader_seed"),
            "patterns": report.get("reader_index_window_occurrence_discovery", {}).get("patterns") or [],
        },
        "blue_sky_summary": report.get("summary", {}),
        "calibration_trace_summary": trace.get("summary", {}),
        "calibration_trace_recovery_contract": {
            "recovered_after_initial_absence_requires_alternative_discovery_route_and_xml_emission": True,
            "later_reader_evidence_is_reported_separately": True,
            "root_only_sparse_evidence_is_not_recovery": True,
            "ordinary_helper_xml_is_not_intervention_recovery": True,
        },
        "direct_reader_inventory": direct_reader_counts,
        "direct_reader_alias_comparison": {
            "schema": "sh705x-direct-reader-alias-calibration-comparison-v1",
            "mapped_catalogue_sha256": _sha256(Path(args.direct_reader_catalogue).read_bytes()) if args.direct_reader_catalogue else None,
            "broad_control_catalogue_sha256": _sha256(direct_reader_control_path.read_bytes()) if direct_reader_control_path else None,
            "mapped_alias": _direct_reader_anchor_evidence(catalogue, anchors) if args.direct_reader_catalogue else None,
            "broad_control": _direct_reader_anchor_evidence(direct_reader_control, anchors) if direct_reader_control is not None else None,
            "control_and_mapped_inputs_same_target": direct_reader_control is not None,
            "labels_joined_after_scan_only": True,
        },
        "expected_positives_injected": False,
        "anchors_joined_after_discovery_only": True,
        "outputs": {
            "xml": result["xml_path"],
            "hypotheses": result["hypotheses_path"],
            "calibration_trace": result["calibration_trace_path"],
            "validation": result["validation_path"],
            "manifest": result["manifest_path"],
        },
        "interpretation_limits": {
            "anchors_joined_after_discovery_only": True,
            "uprev_data_does_not_generate_candidates": True,
            "direct_reader_and_file_offset_domains_not_coerced": True,
            "exact_payload_match_is_not_semantic_equivalence": True,
            "xml_is_raw_only_and_not_for_tuning": True,
        },
    }
    summary_path = out_dir / "calibration_probe_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
