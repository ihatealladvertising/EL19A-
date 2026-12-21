#!/usr/bin/env python3
"""
Turnkey Nissan SH705x Automatic Calibration Table Definer (`tools/auto_define_rom.py`)

Single-command pipeline that accepts any Nissan SH705x ROM image
(`.bin`, `.dat`, `.s19`, `.hex`, `.OsirisROM`, or `.zip!member`), discovers 2D/3D
tables, implicit grids, explicit axes, and classified 1D scalars, matches against
the unified Nissan Calibration Knowledge Base (pinned V22, paired A2L+ROM, linked
XML+ROM consensus, axis breakpoint vectors, function-role exemplars, the pinned Nissan
template library, curve shape, and Juke NA/FI aspiration separation), and exports a
validated RomRaider definition XML + provenance/validation/unresolved bundle.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

ROOT_DIR = Path(__file__).resolve().parent.parent
TOOLS_DIR = ROOT_DIR / "tools"
for candidate in (str(ROOT_DIR), str(TOOLS_DIR)):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

from lib.romtool.axis_isolation import (  # noqa: E402
    index_table_binding_decisions,
    load_table_binding_decisions,
    resolve_binding_for_candidate_dim,
)
from lib.romtool.exemplar_templates import load_exemplar_index, match_exemplars_tolerant  # noqa: E402
from lib.romtool.nissan_kb import (  # noqa: E402
    NISSAN_KB_VERSION,
    build_nissan_kb,
    load_nissan_kb,
    match_catalogue_against_kb,
    save_nissan_kb,
)
from romraider_xml_export import (  # noqa: E402
    PROTOCOL_DEC5_SHIFT,
    PROTOCOL_PRE_DEC5_CONSERVATIVE,
    _assert_safe_output_dir,
    resolve_candidate_evidence,
    write_preview_bundle,
)
from research_xml_export import build_exploratory_candidate_corpus_matches  # noqa: E402
from lib.romtool.nissan_donor_evidence import build_donor_source_registry  # noqa: E402
from lib.romtool.nissan_fingerprint_corpus import (  # noqa: E402
    PARTITIONS as FINGERPRINT_PARTITIONS,
    CROSSWALK_PATH as FINGERPRINT_CROSSWALK_PATH,
    load_or_build_fingerprint_corpus_index,
    discover_corpus_first_exact_payload_occurrences,
    reconcile_catalogue_candidates,
    reconcile_corpus_first_target_inventory,
    _read_tsv,
)
from lib.romtool.blue_sky import (  # noqa: E402
    EM43A_UPREV_TARGET_FID,
    EM43A_UPREV_TARGET_ROM_SHA256,
    append_raw_definition_backdrop,
    build_em43a_uprev_calibration_anchors,
    write_blue_sky_bundle,
)
from auto_define_scan import resolve_scan_alias_map  # noqa: E402
from sh7058_cross_rom_scanner import (  # noqa: E402
    _address_hex,
    build_scan_export,
    discover_helpers,
    extract_calls,
)
from sh705x_discovery_v2 import (  # noqa: E402
    atomic_write_json,
    extract_implicit_grids,
    to_per_address_catalogue,
)
from sh705x_rom_loader import load_any_rom, parse_nissan_metadata  # noqa: E402

DEFAULT_KB_PATH = ROOT_DIR / "out" / "nissan_sh705x_kb.json.gz"


def _sanitize_stem(raw: str) -> str:
    clean = re.sub(r"[^A-Za-z0-9._-]+", "_", raw.strip())
    return clean.strip("._-") or "auto_defined_rom"


def auto_define_rom(
    rom_path: Path | str,
    *,
    out_dir: Optional[Path | str] = None,
    stem: Optional[str] = None,
    kb_path: Optional[Path | str] = DEFAULT_KB_PATH,
    kb: Optional[dict] = None,
    rebuild_kb: bool = False,
    repo_root: Path | str = ROOT_DIR,
    mode: str = "consensus",
    flow_mode: str = "cfg",
    scan_type: str = "standard",
    address_map_path: Optional[Path | str] = None,
    output_type: Optional[str] = None,
    exploratory_kb: Optional[dict] = None,
    include_scalars: bool = True,
    skip_trivial: bool = False,
    exemplar_index_path: Optional[Path | str] = None,
    aspiration: str = "auto",
    strict: bool = True,
    include_full_raw_backdrop: bool = False,
    payload_duplicate_expansion: bool = True,
    payload_duplicate_min_bytes: int = 16,
    payload_duplicate_min_distinct_values: int = 2,
    payload_duplicate_short_extent_max_bytes: int = 64,
    payload_duplicate_short_extent_min_distinct_values: int = 4,
    payload_duplicate_max_matches: int = 128,
    axis_isolation_jsonl: Optional[Path | str] = None,
    table_binding_decisions: Optional[Path | str] = None,
) -> dict:
    """
    Run full end-to-end auto-definition on a Nissan SH705x ROM image and write a
    validated RomRaider XML + provenance/validation/unresolved bundle.
    """
    requested_mode = mode
    # Compatibility alias: the old blue-sky mode is now exploratory output.
    if mode == "blue-sky":
        if output_type not in (None, "exploratory"):
            raise ValueError("mode='blue-sky' conflicts with output_type='definition'")
        mode = "full"
        output_type = "exploratory"
    if output_type is None:
        output_type = "definition"
    if mode not in ("conservative", "consensus", "full"):
        raise ValueError(f"Unsupported auto-define mode: {mode!r}")
    if output_type not in ("definition", "exploratory"):
        raise ValueError(f"Unsupported output_type: {output_type!r}")
    if flow_mode not in ("bounded", "cfg"):
        raise ValueError(f"Unsupported flow_mode: {flow_mode!r}")
    if scan_type not in ("standard", "alias-aware"):
        raise ValueError(f"Unsupported scan_type: {scan_type!r}")
    if scan_type == "alias-aware" and address_map_path is None:
        raise ValueError("scan_type='alias-aware' requires --address-map")
    if scan_type == "standard" and address_map_path is not None:
        raise ValueError("--address-map requires --scan-type alias-aware")
    match_mode = "full" if output_type == "exploratory" else mode

    t0 = time.monotonic()
    root_p = Path(repo_root).resolve()
    rom_p = Path(str(rom_path))
    if not rom_p.exists() and "!" not in str(rom_path):
        rel = root_p / str(rom_path)
        if rel.exists():
            rom_p = rel

    rom_bytes = load_any_rom(rom_p)
    rom_sha = hashlib.sha256(rom_bytes).hexdigest()
    meta = parse_nissan_metadata(rom_bytes)
    fid = (meta.get("fid") or "").strip()

    default_stem = _sanitize_stem(f"{fid}_{rom_sha[:8]}" if fid else f"{rom_p.name.split('!')[-1]}_{rom_sha[:8]}")
    effective_stem = _sanitize_stem(stem) if stem else default_stem
    output_parent = "exploratory" if output_type == "exploratory" else "auto_def"
    target_out = Path(out_dir) if out_dir is not None else (root_p / "out" / output_parent / effective_stem)
    _assert_safe_output_dir(target_out)

    # The first corpus check is a byte-exact scan of the target image itself.
    # It uses donor payload fingerprints only, excludes the target ROM SHA from
    # donor support, and reports target-local file offsets without donor addresses.
    corpus_source_paths = [root_p / relative for relative, _sha_field in FINGERPRINT_PARTITIONS.values()]
    corpus_source_paths.append(root_p / FINGERPRINT_CROSSWALK_PATH)
    corpus_index = None
    corpus_index_cache_path = None
    corpus_index_action = "SOURCE_PARTITIONS_NOT_FOUND"
    corpus_first_exact_payload_discovery = {
        "schema": "nissan-fingerprint-corpus-first-exact-payload-discovery-v1",
        "status": "SOURCE_PARTITIONS_NOT_FOUND",
        "candidate_row_count": 0,
        "target_proof_created": False,
        "semantic_equivalence_asserted": False,
    }
    if all(path.is_file() for path in corpus_source_paths):
        corpus_index, corpus_index_cache_path, corpus_index_action = load_or_build_fingerprint_corpus_index(root_p)
        corpus_first_exact_payload_discovery = discover_corpus_first_exact_payload_occurrences(
            corpus_index,
            rom_bytes,
            target_rom_sha256=rom_sha,
            target_fid=fid,
        )

    # Load or compile unified Nissan KB
    kb_source_note = "in_memory"
    if kb is None:
        resolved_kb = Path(kb_path) if kb_path else DEFAULT_KB_PATH
        if not resolved_kb.is_absolute():
            resolved_kb = root_p / resolved_kb
        if resolved_kb.exists() and not rebuild_kb:
            kb = load_nissan_kb(resolved_kb)
            if kb.get("version") == NISSAN_KB_VERSION:
                kb_source_note = str(resolved_kb)
            else:
                old_version = kb.get("version") or "unknown"
                kb = build_nissan_kb(root_p)
                save_nissan_kb(kb, resolved_kb)
                kb_source_note = f"{resolved_kb} (rebuilt from stale version {old_version})"
        else:
            kb = build_nissan_kb(root_p)
            save_nissan_kb(kb, resolved_kb)
            kb_source_note = f"{resolved_kb} (built)"

    # Scan helper calls and apply aliases BEFORE catalogue grouping, using the
    # same resolver used by context_aware_scantool.py.
    helpers = discover_helpers(rom_bytes)
    cfg_cov: List[dict] = []
    calls = extract_calls(
        rom_bytes, helpers, flow_mode=flow_mode,
        cfg_coverage_out=cfg_cov if flow_mode == "cfg" else None,
    )
    address_alias_details, alias_stats = resolve_scan_alias_map(
        calls, rom_bytes, scan_type=scan_type,
        address_map_path=address_map_path, repo_root=root_p,
    )
    scan_doc = build_scan_export(
        str(rom_path), rom_bytes, helpers, calls, cfg_coverage=cfg_cov or None
    )
    scan_doc["scan_type"] = scan_type
    if address_alias_details is not None:
        scan_doc["address_alias_resolution"] = {
            "map": dict(address_alias_details), "stats": dict(alias_stats or {}),
            "semantic_equivalence_asserted": False, "is_target_proof": False,
        }
    catalogue = to_per_address_catalogue(scan_doc)
    catalogue["implicit_grids"] = {
        f"0x{k:05X}": v for k, v in extract_implicit_grids(rom_bytes, helpers).items()
    }
    catalogue.setdefault("manifest", {}).setdefault("input", {}).setdefault("decoded_rom_sha256", rom_sha)
    catalogue["manifest"]["input"].setdefault("decoded_rom_size_bytes", len(rom_bytes))
    catalogue["manifest"]["input"].setdefault("rom_path", str(rom_path))
    catalogue["manifest"]["scan_type"] = scan_type
    if address_alias_details is not None:
        catalogue["manifest"]["address_alias_map"] = dict(address_alias_details)
        catalogue["address_alias_resolution"] = dict(scan_doc["address_alias_resolution"])
    target_identity = dict(catalogue.get("target_identity") or {})
    target_identity.setdefault("fid", meta.get("fid"))
    target_identity.setdefault("fid_cpu", meta.get("fid_cpu"))
    target_identity["scan_type"] = scan_type
    if address_alias_details is not None:
        target_identity["address_alias_map"] = dict(address_alias_details)
    catalogue["target_identity"] = target_identity
    scan_path = target_out / f"{effective_stem}.scan.json"
    atomic_write_json(scan_path, scan_doc)
    alias_resolution_path = None
    if address_alias_details is not None:
        alias_resolution_path = target_out / f"{effective_stem}.address_alias_resolution.json"
        atomic_write_json(alias_resolution_path, scan_doc["address_alias_resolution"])

    scalar_candidates: List[dict] = []
    if include_scalars and len(rom_bytes) >= 0x8200:
        from sh705x_semantic_context import build_semantic_context_report  # noqa: E402

        sem_ctx = build_semantic_context_report(rom_bytes, rom_label=rom_p.name.split("!")[-1])
        scalar_candidates = list(sem_ctx.get("scalar_candidates") or [])
        catalogue["scalar_candidates"] = scalar_candidates

    # Optional external exemplar index matching
    ext_exemplar_matches = None
    if exemplar_index_path:
        idx_p = Path(exemplar_index_path)
        if not idx_p.is_absolute():
            idx_p = root_p / idx_p
        ext_exemplar_matches = match_exemplars_tolerant(catalogue, load_exemplar_index(idx_p))

    # Optional durable axis-binding decisions. Explicit --table-binding-decisions wins;
    # otherwise a sibling table_binding_decisions.json next to
    # --axis-isolation-jsonl is consumed. Decisions are indexed once here and
    # resolved per candidate/role by romraider_xml_export using the same resolver.
    binding_decisions_path: Optional[Path] = None
    if table_binding_decisions:
        binding_decisions_path = Path(table_binding_decisions)
        if not binding_decisions_path.is_absolute():
            binding_decisions_path = root_p / binding_decisions_path
    elif axis_isolation_jsonl:
        sibling = Path(axis_isolation_jsonl)
        if not sibling.is_absolute():
            sibling = root_p / sibling
        sibling = sibling.with_name("table_binding_decisions.json")
        if sibling.is_file():
            binding_decisions_path = sibling
    binding_decisions_doc = None
    binding_decisions_index = None
    binding_decisions_summary = None
    if binding_decisions_path is not None:
        binding_decisions_doc = load_table_binding_decisions(binding_decisions_path)
        if binding_decisions_doc.get("present"):
            binding_decisions_index = index_table_binding_decisions(binding_decisions_doc)
            status_counts: Dict[str, int] = {}
            seen_pairs = set()
            for cid, role in list((binding_decisions_index.get("by_cid_role") or {}).keys()):
                if (cid, role) in seen_pairs:
                    continue
                seen_pairs.add((cid, role))
                res = resolve_binding_for_candidate_dim(
                    binding_decisions_index, candidate_id=cid, role=role,
                )
                status = str(res.get("status") or "not_evaluated")
                status_counts[status] = status_counts.get(status, 0) + 1
            binding_decisions_summary = {
                "present": True,
                "schema": binding_decisions_doc.get("schema"),
                "path": str(binding_decisions_path),
                "summary": dict(binding_decisions_doc.get("summary") or {}),
                "indexed_cid_role_count": len(binding_decisions_index.get("by_cid_role") or {}),
                "indexed_base_role_count": len(binding_decisions_index.get("by_base_role") or {}),
                "status_counts_by_candidate_role": status_counts,
                "is_target_proof": False,
                "semantic_equivalence_asserted": False,
                "production_definition_scope": output_type != "exploratory",
            }
        else:
            binding_decisions_summary = {
                "present": False,
                "path": str(binding_decisions_path),
                "reason": "artifact_missing_or_not_present",
                "is_target_proof": False,
                "semantic_equivalence_asserted": False,
            }

    # Match against unified Nissan KB
    kb_matches = match_catalogue_against_kb(
        catalogue,
        kb,
        rom_bytes=rom_bytes,
        mode=match_mode,
        scalar_candidates=scalar_candidates,
        exemplar_matches=ext_exemplar_matches,
        target_aspiration=aspiration,
    )

    # Keep broad cross-ROM value/axis fingerprints available in every output
    # mode. This is a donor-hypothesis sidecar only; it does not alter the
    # candidate set, conservative promotion, or target XML semantics.
    fingerprint_kb = (
        exploratory_kb
        if output_type == "exploratory" and exploratory_kb is not None
        else kb
    )
    cross_rom_fingerprints = build_exploratory_candidate_corpus_matches(
        catalogue, fingerprint_kb, rom_bytes,
        fingerprint_index=corpus_index,
        repo_root=root_p,
    )
    cross_rom_fingerprints["donor_source_registry"] = build_donor_source_registry(
        root_p,
        m4r_function_context=cross_rom_fingerprints.get("m4r_function_relationship_context"),
    )
    # The corpus-first byte scan above is independent of scanner candidate
    # generation. Reconcile the scanner catalogue separately, then retain both
    # evidence streams in the same sidecar without equating their address spaces.
    cross_rom_fingerprints["corpus_first_exact_payload_discovery"] = corpus_first_exact_payload_discovery

    # Reconcile target-local corpus windows against existing file-offset map/axis
    # and reader/query inventories. The helper scanner catalogue is usually rom_ea;
    # numeric equality to file_offset is never used as a cross-space join.
    map_axis_register_path = root_p / "EVIDENCE" / "EL19A_AXIS_COMPLETION" / "map_axis_register_v2.tsv"
    reader_query_register_path = root_p / "EVIDENCE" / "EL19A_AXIS_COMPLETION" / "curve_reader_query_register_v1.tsv"
    address_register_path = root_p / "EVIDENCE" / "EL19A_CALIBRATION_ADDRESS_REGISTER" / "EL19A_CALIBRATION_ADDRESS_REGISTER_v1.tsv"
    address_source_crosswalk_path = root_p / "EVIDENCE" / "EL19A_CALIBRATION_ADDRESS_REGISTER" / "EL19A_ADDRESS_SOURCE_CROSSWALK_v1.tsv"
    map_axis_rows = list(_read_tsv(map_axis_register_path)) if map_axis_register_path.is_file() else []
    reader_query_rows = list(_read_tsv(reader_query_register_path)) if reader_query_register_path.is_file() else []
    def _load_pinned_address_source(path: Path, expected_git_blob_sha1: str) -> tuple[list[dict], dict]:
        """Use the frozen v1 input only when its Git blob identity matches."""
        if not path.is_file():
            return [], {
                "path": str(path.relative_to(root_p)),
                "pin_status": "MISSING",
                "expected_git_blob_sha1": expected_git_blob_sha1,
                "row_count": 0,
            }
        raw_bytes = path.read_bytes()
        git_blob_sha1 = hashlib.sha1(
            b"blob " + str(len(raw_bytes)).encode("ascii") + b"\0" + raw_bytes
        ).hexdigest()
        source_info = {
            "path": str(path.relative_to(root_p)),
            "bytes": len(raw_bytes),
            "sha256": hashlib.sha256(raw_bytes).hexdigest(),
            "git_blob_sha1": git_blob_sha1,
            "expected_git_blob_sha1": expected_git_blob_sha1,
            "pin_status": "VERIFIED" if git_blob_sha1 == expected_git_blob_sha1 else "PIN_MISMATCH",
            "row_count": 0,
        }
        if source_info["pin_status"] != "VERIFIED":
            return [], source_info
        rows = list(_read_tsv(path))
        source_info["row_count"] = len(rows)
        return rows, source_info

    address_register_rows, address_register_source_pin = _load_pinned_address_source(
        address_register_path,
        "fbb6814d58686d6e08ac273d67e15bd85b9f0897",
    )
    address_source_crosswalk_rows, address_source_crosswalk_source_pin = _load_pinned_address_source(
        address_source_crosswalk_path,
        "51c2d0f1f7f1caba6f83d55ef3e5d6a96d04f186",
    )
    target_inventory_reconciliation = reconcile_corpus_first_target_inventory(
        corpus_first_exact_payload_discovery,
        rom_bytes,
        target_rom_sha256=rom_sha,
        catalogue=catalogue,
        map_axis_rows=map_axis_rows,
        reader_query_rows=reader_query_rows,
        address_register_rows=address_register_rows,
        address_source_crosswalk_rows=address_source_crosswalk_rows,
    )
    target_inventory_reconciliation["address_register_source_pins"] = {
        "calibration_address_register": address_register_source_pin,
        "address_source_crosswalk": address_source_crosswalk_source_pin,
        "both_pins_verified": (
            address_register_source_pin.get("pin_status") == "VERIFIED"
            and address_source_crosswalk_source_pin.get("pin_status") == "VERIFIED"
        ),
        "note": "Git blob SHA-1 pins are distinct from the file SHA-256 values.",
    }
    target_inventory_reconciliation["source_inventories"] = {
        "map_axis_register": {
            "path": str(map_axis_register_path.relative_to(root_p)) if map_axis_register_path.is_file() else None,
            "sha256": hashlib.sha256(map_axis_register_path.read_bytes()).hexdigest() if map_axis_register_path.is_file() else None,
            "row_count": len(map_axis_rows),
            "address_fields": "explicit map_file_offset and axis_file_offset; target bytes hash-verified",
        },
        "reader_query_register": {
            "path": str(reader_query_register_path.relative_to(root_p)) if reader_query_register_path.is_file() else None,
            "sha256": hashlib.sha256(reader_query_register_path.read_bytes()).hexdigest() if reader_query_register_path.is_file() else None,
            "row_count": len(reader_query_rows),
            "address_fields": "curve_address is rom_ea; object-local crosswalk only, no global offset map",
        },
        "calibration_address_register": {
            **address_register_source_pin,
            "address_fields": "address_space=rom_ea for target records; extents are ROM-EA only and never sliced as file offsets",
        },
        "address_source_crosswalk": {
            **address_source_crosswalk_source_pin,
            "address_fields": "source target address references only; donor address columns remain separate and are not used as target join keys",
        },
    }
    target_inventory_reconciliation_path = target_out / f"{effective_stem}.target_inventory_reconciliation.json"
    atomic_write_json(target_inventory_reconciliation_path, target_inventory_reconciliation)
    cross_rom_fingerprints["target_inventory_reconciliation"] = target_inventory_reconciliation

    if corpus_index is not None:
        cohort_manifest_path = (
            root_p / "EVIDENCE" / "NISSAN_ROM_FAMILY_INDEX"
            / "MR18_TABLE_COHORT_2026-12-02.json"
        )
        external_reference_cohort_path = (
            root_p / "EVIDENCE" / "NISSAN_ROM_FAMILY_INDEX"
            / "MR20_STRUCTURAL_REFERENCE_COHORT_2026-12-21.json"
        )

        def _load_pinned_cohort_manifest(
            path: Path, expected_git_blob_sha1: str
        ) -> tuple[dict | None, dict]:
            if not path.is_file():
                return None, {
                    "path": str(path.relative_to(root_p)),
                    "pin_status": "MISSING",
                    "expected_git_blob_sha1": expected_git_blob_sha1,
                }
            raw = path.read_bytes()
            actual_git_blob_sha1 = hashlib.sha1(
                b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw
            ).hexdigest()
            source_info = {
                "path": str(path.relative_to(root_p)),
                "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
                "git_blob_sha1": actual_git_blob_sha1,
                "expected_git_blob_sha1": expected_git_blob_sha1,
                "pin_status": (
                    "VERIFIED"
                    if actual_git_blob_sha1 == expected_git_blob_sha1
                    else "PIN_MISMATCH"
                ),
            }
            if source_info["pin_status"] != "VERIFIED":
                return None, source_info
            try:
                manifest = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                source_info["pin_status"] = "INVALID_JSON"
                source_info["error"] = str(exc)
                return None, source_info
            source_info["schema"] = manifest.get("schema")
            return manifest, source_info

        compatible_cohort_manifest, compatible_cohort_source_info = (
            _load_pinned_cohort_manifest(
                cohort_manifest_path,
                "6ee770fdc908d399c3018073ebf19ab751f8bf7c",
            )
        )
        external_reference_cohort_manifest, external_reference_cohort_source_info = (
            _load_pinned_cohort_manifest(
                external_reference_cohort_path,
                "5904bbed5ed94f55053095f61743eb41be524c57",
            )
        )
        corpus_reconciliation = reconcile_catalogue_candidates(
            corpus_index,
            catalogue,
            rom_bytes=rom_bytes,
            compatible_cohort_manifest=compatible_cohort_manifest,
            compatible_cohort_source_info=compatible_cohort_source_info,
            external_reference_cohort_manifest=external_reference_cohort_manifest,
            external_reference_cohort_source_info=external_reference_cohort_source_info,
        )
        corpus_reconciliation["compatible_cohort_source"] = {
            **compatible_cohort_source_info,
            "address_and_semantic_use": "manifest-only application cohort; exact decoded SHA membership; no ROM-address joining or semantic transfer",
        }
        corpus_reconciliation["external_reference_cohort_source"] = {
            **external_reference_cohort_source_info,
            "comparison_use": (
                "explicit cross-generation structural-only reference; SH705828N donors against "
                "SH705822N EL19A target; not same-processor compatibility or semantic transfer"
            ),
        }
        cross_rom_fingerprints["federated_structural_corpus"] = {
            **corpus_reconciliation,
            "index_cache_path": str(corpus_index_cache_path),
            "index_cache_action": corpus_index_action,
            "compatible_cohort_summary": {
                "status": (
                    corpus_reconciliation.get("compatible_cohort_expected_geometry") or {}
                ).get("status"),
                "expected_geometry_count": (
                    corpus_reconciliation.get("compatible_cohort_expected_geometry") or {}
                ).get("expected_geometry_count", 0),
                "strict_geometry_present_count": (
                    corpus_reconciliation.get("compatible_cohort_expected_geometry") or {}
                ).get("strict_geometry_present_count", 0),
                "partial_compatible_only_count": (
                    corpus_reconciliation.get("compatible_cohort_expected_geometry") or {}
                ).get("partial_compatible_only_count", 0),
                "not_observed_by_scanner_count": (
                    corpus_reconciliation.get("compatible_cohort_expected_geometry") or {}
                ).get("not_observed_by_scanner_count", 0),
                "insufficient_scanner_geometry_count": (
                    corpus_reconciliation.get("compatible_cohort_expected_geometry") or {}
                ).get("insufficient_scanner_geometry_count", 0),
                "strict_unique_scanner_location_count": (
                    corpus_reconciliation.get("compatible_cohort_expected_geometry") or {}
                ).get("strict_unique_scanner_location_count", 0),
                "strict_multiple_scanner_location_count": (
                    corpus_reconciliation.get("compatible_cohort_expected_geometry") or {}
                ).get("strict_multiple_scanner_location_count", 0),
                "strict_location_unresolved_count": (
                    corpus_reconciliation.get("compatible_cohort_expected_geometry") or {}
                ).get("strict_location_unresolved_count", 0),
                "candidate_variants_reused_across_expected_geometries": (
                    corpus_reconciliation.get("compatible_cohort_expected_geometry") or {}
                ).get("candidate_variants_reused_across_expected_geometries", 0),
                "comparator_image_count": (
                    corpus_reconciliation.get("compatible_cohort_expected_geometry") or {}
                ).get("comparator_image_count", 0),
                "cohort_source_pin_verified": (
                    corpus_reconciliation.get("compatible_cohort_expected_geometry") or {}
                ).get("cohort_source_pin_verified", False),
            },
            "external_reference_cohort_summary": {
                "status": (
                    corpus_reconciliation.get("external_reference_cohort_expected_geometry") or {}
                ).get("status"),
                "expected_geometry_count": (
                    corpus_reconciliation.get("external_reference_cohort_expected_geometry") or {}
                ).get("expected_geometry_count", 0),
                "reference_image_count": (
                    corpus_reconciliation.get("external_reference_cohort_expected_geometry") or {}
                ).get("reference_image_count", 0),
                "reference_images_with_frozen_geometry": (
                    corpus_reconciliation.get("external_reference_cohort_expected_geometry") or {}
                ).get("reference_images_with_frozen_geometry", 0),
                "profiles_present_in_multiple_reference_images": (
                    corpus_reconciliation.get("external_reference_cohort_expected_geometry") or {}
                ).get("profiles_present_in_multiple_reference_images", 0),
                "strict_geometry_present_count": (
                    corpus_reconciliation.get("external_reference_cohort_expected_geometry") or {}
                ).get("strict_geometry_present_count", 0),
                "partial_reference_only_count": (
                    corpus_reconciliation.get("external_reference_cohort_expected_geometry") or {}
                ).get("partial_reference_only_count", 0),
                "not_observed_by_scanner_count": (
                    corpus_reconciliation.get("external_reference_cohort_expected_geometry") or {}
                ).get("not_observed_by_scanner_count", 0),
                "insufficient_scanner_geometry_count": (
                    corpus_reconciliation.get("external_reference_cohort_expected_geometry") or {}
                ).get("insufficient_scanner_geometry_count", 0),
                "insufficient_expected_geometry_profile_count": (
                    corpus_reconciliation.get("external_reference_cohort_expected_geometry") or {}
                ).get("insufficient_expected_geometry_profile_count", 0),
                "strict_unique_scanner_location_count": (
                    corpus_reconciliation.get("external_reference_cohort_expected_geometry") or {}
                ).get("strict_unique_scanner_location_count", 0),
                "strict_multiple_scanner_location_count": (
                    corpus_reconciliation.get("external_reference_cohort_expected_geometry") or {}
                ).get("strict_multiple_scanner_location_count", 0),
                "strict_location_unresolved_count": (
                    corpus_reconciliation.get("external_reference_cohort_expected_geometry") or {}
                ).get("strict_location_unresolved_count", 0),
                "candidate_variants_reused_across_expected_geometries": (
                    corpus_reconciliation.get("external_reference_cohort_expected_geometry") or {}
                ).get("candidate_variants_reused_across_expected_geometries", 0),
                "cohort_source_pin_verified": (
                    corpus_reconciliation.get("external_reference_cohort_expected_geometry") or {}
                ).get("cohort_source_pin_verified", False),
                "cross_generation_structural_only": True,
                "semantic_equivalence_asserted": False,
            },
            "partition_summaries": {
                name: {
                    "observation_count": part.get("observation_count"),
                    "distinct_decoded_rom_count": part.get("distinct_decoded_rom_count"),
                    "geometry_profile_count": part.get("profile_count"),
                    "payload_fingerprint_key_count": part.get("payload_fingerprint_key_count"),
                }
                for name, part in corpus_index.get("partitions", {}).items()
            },
            "xml_crosswalk_summary": {
                key: value for key, value in corpus_index.get("xml_crosswalk", {}).items()
                if key not in ("payload_label_index", "payload_label_lookup")
            },
        }
    else:
        cross_rom_fingerprints["federated_structural_corpus"] = {
            "schema": "nissan-fingerprint-catalogue-reconciliation-v1",
            "status": "SOURCE_PARTITIONS_NOT_FOUND",
            "missing_paths": [str(path) for path in corpus_source_paths if not path.is_file()],
            "candidate_geometry_count": 0,
            "corpus_match_count": 0,
            "not_found_in_corpus_count": 0,
            "target_proof_created": False,
        }
    cross_rom_fingerprints_path = target_out / f"{effective_stem}.cross_rom_fingerprints.json"
    atomic_write_json(cross_rom_fingerprints_path, cross_rom_fingerprints)

    resolution = resolve_candidate_evidence(
        catalogue,
        implicit_grids=catalogue.get("implicit_grids"),
        target_verified_semantics=kb_matches.get("target_verified_semantics"),
        sh7058_consensus=kb_matches.get("sh7058_consensus"),
        provisional_leads=kb_matches.get("provisional_leads"),
        axis_resolutions=kb_matches.get("axis_resolutions"),
        scalar_candidates=scalar_candidates,
        scalar_resolutions=kb_matches.get("scalar_resolutions"),
        exemplar_matches=ext_exemplar_matches,
        table_binding_decisions=(
            binding_decisions_index
            if binding_decisions_index is not None and binding_decisions_index.get("present")
            else None
        ),
        table_binding_decisions_path=str(binding_decisions_path) if binding_decisions_path is not None else None,
    )

    if mode == "conservative":
        proto = PROTOCOL_PRE_DEC5_CONSERVATIVE
        allow_cons = False
        allow_prov = False
        allow_prov_sc = False
        sep_const = False
    elif mode == "consensus":
        proto = PROTOCOL_DEC5_SHIFT
        allow_cons = True
        allow_prov = False
        allow_prov_sc = False
        sep_const = True
    else:  # full
        proto = PROTOCOL_DEC5_SHIFT
        allow_cons = True
        allow_prov = True
        allow_prov_sc = True
        sep_const = True

    if output_type == "exploratory":
        research_kb = exploratory_kb if exploratory_kb is not None else kb
        uprev_calibration_anchors: List[dict] = []
        if rom_sha.lower() == EM43A_UPREV_TARGET_ROM_SHA256:
            if fid != EM43A_UPREV_TARGET_FID:
                raise ValueError(
                    "Pinned EM43A UpRev calibration fixture has an unexpected FID: "
                    + repr(fid)
                )
            from uprev_live_sci_port import EM43A_BUILTIN_SLOT_SPECS  # noqa: E402

            uprev_calibration_anchors = build_em43a_uprev_calibration_anchors(
                rom_bytes, EM43A_BUILTIN_SLOT_SPECS,
            )
            uprev_page_slot_count = sum(row.get("placement_kind") == "mirror_page" for row in uprev_calibration_anchors)
            uprev_source_placement_count = sum(
                int(row.get("source_placement_count") or 0) for row in uprev_calibration_anchors
            )
            if len(uprev_calibration_anchors) != 29 or uprev_page_slot_count != 14 or uprev_source_placement_count != 15:
                raise RuntimeError(
                    "Pinned EM43A calibration anchor manifest changed: expected 15 OEM source placements + "
                    "14 mirror slots = 29 diagnostic anchors, got "
                    f"{uprev_source_placement_count} + {uprev_page_slot_count} = {len(uprev_calibration_anchors)}"
                )
        blue_bundle = write_blue_sky_bundle(
            target_out, effective_stem, catalogue, research_kb, rom_bytes, meta, kb_matches,
            exemplar_matches=ext_exemplar_matches, scalar_candidates=scalar_candidates,
            include_scalars=include_scalars, calibration_anchors=uprev_calibration_anchors,
            calibration_context={
                "expected_target_rom_sha256": EM43A_UPREV_TARGET_ROM_SHA256 if uprev_calibration_anchors else rom_sha,
                "scan_type": scan_type,
                "flow_mode": flow_mode,
                "address_alias_map": address_alias_details,
                "address_alias_resolution_stats": alias_stats,
                "strict_definition_profiles_unchanged": True,
            },
            payload_duplicate_options={
                "enabled": payload_duplicate_expansion,
                "min_byte_length": payload_duplicate_min_bytes,
                "min_distinct_byte_values": payload_duplicate_min_distinct_values,
                "short_extent_max_byte_length": payload_duplicate_short_extent_max_bytes,
                "short_extent_min_distinct_byte_values": payload_duplicate_short_extent_min_distinct_values,
                "max_matches_per_pattern": payload_duplicate_max_matches,
            },
            strict=strict,
        )

        # Keep the Full-only raw scalar backdrop as an explicit compatibility option.
        # The default Blue-Sky calibration path must expose its own discovery/selection
        # misses rather than appending rows selected by a separate definition profile.
        backdrop_additions = []
        blue_xml = Path(blue_bundle["xml_path"])
        merged_validation = blue_bundle["validation"]
        if include_full_raw_backdrop:
            with tempfile.TemporaryDirectory(prefix="nissan_full_raw_backdrop_") as temp_dir:
                full_reference = write_preview_bundle(
                    Path(temp_dir),
                    effective_stem + "_full_reference",
                    catalogue,
                    resolution,
                    rom_bytes=rom_bytes,
                    allow_provisional_donor_names=True,
                    allow_provisional_donor_scalings=True,
                    allow_sh7058_consensus=True,
                    separate_const_flat=True,
                    protocol_profile=PROTOCOL_DEC5_SHIFT,
                    skip_trivial=skip_trivial,
                    include_scalars=include_scalars,
                    strict=strict,
                )
                merged_xml, merged_validation, backdrop_additions = append_raw_definition_backdrop(
                    blue_xml.read_text(encoding="utf-8"),
                    Path(full_reference["xml_path"]).read_text(encoding="utf-8"),
                    rom_bytes,
                )
            blue_xml.write_text(merged_xml, encoding="utf-8")
        blue_bundle["validation"] = merged_validation
        blue_bundle.setdefault("summary", {})["xml_table_count"] = merged_validation.get("summary", {}).get("table_count", 0)
        blue_bundle["summary"]["full_definition_raw_backdrop_object_count"] = len(backdrop_additions)
        hypotheses_path = Path(blue_bundle["hypotheses_path"])
        hypotheses = json.loads(hypotheses_path.read_text(encoding="utf-8"))
        corpus_matches = cross_rom_fingerprints
        hypotheses["candidate_corpus_matches"] = corpus_matches
        hypotheses["full_definition_raw_backdrop_objects"] = backdrop_additions
        hypotheses.setdefault("xml_emitted", []).extend({
            **row,
            "geometry_id": None,
            "geometry_signature_id": None,
            "backdrop_only": True,
            "evidence_class": "target_structural_baseline",
            "is_target_proof": False,
        } for row in backdrop_additions)
        hypotheses.setdefault("summary", {})["full_definition_raw_backdrop_object_count"] = len(backdrop_additions)
        hypotheses["summary"]["xml_table_count"] = merged_validation.get("summary", {}).get("table_count", 0)
        hypotheses.setdefault("validation", {}).update({
            "valid": merged_validation.get("valid"),
            "errors": merged_validation.get("errors") or [],
            "warnings": merged_validation.get("warnings") or [],
            "summary": merged_validation.get("summary") or {},
        })
        hypotheses["kb_match_context"] = {
            "summary": kb_matches.get("summary"),
            "exemplar_selection": kb_matches.get("exemplar_selection"),
            "target_verified_semantics": kb_matches.get("target_verified_semantics"),
            "sh7058_consensus": kb_matches.get("sh7058_consensus"),
            "provisional_leads": kb_matches.get("provisional_leads"),
            "axis_resolutions": kb_matches.get("axis_resolutions"),
            "scalar_resolutions": kb_matches.get("scalar_resolutions"),
            "template_library_match_report": kb_matches.get("template_library_match_report"),
        }
        hypotheses["scan_type"] = scan_type
        hypotheses["address_alias_map"] = address_alias_details
        hypotheses["address_alias_resolution"] = {
            "stats": alias_stats, "semantic_equivalence_asserted": False, "is_target_proof": False,
        } if address_alias_details is not None else None
        atomic_write_json(hypotheses_path, hypotheses)
        validation_path = Path(blue_bundle["validation_path"])
        validation_path.write_text(
            json.dumps(merged_validation, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

        manifest_path = Path(blue_bundle["manifest_path"])
        blue_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        blue_manifest.update({
            "output_type": "exploratory_non_tunable",
            "requested_mode": requested_mode,
            "match_mode": match_mode,
            "scan_type": scan_type,
            "tuning_allowed": False,
            "flash_eligible": False,
            "rom_write_eligible": False,
            "address_alias_map": address_alias_details,
            "address_alias_resolution": {
                "stats": alias_stats, "semantic_equivalence_asserted": False, "is_target_proof": False,
            } if address_alias_details is not None else None,
            "candidate_corpus_match_summary": corpus_matches.get("summary"),
            "ncfc_near_match_layer": corpus_matches.get("ncfc_near_match_layer"),
            "uprev_calibration_evaluation": {
                "target_sha256": rom_sha,
                "status": "evaluation_only" if uprev_calibration_anchors else "not_applicable",
                "expected_placement_count": len(uprev_calibration_anchors),
                "expected_unique_mirror_slots": sum(row.get("placement_kind") == "mirror_page" for row in uprev_calibration_anchors),
                "expected_oem_source_placements": sum(
                    int(row.get("source_placement_count") or 0) for row in uprev_calibration_anchors
                ),
                "candidate_injection": False,
                "xml_backfill": False,
                "is_target_proof": False,
            },
        })
        blue_manifest.setdefault("files", {})[blue_xml.name] = {
            "sha256": hashlib.sha256(blue_xml.read_bytes()).hexdigest(),
            "bytes": blue_xml.stat().st_size,
        }
        blue_manifest["files"][hypotheses_path.name] = {
            "sha256": hashlib.sha256(hypotheses_path.read_bytes()).hexdigest(),
            "bytes": hypotheses_path.stat().st_size,
        }
        blue_manifest["files"][validation_path.name] = {
            "sha256": hashlib.sha256(validation_path.read_bytes()).hexdigest(),
            "bytes": validation_path.stat().st_size,
        }
        blue_manifest["validation_valid"] = bool(merged_validation.get("valid"))
        blue_manifest["full_definition_raw_backdrop_object_count"] = len(backdrop_additions)
        blue_manifest["files"][scan_path.name] = {
            "sha256": hashlib.sha256(scan_path.read_bytes()).hexdigest(),
            "bytes": scan_path.stat().st_size,
        }
        if alias_resolution_path is not None:
            blue_manifest["files"][alias_resolution_path.name] = {
                "sha256": hashlib.sha256(alias_resolution_path.read_bytes()).hexdigest(),
                "bytes": alias_resolution_path.stat().st_size,
            }
        atomic_write_json(manifest_path, blue_manifest)

        blue_summary = dict(blue_bundle.get("summary") or {})
        blue_summary["candidate_corpus_matches"] = corpus_matches.get("summary") or {}
        blue_summary["ncfc_near_match_layer"] = corpus_matches.get("ncfc_near_match_layer") or {}
        blue_summary["full_definition_raw_backdrop_object_count"] = len(backdrop_additions)
        blue_manifest["summary"] = blue_summary
        atomic_write_json(manifest_path, blue_manifest)
        bundle = {
            "xml_path": blue_bundle["xml_path"],
            "provenance_path": str(manifest_path),
            "manifest_path": str(manifest_path),
            "validation_path": blue_bundle["validation_path"],
            "unresolved_path": blue_bundle["hypotheses_path"],
            "hypotheses_path": blue_bundle["hypotheses_path"],
            "feedback_template_path": blue_bundle["feedback_template_path"],
            "calibration_trace_path": blue_bundle.get("calibration_trace_path"),
            "validation": merged_validation,
            "hypotheses_summary": {
                "candidate_count": blue_summary.get("candidate_count_with_valid_geometry", 0),
                "source_candidate_count": blue_summary.get("source_candidate_count", 0),
                "candidate_count_with_valid_geometry": blue_summary.get("candidate_count_with_valid_geometry", 0),
                "candidate_emitted_raw_count": blue_summary.get("xml_table_count", 0),
                "full_definition_raw_backdrop_object_count": blue_summary.get("full_definition_raw_backdrop_object_count", 0),
                "candidate_not_emitted_count": blue_summary.get("rejected_geometry_hypothesis_count", 0),
                "geometry_hypothesis_count": blue_summary.get("retained_geometry_hypothesis_count", 0),
                "xml_geometry_definition_count": blue_summary.get("xml_geometry_definition_count", 0),
                "exact_payload_geometry_candidate_count": blue_summary.get("exact_payload_geometry_candidate_count", 0),
                "curve_similarity_match_count": blue_summary.get("curve_similarity_match_count", 0),
                "axis_hypothesis_count": blue_summary.get("axis_hypothesis_count", 0),
                "candidate_name_conflict_count": blue_summary.get("candidate_name_conflict_count", 0),
                "function_role_hypothesis_count": blue_summary.get("function_role_hypothesis_count", 0),
                "near_geometry_function_role_hypothesis_count": blue_summary.get("near_geometry_function_role_count", 0),
                "candidate_corpus_matches": corpus_matches.get("summary") or {},
                "ncfc_near_match_layer": corpus_matches.get("ncfc_near_match_layer") or {},
                "uprev_known_good_unique_page_slot_count": blue_summary.get("uprev_known_good_unique_slot_count", 0),
                "uprev_known_good_source_placement_count": blue_summary.get("uprev_known_good_source_placement_count", 0),
                "uprev_known_good_xml_placement_count": blue_summary.get("uprev_known_good_xml_placement_count", 0),
            },
        }
    else:
        bundle = write_preview_bundle(
            target_out,
            effective_stem,
            catalogue,
            resolution,
            rom_bytes=rom_bytes,
            allow_provisional_donor_names=allow_prov,
            allow_provisional_donor_scalings=allow_prov_sc,
            allow_sh7058_consensus=allow_cons,
            separate_const_flat=sep_const,
            protocol_profile=proto,
            skip_trivial=skip_trivial,
            include_scalars=include_scalars,
            strict=strict,
        )

    val_sum = bundle["validation"].get("summary") or {}
    result = {
        "schema": "nissan-sh705x-auto-define-v1",
        "elapsed_seconds": round(time.monotonic() - t0, 3),
        "mode": match_mode,
        "requested_mode": requested_mode,
        "output_type": output_type,
        "tuning_allowed": output_type != "exploratory",
        "flash_eligible": output_type != "exploratory",
        "scan_type": scan_type,
        "address_alias_map": address_alias_details,
        "address_alias_resolution": {
            "stats": alias_stats, "semantic_equivalence_asserted": False, "is_target_proof": False,
        } if address_alias_details is not None else None,
        "flow_mode": flow_mode,
        "rom_input": str(rom_path),
        "decoded_rom_sha256": rom_sha,
        "decoded_rom_size_bytes": len(rom_bytes),
        "metadata": {
            "fid": meta.get("fid"),
            "fid_cpu": meta.get("fid_cpu"),
            "fid_addr_hex": _address_hex(meta["fid_addr"]) if meta.get("fid_addr") else None,
            "aspiration": kb_matches.get("target_aspiration") or "na",
        },
        "kb": {
            "source": kb_source_note,
            "deterministic_id": kb.get("deterministic_id"),
            "summary": kb.get("summary"),
        },
        "scan_summary": {
            "scan_type": scan_type,
            "helper_count": len(helpers),
            "call_count": len(calls),
            "table_candidate_count": len(catalogue.get("candidates") or []),
            "explicit_axis_count": len(catalogue.get("axes") or []),
            "implicit_grid_count": len(catalogue.get("implicit_grids") or {}),
            "scalar_candidate_count": len(scalar_candidates),
            "alias_resolved_arguments": (alias_stats or {}).get("alias_resolved_arguments", 0),
            "unresolved_ram_pointers": (alias_stats or {}).get("unresolved_ram_pointers", 0),
            "alias_extent_rejected": (alias_stats or {}).get("extent_rejected", 0),
        },
        "match_summary": kb_matches.get("summary"),
        "exemplar_selection": kb_matches.get("exemplar_selection"),
        "export_summary": val_sum,
        "validation": {
            "valid": bundle["validation"].get("valid"),
            "error_count": val_sum.get("table_count", 0) and len(bundle["validation"].get("errors") or []),
            "warning_count": len(bundle["validation"].get("warnings") or []),
        },
        "outputs": {
            "xml_path": bundle["xml_path"],
            "provenance_path": bundle.get("provenance_path"),
            "manifest_path": bundle.get("manifest_path"),
            "validation_path": bundle["validation_path"],
            "unresolved_path": bundle["unresolved_path"],
            "hypotheses_path": bundle.get("hypotheses_path"),
            "feedback_template_path": bundle.get("feedback_template_path"),
            "calibration_trace_path": bundle.get("calibration_trace_path"),
            "scan_path": str(scan_path),
            "address_alias_resolution_path": str(alias_resolution_path) if alias_resolution_path else None,
        },
        "axis_isolation_summary": (
            __import__("lib.romtool.axis_isolation", fromlist=["load_axis_isolation_summary"])
            .load_axis_isolation_summary(
                axis_isolation_jsonl,
                static_axis_templates=(kb.get("static_axis_templates") or ()) if isinstance(kb, dict) else (),
            )
            if axis_isolation_jsonl
            else None
        ),
    }
    if output_type == "exploratory":
        result["hypotheses_summary"] = bundle.get("hypotheses_summary") or {}
    if binding_decisions_summary is not None:
        result["table_binding_decisions"] = binding_decisions_summary
    library_report = kb_matches.get("template_library_match_report")
    result["outputs"]["cross_rom_fingerprints_path"] = str(cross_rom_fingerprints_path)
    result["outputs"]["target_inventory_reconciliation_path"] = str(target_inventory_reconciliation_path)
    result["cross_rom_fingerprints"] = {
        "summary": cross_rom_fingerprints.get("summary"),
        "status": cross_rom_fingerprints.get("status"),
        "donor_source_registry": cross_rom_fingerprints.get("donor_source_registry") or {},
        "m4r_function_relationship_context": cross_rom_fingerprints.get("m4r_function_relationship_context") or {},
        "target_inventory_reconciliation": {
            "status": target_inventory_reconciliation.get("status"),
            "corpus_candidate_count": target_inventory_reconciliation.get("corpus_candidate_count", 0),
            "classification_counts": target_inventory_reconciliation.get("classification_counts", {}),
            "verified_target_map_count": target_inventory_reconciliation.get("verified_target_map_count", 0),
            "verified_target_axis_count": target_inventory_reconciliation.get("verified_target_axis_count", 0),
            "reader_rows_with_target_byte_readback_hash": target_inventory_reconciliation.get("reader_rows_with_target_byte_readback_hash", 0),
            "reader_verified_rows_with_scanner_callsite_match": target_inventory_reconciliation.get("reader_verified_rows_with_scanner_callsite_match", 0),
            "reader_verified_rows_without_scanner_callsite_match": target_inventory_reconciliation.get("reader_verified_rows_without_scanner_callsite_match", 0),
            "reader_object_local_crosswalk_count": target_inventory_reconciliation.get("reader_object_local_crosswalk_count", 0),
            "reader_ambiguous_target_offset_count": target_inventory_reconciliation.get("reader_ambiguous_target_offset_count", 0),
            "reader_incomplete_occurrence_set_count": target_inventory_reconciliation.get("reader_incomplete_occurrence_set_count", 0),
            "address_register_source_pins_verified": (
                (target_inventory_reconciliation.get("address_register_source_pins") or {}).get("both_pins_verified", False)
            ),
            "address_register_pin_status": address_register_source_pin.get("pin_status"),
            "address_source_crosswalk_pin_status": address_source_crosswalk_source_pin.get("pin_status"),
        },
        "corpus_first_exact_payload_discovery": {
            "status": (cross_rom_fingerprints.get("corpus_first_exact_payload_discovery") or {}).get("status", "UNAVAILABLE"),
            "candidate_row_count": (cross_rom_fingerprints.get("corpus_first_exact_payload_discovery") or {}).get("candidate_row_count", 0),
            "matched_payload_pattern_count": (cross_rom_fingerprints.get("corpus_first_exact_payload_discovery") or {}).get("matched_payload_pattern_count", 0),
            "target_payload_occurrence_count": (cross_rom_fingerprints.get("corpus_first_exact_payload_discovery") or {}).get("target_payload_occurrence_count", 0),
            "same_fid_candidate_count": (cross_rom_fingerprints.get("corpus_first_exact_payload_discovery") or {}).get("same_fid_candidate_count", 0),
            "candidate_rows_truncated": (cross_rom_fingerprints.get("corpus_first_exact_payload_discovery") or {}).get("candidate_rows_truncated", False),
        },
        "ncfc_near_match_layer": cross_rom_fingerprints.get("ncfc_near_match_layer") or {},
        "federated_structural_corpus": {
            "status": (cross_rom_fingerprints.get("federated_structural_corpus") or {}).get("status", "AVAILABLE"),
            "candidate_geometry_count": (cross_rom_fingerprints.get("federated_structural_corpus") or {}).get("candidate_geometry_count", 0),
            "corpus_match_count": (cross_rom_fingerprints.get("federated_structural_corpus") or {}).get("corpus_match_count", 0),
            "exact_payload_candidate_count": (cross_rom_fingerprints.get("federated_structural_corpus") or {}).get("exact_payload_candidate_count", 0),
            "index_cache_action": (cross_rom_fingerprints.get("federated_structural_corpus") or {}).get("index_cache_action"),
            "external_reference_cohort_summary": (
                (cross_rom_fingerprints.get("federated_structural_corpus") or {}).get("external_reference_cohort_summary") or {}
            ),
            "fid_expected_geometry_by_partition": {
                name: {
                    "expected_geometry_count": part.get("expected_geometry_count", 0),
                    "found_by_scanner_count": part.get("found_by_scanner_count", 0),
                    "not_observed_by_scanner_count": part.get("not_observed_by_scanner_count", 0),
                    "ambiguous_count": part.get("ambiguous_count", 0),
                    "unresolved_target_geometry_count": part.get("unresolved_target_geometry_count", 0),
                }
                for name, part in ((cross_rom_fingerprints.get("federated_structural_corpus") or {}).get("fid_expected_geometry_by_partition") or {}).items()
            },
        },
    }
    if corpus_index_cache_path is not None:
        result["outputs"]["fingerprint_corpus_index_path"] = str(corpus_index_cache_path)
    if library_report is not None:
        library_report_path = target_out / f"{effective_stem}.template_library_matches.json"
        atomic_write_json(library_report_path, library_report)
        result["template_library"] = {
            "summary": library_report.get("summary"),
            "status": library_report.get("status"),
        }
        result["outputs"]["template_library_matches_path"] = str(library_report_path)
    return result


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        description="Automatic RomRaider calibration table definer for Nissan SH705x ROMs"
    )
    ap.add_argument("rom", help="Target ROM path (.bin/.dat/.s19/.hex/.OsirisROM or .zip!member)")
    ap.add_argument("--out-dir", help="Output directory (never CALIBRATIONS/; default out/auto_def/<stem>)")
    ap.add_argument("--stem", help="Output filename stem (default <FID>_<sha8>)")
    ap.add_argument("--kb", default=str(DEFAULT_KB_PATH), help="Compiled Nissan KB path (.json or .json.gz)")
    ap.add_argument("--rebuild-kb", action="store_true", help="Force rebuild of the Nissan KB before scanning")
    ap.add_argument(
        "--mode",
        choices=["conservative", "consensus", "full", "blue-sky"],
        default="consensus",
        help="Semantic promotion tier (default: consensus)",
    )
    ap.add_argument(
        "--output-type",
        choices=["definition", "exploratory"],
        default=None,
        help="Output contract independent of definition mode; blue-sky is a legacy mode alias",
    )
    ap.add_argument(
        "--scan-type",
        choices=["standard", "alias-aware"],
        default="standard",
        help="Address strategy: direct ROM offsets or hash-pinned RAM/ROM alias resolution",
    )
    ap.add_argument(
        "--address-map",
        help="Required hash-pinned RAM/ROM alias map for --scan-type alias-aware",
    )
    ap.add_argument(
        "--flow-mode",
        choices=["bounded", "cfg"],
        default="cfg",
        help="Call extraction flow mode (default: cfg)",
    )
    ap.add_argument("--no-scalars", action="store_true", help="Omit classified 1D scalar tables")
    ap.add_argument(
        "--include-full-raw-backdrop",
        action="store_true",
        help="Compatibility option: append raw single-cell objects selected by the separate Full definition profile; these are not Blue-Sky discoveries.",
    )
    ap.add_argument(
        "--no-payload-duplicate-expansion",
        action="store_true",
        help="Disable the generic exact-payload duplicate placement scan used by Blue-Sky exploratory output.",
    )
    ap.add_argument("--payload-duplicate-min-bytes", type=int, default=16,
                    help="Minimum exact-payload extent length for Blue-Sky duplicate placement discovery.")
    ap.add_argument("--payload-duplicate-min-distinct-values", type=int, default=2,
                    help="Minimum distinct byte values required before exact-payload duplicate placement discovery.")
    ap.add_argument("--payload-duplicate-short-extent-max-bytes", type=int, default=64,
                    help="Apply the short-extent diversity gate below this byte length.")
    ap.add_argument("--payload-duplicate-short-extent-min-distinct-values", type=int, default=4,
                    help="Minimum distinct byte values required for short exact-payload duplicates; use 0 to disable this V2 filter.")
    ap.add_argument("--payload-duplicate-max-matches", type=int, default=128,
                    help="Maximum added duplicate placements per exact payload/geometry pattern.")
    ap.add_argument("--skip-trivial", action="store_true", help="Route <=2-distinct-byte surfaces to unresolved report")
    ap.add_argument("--exemplar-index", help="Optional external exemplar index (.json or .json.gz)")
    ap.add_argument(
        "--axis-isolation-jsonl",
        help="Optional axis_isolation.jsonl from context_aware_scantool for structural binding provenance (non-promoting).",
    )
    ap.add_argument(
        "--table-binding-decisions",
        help="Optional table_binding_decisions.json (sh705x-table-binding-decisions-v1) that authoritatively controls axis binding consumption.",
    )
    ap.add_argument(
        "--aspiration",
        choices=["auto", "na", "fi"],
        default="auto",
        help="Target ROM aspiration profile for NA/FI donor separation (default: auto)",
    )
    ap.add_argument("--no-strict", action="store_true", help="Write bundle even if XML validation reports errors")
    ap.add_argument("--json", action="store_true", help="Print full JSON result summary")
    args = ap.parse_args(argv)

    res = auto_define_rom(
        args.rom,
        out_dir=args.out_dir,
        stem=args.stem,
        kb_path=args.kb,
        rebuild_kb=args.rebuild_kb,
        mode=args.mode,
        output_type=args.output_type,
        flow_mode=args.flow_mode,
        scan_type=args.scan_type,
        address_map_path=args.address_map,
        include_scalars=not args.no_scalars,
        skip_trivial=args.skip_trivial,
        exemplar_index_path=args.exemplar_index,
        aspiration=args.aspiration,
        strict=not args.no_strict,
        include_full_raw_backdrop=args.include_full_raw_backdrop,
        payload_duplicate_expansion=not args.no_payload_duplicate_expansion,
        payload_duplicate_min_bytes=args.payload_duplicate_min_bytes,
        payload_duplicate_min_distinct_values=args.payload_duplicate_min_distinct_values,
        payload_duplicate_short_extent_max_bytes=args.payload_duplicate_short_extent_max_bytes,
        payload_duplicate_short_extent_min_distinct_values=args.payload_duplicate_short_extent_min_distinct_values,
        payload_duplicate_max_matches=args.payload_duplicate_max_matches,
        axis_isolation_jsonl=args.axis_isolation_jsonl,
        table_binding_decisions=args.table_binding_decisions,
    )
    if args.json:
        print(json.dumps(res, indent=2, sort_keys=True))
    else:
        meta = res["metadata"]
        ms = res["match_summary"]
        es = res["export_summary"]
        print(
            f"[{res['mode']}] {Path(res['rom_input']).name} "
            f"(FID={meta.get('fid') or 'UNKNOWN'}, CPU={meta.get('fid_cpu') or 'SH705x'}, "
            f"ASP={str(meta.get('aspiration') or 'na').upper()}) "
            f"-> {es.get('table_count', 0)} tables ({es.get('axis_count', 0)} axes), "
            f"verified={ms.get('target_verified_count', 0)}, "
            f"consensus={ms.get('sh7058_consensus_count', 0)}, "
            f"provisional={ms.get('provisional_lead_count', 0)}, "
            f"axes_resolved={ms.get('resolved_axis_vector_count', 0)}, "
            f"scalars_resolved={ms.get('resolved_scalar_count', 0)}, "
            f"fi_blocked={ms.get('juke_fi_blocked_count', 0)}, "
            f"valid={res['validation']['valid']} ({res['elapsed_seconds']}s)"
        )
        print(f"XML: {res['outputs']['xml_path']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
