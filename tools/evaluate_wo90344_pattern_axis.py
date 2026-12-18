#!/usr/bin/env python3
"""Controlled reproducible benchmark and calibration evaluator for WO90344.

Executes controlled same-image scantool runs across:
- EL19A (`VERSA f501.bin`) with helper-first (bounded/CFG), pattern-first,
  and hybrid (bounded/CFG);
- EM43A (`EVIDENCE/osiris/EM43A.OsirisROM.romdata.bin`) with helper-first
  (bounded/CFG + alias), pattern-first (no-alias vs alias), and hybrid (CFG + alias);
- Cross-ROM pattern vector correspondence (`EL19A` vs `EM43A` CLI run and
  `EL19A` 59 ROM_AXIS vs `M4R` 574 donor AXIS_PTS).

All benchmark evaluation labels are joined strictly AFTER discovery. Held-out
SH705x portability remains explicitly UNVERIFIED because no independent held-out
SH705x ROM with paired axis ground truth is present in this workspace.
"""
from __future__ import annotations

import argparse
import csv
import gc
import gzip
import hashlib
import json
import shutil
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Set, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lib.romtool.pattern_axis_discovery import (  # noqa: E402
    CORRESPONDENCE_CLASSES,
    classify_cross_rom_vector_correspondence,
    normalize_storage_type,
)

EL19A_ROM = Path("VERSA f501.bin")
EL19A_AXES_JSONL = Path("EVIDENCE/EL19A_AXIS_COMPLETION/curve_axis_vectors_v1.jsonl")
EM43A_ROM = Path("EVIDENCE/osiris/EM43A.OsirisROM.romdata.bin")
EM43A_ALIAS = Path("EVIDENCE/osiris/EM43A_RAM_ROM_ALIAS_MAP_2026-12-01.json")
EM43A_ANCHORS = Path("EVIDENCE/EM43A_SCANNER_CALIBRATION_ANCHORS_V1.json")
M4R_CATALOGUE = Path("EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP/m4r_axis_catalogue_v1.tsv.gz")
SCANTOOL = Path("tools/context_aware_scantool.py")

# V1 is retained as historical evidence; this evaluator writes the corrected V2 contract.
OUT_JSON = Path("EVIDENCE/WO90344_PATTERN_FIRST_AXIS_BENCHMARK_V2.json")
OUT_MD = Path("EVIDENCE/WO90344_PATTERN_FIRST_AXIS_BENCHMARK_V2.md")

_PREVIOUS_RUN_ELAPSED: Dict[str, float] = {}

TOOL_FILES = (
    Path("lib/romtool/pattern_axis_discovery.py"),
    Path("lib/romtool/context_scan.py"),
    Path("tools/context_aware_scantool.py"),
    Path("tools/evaluate_wo90344_pattern_axis.py"),
)

# These tools run inside the scan process and are recorded in run manifests.
SCAN_TOOL_KEYS = (
    "pattern_axis_discovery",
    "context_scan",
    "context_aware_scantool",
)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _expected_scan_tool_pins() -> Dict[str, str]:
    return {p.stem: _sha256_file(ROOT / p) for p in TOOL_FILES if p.stem in SCAN_TOOL_KEYS}


def _arg_value(args: Sequence[str], flag: str, default: Optional[str] = None) -> Optional[str]:
    try:
        index = list(args).index(flag)
    except ValueError:
        return default
    return str(args[index + 1]) if index + 1 < len(args) else default


def _required_scan_tool_keys(args: Sequence[str]) -> Set[str]:
    strategy = _arg_value(args, "--scan-strategy", "helper-first")
    required = {"context_scan", "context_aware_scantool"}
    if strategy in ("pattern-first", "hybrid"):
        required.add("pattern_axis_discovery")
    return required


def _slice_integrity_matches(slice_path: Path) -> bool:
    sidecar = Path(str(slice_path) + ".sha256")
    if not slice_path.is_file() or not sidecar.is_file():
        return False
    try:
        expected = sidecar.read_text(encoding="utf-8").strip().lower()
        return bool(expected) and _sha256_file(slice_path).lower() == expected
    except OSError:
        return False


def _compare_run_dependency_identity(args: Sequence[str], work_dir: Path) -> Optional[dict[str, Any]]:
    raw = _arg_value(args, "--compare-run-dir")
    if not raw:
        return None
    compare_dir = Path(raw)
    if not compare_dir.is_absolute():
        compare_dir = (ROOT / compare_dir).resolve()
    required = ("run_manifest.json", "catalogue.json", "scan_export.json")
    if compare_dir.is_dir() and all((compare_dir / name).is_file() for name in required):
        return {
            "source": "run_bundle",
            "files": {name: _sha256_file(compare_dir / name) for name in required},
        }
    # Cohort runs can prune scan directories after extracting compact slices.
    # A validated dependency slice preserves the three inputs used by the scanner diff.
    dependency_slice = work_dir / f"{compare_dir.name}.slice.json"
    if dependency_slice.is_file() and _slice_integrity_matches(dependency_slice):
        try:
            payload = _load_json(dependency_slice)
            hashes = payload.get("artifact_hashes") or {}
            required_keys = {
                "run_manifest.json": "run_manifest_sha256",
                "catalogue.json": "catalogue_sha256",
                "scan_export.json": "scan_export_sha256",
            }
            if payload.get("cache_identity_sha256") and all(hashes.get(k) for k in required_keys.values()):
                return {
                    "source": "validated_dependency_slice",
                    "cache_identity_sha256": payload["cache_identity_sha256"],
                    "files": {name: hashes[key] for name, key in required_keys.items()},
                }
        except (OSError, ValueError, TypeError):
            pass
    return {"source": "unavailable", "path": str(compare_dir)}


def _build_run_cache_identity_sha256(
    name: str,
    args: Sequence[str],
    work_dir: Path,
    keep_addrs: Optional[Set[int]],
    keep_vec_ids: bool,
    keep_cross_corr: bool,
) -> str:
    input_paths = (
        EL19A_ROM, EL19A_AXES_JSONL, EM43A_ROM,
        EM43A_ALIAS, EM43A_ANCHORS, M4R_CATALOGUE,
    )
    argument_file_inputs: Dict[str, str] = {}
    path_flags = {"--rom", "--address-map", "--calibration-anchors", "--compare-rom", "--compare-address-map"}
    for index, value in enumerate(args):
        if str(value) not in path_flags or index + 1 >= len(args):
            continue
        raw_path = Path(str(args[index + 1]))
        resolved_path = raw_path if raw_path.is_absolute() else ROOT / raw_path
        argument_file_inputs[str(value) + ":" + str(raw_path)] = (
            _sha256_file(resolved_path) if resolved_path.is_file() else "MISSING"
        )
    identity = {
        "schema": "wo90344-run-cache-identity-v2",
        "run_name": name,
        "arguments": [str(value) for value in args],
        "inputs": {str(path): _sha256_file(ROOT / path) for path in input_paths},
        "argument_file_inputs": argument_file_inputs,
        "tool_sources": {str(path): _sha256_file(ROOT / path) for path in TOOL_FILES},
        "compare_run_dependency": _compare_run_dependency_identity(args, work_dir),
        "keep_addrs": sorted(keep_addrs) if keep_addrs is not None else None,
        "keep_vec_ids": bool(keep_vec_ids),
        "keep_cross_corr": bool(keep_cross_corr),
        "environment": {"python_version": sys.version, "platform": sys.platform},
    }
    encoded = json.dumps(identity, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _manifest_tool_sources_match_files(manifest: Mapping[str, Any]) -> bool:
    rows = manifest.get("tool_sources")
    if not isinstance(rows, list) or not rows:
        return False
    for row in rows:
        if not isinstance(row, Mapping):
            return False
        required = bool(row.get("required"))
        availability = row.get("availability_state")
        raw_path = str(row.get("path") or "")
        expected = str(row.get("observed_sha256") or "").lower()
        if availability != "available" or not raw_path or not expected:
            if required:
                return False
            continue
        source_path = Path(raw_path)
        if not source_path.is_absolute():
            source_path = ROOT / source_path
        try:
            if not source_path.is_file() or _sha256_file(source_path).lower() != expected:
                return False
        except OSError:
            return False
    return True


def _cache_slice_is_reusable(
    payload: Mapping[str, Any],
    expected_cache_identity_sha256: str,
    expected_tool_pins: Mapping[str, str],
    required_tool_keys: Set[str],
) -> bool:
    if payload.get("cache_identity_sha256") != expected_cache_identity_sha256:
        return False
    if payload.get("run_status") != "success" or payload.get("exit_status") != 0:
        return False
    hashes = payload.get("artifact_hashes") or {}
    required_hashes = (
        "run_manifest_sha256", "catalogue_sha256",
        "evidence_dossier_sha256", "scan_export_sha256",
    )
    if not all(hashes.get(key) for key in required_hashes):
        return False
    manifest = payload.get("manifest") or {}
    if not _manifest_tool_sources_match_files(manifest):
        return False
    strategy = ((manifest.get("stages") or {}).get("scan") or {}).get("scan_strategy")
    if strategy in ("pattern-first", "hybrid") and not (
        hashes.get("pattern_axis_discovery_sha256")
        and hashes.get("table_binding_decisions_sha256")
    ):
        return False
    scan_pins = payload.get("scan_time_tool_pins") or {}
    manifest_scan_pins = _manifest_scan_tool_pins(manifest)
    return all(
        scan_pins.get(key) == expected_tool_pins.get(key)
        and manifest_scan_pins.get(key) == expected_tool_pins.get(key)
        for key in required_tool_keys
    )


def _scan_bundle_is_reusable(
    args: Sequence[str],
    out_dir: Path,
    expected_tool_pins: Mapping[str, str],
) -> bool:
    manifest_path = out_dir / "run_manifest.json"
    required_names = {"catalogue.json", "evidence_dossier.json", "scan_export.json"}
    strategy = _arg_value(args, "--scan-strategy", "helper-first")
    if strategy in ("pattern-first", "hybrid"):
        required_names.update({"pattern_axis_discovery.json", "table_binding_decisions.json"})
    if _arg_value(args, "--compare-rom"):
        required_names.add("cross_rom_vector_correspondence.json")
    if not manifest_path.is_file() or any(not (out_dir / name).is_file() for name in required_names):
        return False
    try:
        manifest = _load_json(manifest_path)
        if manifest.get("run_status") != "success" or manifest.get("exit_status") != 0:
            return False
        if not _manifest_tool_sources_match_files(manifest):
            return False
        expected_command = [str(value) for value in (*args, "--out-dir", str(out_dir))]
        actual_command = manifest.get("command_line") or []
        if actual_command[1:] != expected_command:
            return False
        rom_raw = _arg_value(args, "--rom")
        if not rom_raw:
            return False
        rom_path = Path(rom_raw)
        if not rom_path.is_absolute():
            rom_path = ROOT / rom_path
        target = manifest.get("target") or {}
        if str(target.get("container_sha256") or "").lower() != _sha256_file(rom_path).lower():
            return False
        scan_pins = _manifest_scan_tool_pins(manifest)
        if any(scan_pins.get(key) != expected_tool_pins.get(key) for key in _required_scan_tool_keys(args)):
            return False
        scan_stage = (manifest.get("stages") or {}).get("scan") or {}
        if scan_stage.get("scan_strategy") != strategy:
            return False
        flow_mode = _arg_value(args, "--helper-call-flow-mode")
        if flow_mode is not None and scan_stage.get("helper_call_flow_mode") != flow_mode:
            return False
        artifact_rows = manifest.get("artifacts") or []
        artifact_pins = {
            Path(str(row.get("path") or row.get("name") or "")).name: str(row.get("sha256") or "").lower()
            for row in artifact_rows if isinstance(row, Mapping)
        }
        for name in required_names:
            expected_sha = artifact_pins.get(name)
            artifact_path = out_dir / name
            if not expected_sha or not artifact_path.is_file():
                return False
            if _sha256_file(artifact_path).lower() != expected_sha:
                return False
    except (OSError, ValueError, TypeError, KeyError):
        return False
    return True


def _normalize_path_text(value: Any) -> str:
    return str(value or "").replace("\\", "/")


def _report_safe_tool_path(value: Any) -> str:
    norm = _normalize_path_text(value)
    marker = "/EL19A-/"
    if marker in norm:
        return norm.split(marker, 1)[1]
    marker_ci = norm.lower().rfind("/el19a-/")
    if marker_ci >= 0:
        return norm[marker_ci + len("/EL19A-/"):]
    return norm.rsplit("/", 1)[-1]


def _manifest_tool_source_rows(manifest: Mapping[str, Any]) -> List[dict[str, Any]]:
    rows: List[dict[str, Any]] = []
    for row in manifest.get("tool_sources") or ():
        rows.append({
            "source_id": row.get("source_id"),
            "path": _report_safe_tool_path(row.get("path")),
            "sha256": row.get("observed_sha256"),
            "size_bytes": row.get("size_bytes"),
        })
    return sorted(rows, key=lambda r: (str(r.get("path") or ""), str(r.get("source_id") or "")))


def _manifest_scan_tool_pins(manifest: Mapping[str, Any]) -> Dict[str, Optional[str]]:
    wanted = {
        p.stem: _normalize_path_text(str(p))
        for p in TOOL_FILES
        if p.stem in SCAN_TOOL_KEYS
    }
    rows = manifest.get("tool_sources") or ()
    pins: Dict[str, Optional[str]] = {}
    for key, rel in wanted.items():
        found: Optional[Mapping[str, Any]] = None
        for row in rows:
            row_path = _normalize_path_text(row.get("path"))
            if row_path == rel or row_path.endswith("/" + rel):
                found = row
                break
        pins[key] = (str(found.get("observed_sha256")) if found and found.get("observed_sha256") else None)
    return pins


def _build_run_source_state(
    runs: Mapping[str, Mapping[str, Any]],
    tool_pins: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    per_run: Dict[str, Any] = {}
    mismatched_tools: Dict[str, dict[str, Any]] = {}
    affected_runs: List[str] = []
    for name, run in runs.items():
        manifest = run.get("manifest") or {}
        scan_pins = _manifest_scan_tool_pins(manifest)
        mismatches = [
            key for key in SCAN_TOOL_KEYS
            if scan_pins.get(key) is not None
            and scan_pins.get(key) != ((tool_pins.get(key) or {}).get("sha256"))
        ]
        if scan_pins.get("context_aware_scantool") is None:
            mismatches.append("context_aware_scantool")
        if mismatches:
            affected_runs.append(name)
            for key in mismatches:
                entry = mismatched_tools.setdefault(key, {
                    "path": (tool_pins.get(key) or {}).get("path"),
                    "report_tool_pin_sha256": (tool_pins.get(key) or {}).get("sha256"),
                    "scan_time_sha256s": [],
                    "affected_runs": [],
                })
                scan_sha = scan_pins.get(key)
                if scan_sha is None:
                    scan_sha = "MISSING_FROM_RUN_MANIFEST"
                if scan_sha not in entry["scan_time_sha256s"]:
                    entry["scan_time_sha256s"].append(scan_sha)
                entry["affected_runs"].append(name)
        per_run[name] = {
            "scan_time_tool_pins": scan_pins,
            "matches_report_tool_pins": not mismatches,
            "mismatched_report_tools": mismatches,
            "manifest_tool_sources": _manifest_tool_source_rows(manifest),
        }
    all_match = not affected_runs
    note = (
        "Every saved run manifest records the same scan-time hashes as the current report tool pins."
        if all_match
        else (
            "Saved run manifests record scan-time tool hashes that differ from the current report tool pins. "
            "Saved scan artifacts were not regenerated with the current tools. "
            "The report tool pins identify the current evaluation source, while scan_time_tool_pins and "
            "manifest_tool_sources record the true source state of the saved runs."
        )
    )
    return {
        "schema": "wo90344-run-source-state-v1",
        "all_runs_match_report_tool_pins": all_match,
        "runs_with_mismatch": affected_runs,
        "mismatched_tools": mismatched_tools,
        "reconciliation_note": note,
        "per_run": per_run,
    }


def _int_addr(value: Any) -> Optional[int]:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    s = str(value).strip()
    if not s:
        return None
    try:
        return int(s, 16 if s.lower().startswith("0x") else 10)
    except ValueError:
        return None


def _shape_hint_from_values(values: Sequence[float]) -> str:
    if len(values) < 2:
        return "too_short"
    if len(set(values)) == 1:
        return "constant_flat"
    diffs = [values[i + 1] - values[i] for i in range(len(values) - 1)]
    if all(d > 0 for d in diffs):
        return "strictly_increasing"
    if all(d < 0 for d in diffs):
        return "strictly_decreasing"
    if all(d >= 0 for d in diffs):
        return "non_strict_increasing"
    if all(d <= 0 for d in diffs):
        return "non_strict_decreasing"
    return "non_monotonic_control"


def _compact_pattern_doc(
    pdoc: Optional[Mapping[str, Any]],
    *,
    keep_addrs: Optional[Set[int]] = None,
    keep_vec_ids: bool = False,
) -> Optional[dict[str, Any]]:
    if not isinstance(pdoc, Mapping):
        return None
    vecs = pdoc.get("vectors") or []
    vec_id_sha_digest = None
    if keep_vec_ids:
        h = hashlib.sha256()
        for vid, psha in sorted((str(v["vector_id"]), str(v["payload_sha256"])) for v in vecs):
            h.update(f"{vid}\t{psha}\n".encode("utf-8"))
        vec_id_sha_digest = h.hexdigest()
    if keep_addrs is not None:
        filtered_vecs = [v for v in vecs if _int_addr(v.get("address")) in keep_addrs]
        assoc = pdoc.get("associations") or {}
        filtered_edges = [
            e for e in (assoc.get("edges") or [])
            if _int_addr(e.get("vector_address")) in keep_addrs
        ]
        filtered_recs = [
            r for r in (pdoc.get("axis_isolation_records") or [])
            if _int_addr((r.get("raw_vector") or {}).get("address")) in keep_addrs
        ]
    else:
        filtered_vecs = []
        assoc = pdoc.get("associations") or {}
        filtered_edges = []
        filtered_recs = []

    compact = {
        "summary": pdoc.get("summary") or {},
        "region_coverage": pdoc.get("region_coverage") or {},
        "provider_comparison": pdoc.get("provider_comparison") or {},
        "table_binding_decisions_summary": pdoc.get("table_binding_decisions_summary") or {},
        "target_local_table_candidate_summary": pdoc.get("target_local_table_candidate_summary") or {},
        "associations": {
            "summary": assoc.get("summary") or {},
            "extraction_diagnostics": assoc.get("extraction_diagnostics") or {},
            "edges": filtered_edges,
        },
        "vectors": filtered_vecs,
        "axis_isolation_records": filtered_recs,
    }
    if vec_id_sha_digest is not None:
        compact["_vector_id_sha_digest"] = vec_id_sha_digest
    return compact


def _extract_run_slice_payload(
    *,
    name: str,
    repro_cmd: str,
    elapsed: float,
    reused: bool,
    cli_summary: Optional[Mapping[str, Any]],
    out_dir: Path,
    keep_addrs: Optional[Set[int]],
    keep_vec_ids: bool,
    keep_cross_corr: bool,
    cache_identity_sha256: str,
) -> dict[str, Any]:
    manifest_path = out_dir / "run_manifest.json"
    catalogue_path = out_dir / "catalogue.json"
    dossier_path = out_dir / "evidence_dossier.json"
    pattern_path = out_dir / "pattern_axis_discovery.json"
    diff_path = out_dir / "scan_diff.json"
    cross_corr_path = out_dir / "cross_rom_vector_correspondence.json"
    decisions_path = out_dir / "table_binding_decisions.json"

    manifest = _load_json(manifest_path)
    summary_src = dict(cli_summary) if isinstance(cli_summary, Mapping) else {
        "run_status": manifest.get("run_status"),
        "exit_status": manifest.get("exit_status"),
    }
    catalogue = _load_json(catalogue_path)
    raw_pattern_doc = _load_json(pattern_path) if pattern_path.exists() else None
    pattern_doc = _compact_pattern_doc(
        raw_pattern_doc,
        keep_addrs=keep_addrs,
        keep_vec_ids=keep_vec_ids,
    )
    del raw_pattern_doc
    diff_doc = _load_json(diff_path) if diff_path.exists() else None
    cross_corr_doc = (
        _load_json(cross_corr_path)
        if (keep_cross_corr and cross_corr_path.exists())
        else None
    )
    decisions_doc = _load_json(decisions_path) if decisions_path.exists() else {}
    decision_rows = list(decisions_doc.get("decisions") or ())
    if keep_addrs is not None:
        decision_rows = [
            row for row in decision_rows
            if _int_addr((row.get("vector_candidate") or {}).get("address")) in keep_addrs
        ]
    else:
        decision_rows = []

    hashes = {
        "run_manifest_sha256": _sha256_file(manifest_path),
        "catalogue_sha256": _sha256_file(catalogue_path),
        "evidence_dossier_sha256": _sha256_file(dossier_path),
        "scan_export_sha256": _sha256_file(out_dir / "scan_export.json"),
        "pattern_axis_discovery_sha256": _sha256_file(pattern_path) if pattern_path.exists() else None,
        "scan_diff_sha256": _sha256_file(diff_path) if diff_path.exists() else None,
        "cross_rom_vector_correspondence_sha256": _sha256_file(cross_corr_path) if cross_corr_path.exists() else None,
        "table_binding_decisions_sha256": _sha256_file(decisions_path) if decisions_path.exists() else None,
    }
    return {
        "run_name": name,
        "reproduction_command": repro_cmd,
        "elapsed_seconds": elapsed,
        "reused_existing_artifacts": reused,
        "run_status": summary_src.get("run_status"),
        "exit_status": summary_src.get("exit_status"),
        "artifact_hashes": hashes,
        "cache_identity_sha256": cache_identity_sha256,
        "manifest": manifest,
        "scan_time_tool_pins": _manifest_scan_tool_pins(manifest),
        "catalogue": catalogue,
        "pattern_doc": pattern_doc,
        "table_binding_decisions": decision_rows,
        "table_binding_decisions_summary": dict(decisions_doc.get("summary") or {}),
        "diff_doc": diff_doc,
        "cross_corr_doc": cross_corr_doc,
    }


def _run_scantool(
    name: str,
    args: Sequence[str],
    out_dir: Path,
    work_dir: Path,
    reuse_existing: bool = False,
    keep_addrs: Optional[Set[int]] = None,
    keep_vec_ids: bool = False,
    keep_cross_corr: bool = False,
) -> dict[str, Any]:
    slice_path = work_dir / f"{name}.slice.json"
    expected_tool_pins = _expected_scan_tool_pins()
    required_tool_keys = _required_scan_tool_keys(args)
    cache_identity_sha256 = _build_run_cache_identity_sha256(
        name, args, work_dir, keep_addrs, keep_vec_ids, keep_cross_corr
    )

    if reuse_existing and slice_path.is_file():
        try:
            cached_slice = _load_json(slice_path) if _slice_integrity_matches(slice_path) else {}
        except (OSError, ValueError, TypeError):
            cached_slice = {}
        if _cache_slice_is_reusable(
            cached_slice, cache_identity_sha256, expected_tool_pins, required_tool_keys
        ):
            print(f"[wo90344] validated cached slice {slice_path.name}", file=sys.stderr, flush=True)
            return cached_slice
        print(
            f"[wo90344] rejected stale/unpinned cached slice {slice_path.name}; regenerating",
            file=sys.stderr,
            flush=True,
        )
        slice_path.unlink(missing_ok=True)
        Path(str(slice_path) + ".sha256").unlink(missing_ok=True)

    out_dir.parent.mkdir(parents=True, exist_ok=True)
    required_existing = (
        out_dir / "run_manifest.json",
        out_dir / "catalogue.json",
        out_dir / "evidence_dossier.json",
        out_dir / "scan_export.json",
    )
    reused = False
    elapsed = 0.0
    cli_summary: Optional[dict[str, Any]] = None

    if reuse_existing and all(p.is_file() for p in required_existing) and _scan_bundle_is_reusable(
        args, out_dir, expected_tool_pins
    ):
        reused = True
    else:
        # A pre-existing directory without a matching identity-pinned manifest is untrusted.
        # Remove it before scanning so stale and partial artifacts cannot be mixed.
        if out_dir.exists():
            shutil.rmtree(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        cmd = [sys.executable, str(SCANTOOL), *args, "--out-dir", str(out_dir)]
        t0 = time.monotonic()
        proc = subprocess.run(
            cmd, cwd=str(ROOT), capture_output=True, text=True, check=False, timeout=600
        )
        elapsed = round(time.monotonic() - t0, 3)
        if proc.returncode != 0:
            raise RuntimeError(
                f"Run {name!r} failed (rc={proc.returncode}):"
                f"\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
            )
        try:
            cli_summary = json.loads(proc.stdout)
        except json.JSONDecodeError as exc:
            raise RuntimeError(
                f"Run {name!r} returned success without valid JSON summary: {exc}\n"
                f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
            ) from exc
        if not _scan_bundle_is_reusable(args, out_dir, expected_tool_pins):
            raise RuntimeError(
                f"Run {name!r} exited 0 but its emitted bundle failed identity/artifact validation; "
                "no cache slice or benchmark result was accepted."
            )

    rel_args = []
    for a in args:
        try:
            p = Path(a)
            if p.is_absolute() and work_dir in p.parents:
                rel_args.append("<work_dir>/" + str(p.relative_to(work_dir)))
            else:
                rel_args.append(a)
        except Exception:
            rel_args.append(a)
    repro_cmd = "python3 tools/context_aware_scantool.py " + " ".join(
        f'"{x}"' if " " in x else x for x in (*rel_args, "--out-dir", f"<out_dir>/{name}")
    )
    if reused:
        elapsed = round(float(_PREVIOUS_RUN_ELAPSED.get(name, 0.0)), 3)

    # Parse the large pattern artifact in a short-lived child; the compact slice is
    # tied to exact source/input/configuration identity, not merely to its filename.
    spec = {
        "name": name,
        "repro_cmd": repro_cmd,
        "elapsed": elapsed,
        "reused": reused,
        "cli_summary": cli_summary,
        "out_dir": str(out_dir),
        "slice_path": str(slice_path),
        "keep_addrs": sorted(keep_addrs) if keep_addrs is not None else None,
        "keep_vec_ids": bool(keep_vec_ids),
        "keep_cross_corr": bool(keep_cross_corr),
        "cache_identity_sha256": cache_identity_sha256,
    }
    spec_path = work_dir / f"{name}.extract_spec.json"
    spec_path.write_text(json.dumps(spec), encoding="utf-8")
    try:
        ext_proc = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), "--internal-extract-slice", str(spec_path)],
            cwd=str(ROOT), capture_output=True, text=True, check=False, timeout=180
        )
        if ext_proc.returncode != 0:
            raise RuntimeError(
                f"Slice extraction for {name!r} failed (rc={ext_proc.returncode}):\n{ext_proc.stderr}"
            )
    finally:
        spec_path.unlink(missing_ok=True)

    result = _load_json(slice_path)
    if not _slice_integrity_matches(slice_path) or not _cache_slice_is_reusable(
        result, cache_identity_sha256, expected_tool_pins, required_tool_keys
    ):
        raise RuntimeError(f"Run {name!r} produced a slice that failed its post-extraction identity check.")
    print(f"[wo90344] {name} done in {elapsed}s (reused={reused})", file=sys.stderr, flush=True)
    return result


def _extract_run_metrics(run: Mapping[str, Any], tool_pins: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    cat = run["catalogue"]
    manifest = run["manifest"]
    pdoc = run["pattern_doc"]
    diff = run["diff_doc"]
    scan_pins = _manifest_scan_tool_pins(manifest)
    tool_mismatches = [
        key for key in SCAN_TOOL_KEYS
        if scan_pins.get(key) is not None
        and scan_pins.get(key) != ((tool_pins.get(key) or {}).get("sha256"))
    ]
    if scan_pins.get("context_aware_scantool") is None:
        tool_mismatches.append("context_aware_scantool")

    helper_axes = cat.get("axes") or []
    candidates = cat.get("candidates") or []
    observations = cat.get("observations") or []
    cfg_cov = (manifest.get("stages") or {}).get("scan") or {}
    alias_stage = (manifest.get("stages") or {}).get("address_alias_resolution") or {}

    base_summary = {
        "run_name": run["run_name"],
        "reproduction_command": run["reproduction_command"],
        "elapsed_seconds": run["elapsed_seconds"],
        "reused_existing_artifacts": bool(run.get("reused_existing_artifacts")),
        "scan_strategy": cfg_cov.get("scan_strategy") or "helper-first",
        "helper_call_flow_mode": cfg_cov.get("helper_call_flow_mode"),
        "address_alias_status": alias_stage.get("status"),
        "helper_count": cfg_cov.get("helper_count", 0),
        "call_count": cfg_cov.get("call_count", 0),
        "candidate_root_count": len(candidates),
        "helper_observation_count": len(observations),
        "helper_axis_count": len(helper_axes),
        "implicit_grid_count": len(cat.get("implicit_grids") or {}),
        "direct_reader_candidate_count": len(cat.get("direct_reader_candidates") or []),
        "artifact_hashes": run["artifact_hashes"],
        "scan_time_tool_pins": scan_pins,
        "scan_time_tool_pins_match_report": not tool_mismatches,
        "scan_time_tool_pin_mismatches": tool_mismatches,
    }

    if isinstance(pdoc, Mapping):
        ps = pdoc.get("summary") or {}
        rc = pdoc.get("region_coverage") or {}
        assoc_s = (pdoc.get("associations") or {}).get("summary") or {}
        pcmp = pdoc.get("provider_comparison") or {}
        base_summary["pattern_discovery_summary"] = {
            "total_vectors_emitted": ps.get("total_vectors_emitted", 0),
            "unique_raw_payload_count": ps.get("unique_raw_payload_count", 0),
            "unique_start_address_count": ps.get("unique_start_address_count", 0),
            "counts_by_pattern_class": dict(ps.get("counts_by_pattern_class") or {}),
            "counts_by_plausibility_tier": dict(ps.get("counts_by_plausibility_tier") or {}),
            "counts_by_element_type": dict(ps.get("counts_by_element_type") or {}),
            "counts_by_stored_order": dict(ps.get("counts_by_stored_order") or {}),
            "region_coverage": {
                "rom_size_bytes": rc.get("rom_size_bytes"),
                "scanned_bytes": rc.get("scanned_bytes"),
                "excluded_bytes": rc.get("excluded_bytes"),
                "unknown_bytes": rc.get("unknown_bytes"),
                "unsupported_bytes": rc.get("unsupported_bytes"),
                "region_counts": dict(rc.get("region_counts") or {}),
            },
            "association_summary": dict(assoc_s),
            "provider_comparison": dict(pcmp),
            "table_binding_decisions_summary": dict(pdoc.get("table_binding_decisions_summary") or {}),
            "target_local_table_candidate_summary": dict((pdoc.get("target_local_table_candidate_summary") or {}).get("summary") or {}),
            "extraction_diagnostics": dict((pdoc.get("associations") or {}).get("extraction_diagnostics") or {}),
            "review_load_note": "Unreviewed pattern vectors and association edges are candidate review-load proxies, not false-positive rates.",
        }
    else:
        base_summary["pattern_discovery_summary"] = None

    if isinstance(diff, Mapping):
        base_summary["scan_diff_summary"] = dict(diff.get("summary") or {})
    else:
        base_summary["scan_diff_summary"] = None

    return base_summary


def _summarize_binding_decisions(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    counts = Counter(str(row.get("disposition") or "abstained") for row in rows)
    dispositions = ("accepted", "provisional", "ambiguous", "rejected", "abstained")
    return {
        "decision_row_count": len(rows),
        "disposition_row_counts": {key: int(counts[key]) for key in dispositions},
        "has_accepted_decision": counts["accepted"] > 0,
        "has_provisional_decision": counts["provisional"] > 0,
        "has_ambiguous_decision": counts["ambiguous"] > 0,
        "has_rejected_decision": counts["rejected"] > 0,
        "has_abstained_decision": counts["abstained"] > 0,
    }


def _evaluate_el19a(
    runs: Mapping[str, Mapping[str, Any]],
    rom_axes: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    # Build per-run lookup indexes after discovery completes.
    run_order = [
        "el19a_helper_bounded",
        "el19a_helper_cfg",
        "el19a_pattern_first",
        "el19a_hybrid_bounded",
        "el19a_hybrid_cfg",
    ]
    per_run_eval: Dict[str, Any] = {}
    run_indexes: Dict[str, dict[str, Any]] = {}

    for rname in run_order:
        cat = runs[rname]["catalogue"]
        pdoc = runs[rname]["pattern_doc"]
        h_axes = cat.get("axes") or []
        p_vecs = (pdoc or {}).get("vectors") or []
        p_edges = ((pdoc or {}).get("associations") or {}).get("edges") or []

        h_exact: Dict[Tuple[int, str, int], List[Mapping[str, Any]]] = {}
        h_by_addr: Dict[int, List[Mapping[str, Any]]] = {}
        for ax in h_axes:
            addr = _int_addr(ax.get("address"))
            stype = normalize_storage_type(ax.get("axis_type") or ax.get("type"))
            cnt = _int_addr(ax.get("count"))
            if addr is None:
                continue
            h_by_addr.setdefault(addr, []).append(ax)
            if stype and cnt is not None:
                h_exact.setdefault((addr, stype, cnt), []).append(ax)

        p_exact: Dict[Tuple[int, str, int], List[Mapping[str, Any]]] = {}
        p_by_addr: Dict[int, List[Mapping[str, Any]]] = {}
        for vec in p_vecs:
            addr = _int_addr(vec.get("address"))
            stype = normalize_storage_type(vec.get("element_type"))
            cnt = _int_addr(vec.get("count"))
            if addr is None:
                continue
            p_by_addr.setdefault(addr, []).append(vec)
            if stype and cnt is not None:
                p_exact.setdefault((addr, stype, cnt), []).append(vec)

        edges_by_vec_tuple: Dict[Tuple[int, str, int], List[Mapping[str, Any]]] = {}
        for edge in p_edges:
            va = _int_addr(edge.get("vector_address"))
            vt = normalize_storage_type(edge.get("vector_element_type"))
            vc = _int_addr(edge.get("vector_count"))
            if va is not None and vt and vc is not None:
                edges_by_vec_tuple.setdefault((va, vt, vc), []).append(edge)

        # Records carry candidate-level dispositions from the durable adjudication step.
        rec_by_tuple: Dict[Tuple[int, str, int], Mapping[str, Any]] = {}
        for rec in (pdoc or {}).get("axis_isolation_records") or []:
            rv = rec.get("raw_vector") or {}
            ra = _int_addr(rv.get("address"))
            rt = normalize_storage_type(rv.get("element_type"))
            rc = _int_addr(rv.get("count"))
            if ra is not None and rt and rc is not None:
                rec_by_tuple[(ra, rt, rc)] = rec

        decisions_by_tuple: Dict[Tuple[int, str, int], List[Mapping[str, Any]]] = {}
        for decision in runs[rname].get("table_binding_decisions") or []:
            vc = decision.get("vector_candidate") or {}
            da = _int_addr(vc.get("address"))
            dt = normalize_storage_type(vc.get("element_type"))
            dc = _int_addr(vc.get("count"))
            if da is not None and dt and dc is not None:
                decisions_by_tuple.setdefault((da, dt, dc), []).append(decision)

        run_indexes[rname] = {
            "h_exact": h_exact,
            "h_by_addr": h_by_addr,
            "p_exact": p_exact,
            "p_by_addr": p_by_addr,
            "edges_by_vec_tuple": edges_by_vec_tuple,
            "rec_by_tuple": rec_by_tuple,
            "decisions_by_tuple": decisions_by_tuple,
        }

        vec_exact_hits = 0
        vec_addr_hits = 0
        helper_vec_exact_hits = 0
        pattern_vec_exact_hits = 0
        helper_bound_hits = 0
        pattern_edge_vector_hits = 0
        pattern_exact_structural_edge_vector_hits = 0
        pattern_accepted_decision_hits = 0
        pattern_provisional_decision_hits = 0
        pattern_ambiguous_decision_hits = 0
        pattern_rejected_decision_hits = 0
        pattern_abstained_decision_hits = 0
        pattern_no_decision_hits = 0
        pattern_decision_row_count = 0
        combined_associated_hits = 0
        combined_helper_or_accepted_hits = 0

        by_storage: Dict[str, Dict[str, int]] = {}
        by_count: Dict[str, Dict[str, int]] = {}
        by_shape: Dict[str, Dict[str, int]] = {}
        provider_split = Counter()
        decision_axes = Counter()

        for row in rom_axes:
            addr = _int_addr(row["address"])
            stype = normalize_storage_type(row["storage_type"])
            cnt = int(row["count"])
            key = (addr, stype, cnt)
            shape = _shape_hint_from_values(row.get("raw_values") or [])

            in_h = key in h_exact
            in_p = key in p_exact
            in_any = in_h or in_p
            addr_any = (addr in h_by_addr) or (addr in p_by_addr)

            if in_h:
                helper_vec_exact_hits += 1
            if in_p:
                pattern_vec_exact_hits += 1
            if in_any:
                vec_exact_hits += 1
            if addr_any:
                vec_addr_hits += 1

            if in_h and in_p:
                prov_cls = "both"
            elif in_h:
                prov_cls = "helper_only"
            elif in_p:
                prov_cls = "pattern_only"
            else:
                prov_cls = "neither"
            provider_split[prov_cls] += 1

            h_bound = any(bool(ax.get("consumer_tables")) for ax in h_exact.get(key, []))
            p_edges_row = edges_by_vec_tuple.get(key, [])
            has_pattern_edge = bool(p_edges_row)
            exact_structural_edge = any(
                e.get("edge_strength") in (
                    "exact_structural_and_reader_link",
                    "exact_structural_and_independent_reader_link",
                    "exact_structural_link",
                )
                for e in p_edges_row
            )
            decision_rows = decisions_by_tuple.get(key, []) if in_p else []
            decision_summary = _summarize_binding_decisions(decision_rows)
            pattern_accepted = decision_summary["has_accepted_decision"]
            pattern_provisional = decision_summary["has_provisional_decision"]
            pattern_ambiguous = decision_summary["has_ambiguous_decision"]
            pattern_rejected = decision_summary["has_rejected_decision"]
            pattern_abstained = decision_summary["has_abstained_decision"]

            if h_bound:
                helper_bound_hits += 1
            if has_pattern_edge:
                pattern_edge_vector_hits += 1
            if exact_structural_edge:
                pattern_exact_structural_edge_vector_hits += 1
            if pattern_accepted:
                pattern_accepted_decision_hits += 1
            if pattern_provisional:
                pattern_provisional_decision_hits += 1
            if pattern_ambiguous:
                pattern_ambiguous_decision_hits += 1
            if pattern_rejected:
                pattern_rejected_decision_hits += 1
            if pattern_abstained:
                pattern_abstained_decision_hits += 1
            if in_p and not decision_rows:
                pattern_no_decision_hits += 1
            pattern_decision_row_count += decision_summary["decision_row_count"]
            if h_bound or has_pattern_edge:
                combined_associated_hits += 1
            if h_bound or pattern_accepted:
                combined_helper_or_accepted_hits += 1

            if not decision_rows:
                decision_axes["no_binding_edge"] += 1
            else:
                for disposition, count in decision_summary["disposition_row_counts"].items():
                    decision_axes[disposition] += int(count > 0)

            for bucket, bkey in ((by_storage, str(stype)), (by_count, str(cnt)), (by_shape, shape)):
                entry = bucket.setdefault(bkey, {
                    "total": 0, "exact_vector_recall": 0,
                    "helper_exact": 0, "pattern_exact": 0,
                    "helper_consumer_bound": 0, "pattern_edge_present": 0,
                    "pattern_accepted_decision": 0, "pattern_provisional_decision": 0,
                    "pattern_ambiguous_decision": 0,
                })
                entry["total"] += 1
                entry["exact_vector_recall"] += int(in_any)
                entry["helper_exact"] += int(in_h)
                entry["pattern_exact"] += int(in_p)
                entry["helper_consumer_bound"] += int(h_bound)
                entry["pattern_edge_present"] += int(has_pattern_edge)
                entry["pattern_accepted_decision"] += int(pattern_accepted)
                entry["pattern_provisional_decision"] += int(pattern_provisional)
                entry["pattern_ambiguous_decision"] += int(pattern_ambiguous)

        total = len(rom_axes)
        per_run_eval[rname] = {
            "total_verified_rom_axes": total,
            "vector_discovery_recall": {
                "combined_exact_tuple_count": vec_exact_hits,
                "combined_exact_tuple_rate": round(vec_exact_hits / total, 4),
                "helper_exact_tuple_count": helper_vec_exact_hits,
                "pattern_exact_tuple_count": pattern_vec_exact_hits,
                "start_address_any_interp_count": vec_addr_hits,
                "provider_attribution": {
                    "both": int(provider_split["both"]),
                    "helper_only": int(provider_split["helper_only"]),
                    "pattern_only": int(provider_split["pattern_only"]),
                    "neither": int(provider_split["neither"]),
                },
            },
            "table_binding_recall": {
                "note": (
                    "Association edges are proposals, not completed bindings. Pattern decisions are read "
                    "from table_binding_decisions.json; final dispositions are separate from edge presence. "
                    "Helper consumer evidence remains a separate measurement."
                ),
                "helper_consumer_bound_count": helper_bound_hits,
                "pattern_association_edge_vector_count": pattern_edge_vector_hits,
                "pattern_exact_structural_edge_vector_count": pattern_exact_structural_edge_vector_hits,
                "pattern_accepted_decision_vector_count": pattern_accepted_decision_hits,
                "pattern_provisional_decision_vector_count": pattern_provisional_decision_hits,
                "pattern_ambiguous_decision_vector_count": pattern_ambiguous_decision_hits,
                "pattern_rejected_decision_vector_count": pattern_rejected_decision_hits,
                "pattern_abstained_decision_vector_count": pattern_abstained_decision_hits,
                "pattern_no_decision_vector_count": pattern_no_decision_hits,
                "pattern_decision_row_count": pattern_decision_row_count,
                "combined_helper_or_pattern_edge_count": combined_associated_hits,
                "combined_helper_or_accepted_decision_count": combined_helper_or_accepted_hits,
                "combined_helper_or_accepted_decision_rate": round(combined_helper_or_accepted_hits / total, 4),
            },
            "table_binding_decision_outcomes": {
                "note": "Final per-table decision rows from table_binding_decisions.json; presence counts can overlap when a vector has multiple table/role decisions.",
                "verified_axes_with_any_decision_disposition": {
                    "accepted": int(decision_axes["accepted"]),
                    "provisional": int(decision_axes["provisional"]),
                    "ambiguous": int(decision_axes["ambiguous"]),
                    "rejected": int(decision_axes["rejected"]),
                    "abstained": int(decision_axes["abstained"]),
                    "no_decision": int(decision_axes["no_binding_edge"]),
                },
                "all_vector_decisions_summary": dict(
                    runs[rname].get("table_binding_decisions_summary")
                    or (pdoc or {}).get("table_binding_decisions_summary") or {}
                ),
                "decision_dispositions_all_vectors": dict(
                    ((pdoc or {}).get("table_binding_decisions_summary") or {}).get("decisions_by_disposition") or {}
                ),
                "association_summary": dict(((pdoc or {}).get("associations") or {}).get("summary") or {}),
                "extraction_diagnostics": dict(((pdoc or {}).get("associations") or {}).get("extraction_diagnostics") or {}),
                "target_local_table_candidate_summary": dict((pdoc or {}).get("target_local_table_candidate_summary") or {}),
            },
            "breakdown_by_storage_type": by_storage,
            "breakdown_by_point_count": dict(sorted(by_count.items(), key=lambda kv: int(kv[0]))),
            "breakdown_by_truth_shape": by_shape,
        }

    # Per-vector 59-row reconciliation across all stages
    reconciliation_rows: List[dict[str, Any]] = []
    stage_order = [
        ("el19a_helper_bounded", "helper_bounded"),
        ("el19a_helper_cfg", "helper_cfg"),
        ("el19a_pattern_first", "pattern_first"),
        ("el19a_hybrid_bounded", "hybrid_bounded"),
        ("el19a_hybrid_cfg", "hybrid_cfg"),
    ]
    for row in rom_axes:
        addr = _int_addr(row["address"])
        stype = normalize_storage_type(row["storage_type"])
        cnt = int(row["count"])
        key = (addr, stype, cnt)
        shape = _shape_hint_from_values(row.get("raw_values") or [])
        first_stage = None
        states: Dict[str, Any] = {}
        for rname, label in stage_order:
            idx = run_indexes[rname]
            in_h = key in idx["h_exact"]
            in_p = key in idx["p_exact"]
            p_matches = idx["p_exact"].get(key, [])
            p_classes = sorted({str(m.get("pattern_class")) for m in p_matches})
            h_bound = any(bool(ax.get("consumer_tables")) for ax in idx["h_exact"].get(key, []))
            p_edges = idx["edges_by_vec_tuple"].get(key, [])
            detected = in_h or in_p
            if first_stage is None and detected:
                first_stage = label
            decision_rows = idx["decisions_by_tuple"].get(key, []) if in_p else []
            decision_summary = _summarize_binding_decisions(decision_rows)
            states[label] = {
                "detected_exact": detected,
                "helper_exact": in_h,
                "pattern_exact": in_p,
                "pattern_classes": p_classes,
                "helper_consumer_bound": h_bound,
                "pattern_has_association_edge": bool(p_edges),
                "pattern_decision_rows": decision_summary["decision_row_count"],
                "pattern_accepted_decision": decision_summary["has_accepted_decision"],
                "pattern_provisional_decision": decision_summary["has_provisional_decision"],
                "pattern_ambiguous_decision": decision_summary["has_ambiguous_decision"],
                "pattern_rejected_decision": decision_summary["has_rejected_decision"],
                "pattern_abstained_decision": decision_summary["has_abstained_decision"],
            }
        reconciliation_rows.append({
            "record_id": row.get("record_id"),
            "address": row.get("address"),
            "storage_type": stype,
            "count": cnt,
            "truth_shape": shape,
            "axis_view": row.get("axis_view"),
            "parent_map_address": row.get("parent_map_address"),
            "used_by_curve_ids": list(row.get("used_by_curve_ids") or []),
            "first_stage_detected": first_stage or "MISSED_ALL_STAGES",
            "states": states,
        })

    return {
        "ground_truth_denominator": len(rom_axes),
        "ground_truth_breakdown": {
            "storage_type": dict(Counter(str(normalize_storage_type(r["storage_type"])) for r in rom_axes)),
            "count": {str(k): v for k, v in sorted(Counter(int(r["count"]) for r in rom_axes).items())},
            "shape": dict(Counter(_shape_hint_from_values(r.get("raw_values") or []) for r in rom_axes)),
        },
        "per_run": per_run_eval,
        "per_vector_reconciliation": reconciliation_rows,
    }


def _evaluate_em43a(
    runs: Mapping[str, Mapping[str, Any]],
    anchor_doc: Mapping[str, Any],
) -> dict[str, Any]:
    anchors = [a for a in (anchor_doc.get("anchors") or []) if isinstance(a, Mapping)]
    run_order = [
        "em43a_helper_bounded_alias",
        "em43a_helper_cfg_alias",
        "em43a_pattern_first_no_alias",
        "em43a_pattern_first_alias",
        "em43a_hybrid_cfg_alias",
    ]
    per_run_eval: Dict[str, Any] = {}
    run_indexes: Dict[str, dict[str, Any]] = {}

    for rname in run_order:
        cat = runs[rname]["catalogue"]
        pdoc = runs[rname]["pattern_doc"]
        cand_addrs = {_int_addr(c.get("base")) for c in (cat.get("candidates") or []) if _int_addr(c.get("base")) is not None}
        h_axes_by_addr: Dict[int, List[Mapping[str, Any]]] = {}
        for ax in (cat.get("axes") or []):
            a = _int_addr(ax.get("address"))
            if a is not None:
                h_axes_by_addr.setdefault(a, []).append(ax)

        p_by_addr: Dict[int, List[Mapping[str, Any]]] = {}
        p_all: List[Mapping[str, Any]] = (pdoc or {}).get("vectors") or []
        for vec in p_all:
            a = _int_addr(vec.get("address"))
            if a is not None:
                p_by_addr.setdefault(a, []).append(vec)
        p_edges_by_addr: Dict[int, List[Mapping[str, Any]]] = {}
        for edge in ((pdoc or {}).get("associations") or {}).get("edges") or []:
            va = _int_addr(edge.get("vector_address"))
            if va is not None:
                p_edges_by_addr.setdefault(va, []).append(edge)
        decisions_by_addr: Dict[int, List[Mapping[str, Any]]] = {}
        for decision in runs[rname].get("table_binding_decisions") or []:
            va = _int_addr((decision.get("vector_candidate") or {}).get("address"))
            if va is not None:
                decisions_by_addr.setdefault(va, []).append(decision)

        run_indexes[rname] = {
            "cand_addrs": cand_addrs,
            "h_axes_by_addr": h_axes_by_addr,
            "p_by_addr": p_by_addr,
            "p_edges_by_addr": p_edges_by_addr,
            "decisions_by_addr": decisions_by_addr,
        }

        by_class: Dict[str, Dict[str, int]] = {}
        total_any = 0
        for anc in anchors:
            cls_name = str(anc.get("anchor_class") or "unknown")
            addr = _int_addr(anc.get("address"))
            exp_len = _int_addr(((anc.get("expected_storage") or {}).get("byte_length")))
            exp_sha = str(((anc.get("expected_storage") or {}).get("payload_sha256")) or "").lower()

            in_cand = addr in cand_addrs
            in_h_ax = addr in h_axes_by_addr
            p_matches = p_by_addr.get(addr, [])
            in_p_start = bool(p_matches)
            in_p_exact_extent = bool(
                exp_len is not None
                and any(
                    (_int_addr(m.get("byte_length")) == exp_len)
                    and (not exp_sha or str(m.get("payload_sha256") or "").lower() == exp_sha)
                    for m in p_matches
                )
            )
            in_any = in_cand or in_h_ax or in_p_start
            if in_any:
                total_any += 1
            entry = by_class.setdefault(
                cls_name,
                {
                    "total": 0,
                    "helper_candidate_hit": 0,
                    "helper_axis_hit": 0,
                    "pattern_start_hit": 0,
                    "pattern_exact_extent_hit": 0,
                    "combined_any_hit": 0,
                    "pattern_accepted_decision_hit": 0,
                    "pattern_provisional_decision_hit": 0,
                    "pattern_ambiguous_decision_hit": 0,
                    "pattern_rejected_decision_hit": 0,
                    "pattern_abstained_decision_hit": 0,
                },
            )
            entry["total"] += 1
            entry["helper_candidate_hit"] += int(in_cand)
            entry["helper_axis_hit"] += int(in_h_ax)
            entry["pattern_start_hit"] += int(in_p_start)
            entry["pattern_exact_extent_hit"] += int(in_p_exact_extent)
            entry["combined_any_hit"] += int(in_any)
            decision_rows = run_indexes[rname]["decisions_by_addr"].get(addr, [])
            decision_summary = _summarize_binding_decisions(decision_rows)
            entry["pattern_accepted_decision_hit"] += int(decision_summary["has_accepted_decision"])
            entry["pattern_provisional_decision_hit"] += int(decision_summary["has_provisional_decision"])
            entry["pattern_ambiguous_decision_hit"] += int(decision_summary["has_ambiguous_decision"])
            entry["pattern_rejected_decision_hit"] += int(decision_summary["has_rejected_decision"])
            entry["pattern_abstained_decision_hit"] += int(decision_summary["has_abstained_decision"])

        # Negative / unjoined controls check at 0x0C0440 and 0x0C0768
        c0440_p = [str(v.get("pattern_class")) for v in p_by_addr.get(0x0C0440, [])]
        c0768_p = [str(v.get("pattern_class")) for v in p_by_addr.get(0x0C0768, [])]

        per_run_eval[rname] = {
            "total_anchors": len(anchors),
            "combined_any_address_hits": total_any,
            "by_anchor_class": by_class,
            "controls": {
                "0x0C0440_in_helper_axes": 0x0C0440 in h_axes_by_addr,
                "0x0C0440_pattern_classes": sorted(set(c0440_p)),
                "0x0C0768_in_helper_axes": 0x0C0768 in h_axes_by_addr,
                "0x0C0768_pattern_classes": sorted(set(c0768_p)),
            },
        }

    # Reconcile all 42 anchors individually
    stage_order = [
        ("em43a_helper_bounded_alias", "helper_bounded_alias"),
        ("em43a_helper_cfg_alias", "helper_cfg_alias"),
        ("em43a_pattern_first_no_alias", "pattern_first_no_alias"),
        ("em43a_pattern_first_alias", "pattern_first_alias"),
        ("em43a_hybrid_cfg_alias", "hybrid_cfg_alias"),
    ]
    anchor_rows: List[dict[str, Any]] = []
    for anc in anchors:
        addr = _int_addr(anc.get("address"))
        exp_len = _int_addr(((anc.get("expected_storage") or {}).get("byte_length")))
        first_stage = None
        states: Dict[str, Any] = {}
        for rname, label in stage_order:
            idx = run_indexes[rname]
            in_cand = addr in idx["cand_addrs"]
            in_h_ax = addr in idx["h_axes_by_addr"]
            p_matches = idx["p_by_addr"].get(addr, [])
            in_p = bool(p_matches)
            in_p_exact = bool(exp_len is not None and any(_int_addr(m.get("byte_length")) == exp_len for m in p_matches))
            hit = in_cand or in_h_ax or in_p
            if first_stage is None and hit:
                first_stage = label
            decision_rows = idx["decisions_by_addr"].get(addr, [])
            decision_summary = _summarize_binding_decisions(decision_rows)
            states[label] = {
                "helper_candidate": in_cand,
                "helper_axis": in_h_ax,
                "pattern_start": in_p,
                "pattern_exact_extent": in_p_exact,
                "pattern_classes": sorted({str(m.get("pattern_class")) for m in p_matches}),
                "pattern_association_edge_count": len(idx["p_edges_by_addr"].get(addr, [])),
                "pattern_decision_row_count": decision_summary["decision_row_count"],
                "pattern_accepted_decision": decision_summary["has_accepted_decision"],
                "pattern_provisional_decision": decision_summary["has_provisional_decision"],
                "pattern_ambiguous_decision": decision_summary["has_ambiguous_decision"],
                "pattern_rejected_decision": decision_summary["has_rejected_decision"],
                "pattern_abstained_decision": decision_summary["has_abstained_decision"],
            }
        anchor_rows.append({
            "anchor_id": anc.get("anchor_id"),
            "address": anc.get("address"),
            "anchor_class": anc.get("anchor_class"),
            "expected_role": anc.get("expected_role"),
            "expected_byte_length": exp_len,
            "first_stage_detected": first_stage or "NOT_DETECTED_AS_1D_OR_HELPER_ROOT",
            "states": states,
        })

    # Verify pattern-first no-alias vs alias identity on decoded ROM vectors
    p_no_alias_doc = runs["em43a_pattern_first_no_alias"]["pattern_doc"] or {}
    p_alias_doc = runs["em43a_pattern_first_alias"]["pattern_doc"] or {}
    if "_vector_id_sha_digest" in p_no_alias_doc and "_vector_id_sha_digest" in p_alias_doc:
        alias_vec_identical = (
            p_no_alias_doc["_vector_id_sha_digest"] == p_alias_doc["_vector_id_sha_digest"]
        )
    else:
        p_no_alias = {(v["vector_id"], v["payload_sha256"]) for v in p_no_alias_doc.get("vectors") or []}
        p_alias = {(v["vector_id"], v["payload_sha256"]) for v in p_alias_doc.get("vectors") or []}
        alias_vec_identical = (p_no_alias == p_alias)

    return {
        "anchor_denominator": len(anchors),
        "anchor_class_counts": dict(Counter(str(a.get("anchor_class")) for a in anchors)),
        "per_run": per_run_eval,
        "pattern_no_alias_vs_alias_vector_set_identical": alias_vec_identical,
        "per_anchor_reconciliation": anchor_rows,
    }


def _evaluate_cross_rom(
    el19a_vs_em43a_run: Mapping[str, Any],
    el19a_rom_axes: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    el19a_sha = str(el19a_rom_axes[0].get("target_rom_sha256") or "")
    cross_corr_doc = el19a_vs_em43a_run["cross_corr_doc"] or {}
    cmp0 = (cross_corr_doc.get("comparisons") or [{}])[0]

    # Sample notable non-control matches from EL19A vs EM43A
    interesting_classes = {
        "EXACT_RAW_TYPED",
        "EXACT_RAW_COMPATIBLE_ALTERNATE_DECL",
        "AFFINE_NORMALIZED_MATCH",
        "NORMALIZED_SHAPE_OR_NONLINEAR_ONLY",
    }
    el_em_samples: List[dict[str, Any]] = []
    for p in cmp0.get("pairs") or []:
        if p.get("correspondence_class") in interesting_classes and len(el_em_samples) < 25:
            el_em_samples.append({
                "correspondence_class": p["correspondence_class"],
                "el19a_addr": p["source_a"].get("address_hex"),
                "el19a_type": p["source_a"].get("element_type"),
                "el19a_count": p["source_a"].get("count"),
                "em43a_addr": p["source_b"].get("address_hex"),
                "em43a_type": p["source_b"].get("element_type"),
                "em43a_count": p["source_b"].get("count"),
                "pearson_r": (p.get("transform") or {}).get("pearson_r"),
                "is_target_proof": p.get("is_target_proof"),
                "semantic_equivalence_asserted": p.get("semantic_equivalence_asserted"),
            })

    # Direct Phase D cross-architecture evaluation: EL19A 59 ROM_AXIS vs M4R 574 AXIS_PTS
    m4r_rows: List[dict[str, Any]] = []
    m4r_raw_available = 0
    with gzip.open(ROOT / M4R_CATALOGUE, "rt", encoding="utf-8") as fh:
        for raw_row in csv.DictReader(fh, delimiter="\t"):
            raw_vals_str = str(raw_row.get("raw_values") or "").strip()
            vals = json.loads(raw_vals_str) if raw_vals_str and raw_vals_str.startswith("[") else []
            if vals:
                m4r_raw_available += 1
            bo_raw = str(raw_row.get("raw_byte_order") or "").strip().lower()
            stype = normalize_storage_type(raw_row.get("datatype"))
            if stype in ("uint8", "int8"):
                bo = "single_byte"
            elif bo_raw in ("little", "lsb_first", "msb_last"):
                bo = "little_endian"
            else:
                bo = bo_raw or "little_endian"
            m4r_rows.append({
                "vector_id": f"{raw_row.get('source_key')}:{raw_row.get('axis_name')}@{raw_row.get('axis_address')}",
                "image_sha256": raw_row.get("decoded_calibration_sha256") or raw_row.get("calibration_container_sha256") or "",
                "address_space": raw_row.get("address_space") or "rom_ea",
                "address": raw_row.get("axis_address"),
                "element_type": stype,
                "count": len(vals),
                "byte_order": bo,
                "payload_sha256": raw_row.get("raw_payload_sha256") or None,
                "raw_values": vals if vals else None,
                "source_family": raw_row.get("source_key"),
                "axis_name": raw_row.get("axis_name"),
            })

    m4r_corr = classify_cross_rom_vector_correspondence(
        el19a_rom_axes,
        m4r_rows,
        image_a_sha256=el19a_sha,
        image_b_sha256="m4r_712_746_donor_bundle",
        cross_architecture=True,
        related_family_non_independent=True,
        include_non_matches=True,
        max_pairs=5000,
    )
    m4r_top_leads = [
        {
            "correspondence_class": p["correspondence_class"],
            "el19a_addr": p["source_a"].get("address_hex"),
            "el19a_type": p["source_a"].get("element_type"),
            "el19a_count": p["source_a"].get("count"),
            "m4r_vector_id": p["source_b"].get("vector_id"),
            "m4r_type": p["source_b"].get("element_type"),
            "m4r_count": p["source_b"].get("count"),
            "alpha": (p.get("transform") or {}).get("alpha"),
            "beta": (p.get("transform") or {}).get("beta"),
            "pearson_r": (p.get("transform") or {}).get("pearson_r"),
            "cross_architecture": p.get("cross_architecture"),
            "related_family_non_independent": p.get("related_family_non_independent"),
            "is_target_proof": p.get("is_target_proof"),
            "semantic_equivalence_asserted": p.get("semantic_equivalence_asserted"),
        }
        for p in m4r_corr["pairs"]
        if p["correspondence_class"]
        in (
            "EXACT_RAW_TYPED",
            "EXACT_RAW_COMPATIBLE_ALTERNATE_DECL",
            "AFFINE_NORMALIZED_MATCH",
            "NORMALIZED_SHAPE_OR_NONLINEAR_ONLY",
        )
    ][:30]

    return {
        "el19a_vs_em43a_pattern_cli": {
            "run_name": el19a_vs_em43a_run["run_name"],
            "reproduction_command": el19a_vs_em43a_run["reproduction_command"],
            "artifact_hashes": el19a_vs_em43a_run["artifact_hashes"],
            "schema": cross_corr_doc.get("schema"),
            "cross_architecture": cmp0.get("cross_architecture"),
            "summary": cmp0.get("summary"),
            "evidence_policy": cmp0.get("evidence_policy"),
            "sample_high_structural_matches": el_em_samples,
        },
        "el19a_59_vs_m4r_574_donor_catalogue": {
            "m4r_total_rows": len(m4r_rows),
            "m4r_raw_available_rows": m4r_raw_available,
            "m4r_raw_unavailable_rows": len(m4r_rows) - m4r_raw_available,
            "cross_architecture": m4r_corr.get("cross_architecture"),
            "related_family_non_independent": m4r_corr.get("related_family_non_independent"),
            "summary": m4r_corr.get("summary"),
            "evidence_policy": m4r_corr.get("evidence_policy"),
            "top_structural_leads": m4r_top_leads,
        },
    }


def _render_markdown(report: Mapping[str, Any]) -> str:
    el_eval = report["el19a_evaluation"]
    em_eval = report["em43a_evaluation"]
    cross = report["cross_rom_correspondence"]
    runs_meta = report["run_summaries"]

    lines: List[str] = [
        "# WO90344 — Pattern-First Calibration Axis Discovery & Binding Benchmark (V2)",
        "",
        "**Work Order:** `WO90344` (Parent: `WO90338`; Calibration ledger: `WO90341` / `EVIDENCE/TOOL_CALIBRATION_1_0.json`)  ",
        "**Generated UTC:** `{}`  ".format(report["generated_utc"]),
        "**Held-out SH705x Portability:** **UNVERIFIED** — no separately held-out SH705x ROM with paired independent axis truth is available in this workspace.  ",
        "**Semantic & Target Proof Boundary:** Pattern discovery, table-edge scoring, and cross-ROM/M4R correspondence set `is_target_proof=false` and `semantic_equivalence_asserted=false`; no physical domain, unit, conversion, or XML/ROM mutation is performed.",
        "",
        "## 1. Pinned Inputs & Tool Fingerprints",
        "",
        "| Artifact | Path | SHA-256 |",
        "|---|---|---|",
    ]
    for label, info in report["input_pins"].items():
        lines.append(f"| {label} | `{info['path']}` | `{info['sha256']}` |")
    for label, info in report["tool_pins"].items():
        lines.append(f"| tool:{label} | `{info['path']}` | `{info['sha256']}` |")

    source_state = report.get("run_source_state") or {}
    lines.extend(["", "### Saved Run Source State", ""])
    if source_state.get("all_runs_match_report_tool_pins"):
        lines.append("All saved run manifests match the report tool pins.")
    else:
        lines.append(
            "The report tool pins identify the current evaluation source. "
            "Saved run manifests record the scan-time source. "
            "Mismatched scan artifacts were not regenerated; full per-run manifest hashes are in `run_source_state` in the JSON report."
        )
        lines.append("")
        lines.append("| Run | Reused Existing Artifacts | Scan-Time `context_aware_scantool` SHA-256 | Matches Report Tool Pins | Mismatched Tools |")
        lines.append("|---|---:|---|---:|---|")
        for rname, info in (source_state.get("per_run") or {}).items():
            reused = runs_meta.get(rname, {}).get("reused_existing_artifacts")
            scan_pin = (info.get("scan_time_tool_pins") or {}).get("context_aware_scantool") or "—"
            match_text = "Yes" if info.get("matches_report_tool_pins") else "No"
            mism = ",".join(info.get("mismatched_report_tools") or []) or "—"
            lines.append(f"| `{rname}` | {reused} | `{scan_pin}` | {match_text} | `{mism}` |")
        lines.append("")
        mismatched = source_state.get("mismatched_tools") or {}
        if mismatched:
            lines.append("Mismatched tool files:")
            lines.append("")
            for label, info in mismatched.items():
                report_sha = info.get("report_tool_pin_sha256") or "—"
                scan_shas = ",".join(f"`{x}`" for x in info.get("scan_time_sha256s") or []) or "—"
                lines.append(f"- `{label}`: report pin `{report_sha}`; scan-time pin(s) {scan_shas}; affected runs: {len(info.get('affected_runs') or [])}.")
            lines.append("")

    lines.extend([
        "",
        "## 2. EL19A Controlled Comparison (`VERSA f501.bin`, 59 Verified `ROM_AXIS` Vectors)",
        "",
        "Notice vector-discovery recall and table-binding recall are reported separately. Candidate counts added by `pattern-first` are reported as **review-load proxies**, not precision or false-positive rates.",
        "",
        "| Run | Strategy | Flow | Helper Axes | Pattern Vectors (Unique Payloads) | Vector Exact Recall (Combined) | Pattern Exact Recall | Helper Consumer-Bound | Pattern Edge | Accepted Decision | Provisional Decision | Ambiguous Decision | Assoc Edges (Unbound Vectors) |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for rname in (
        "el19a_helper_bounded",
        "el19a_helper_cfg",
        "el19a_pattern_first",
        "el19a_hybrid_bounded",
        "el19a_hybrid_cfg",
    ):
        rm = runs_meta[rname]
        ev = el_eval["per_run"][rname]
        vr = ev["vector_discovery_recall"]
        tb = ev["table_binding_recall"]
        ps = rm["pattern_discovery_summary"]
        p_str = f"{ps['total_vectors_emitted']} ({ps['unique_raw_payload_count']})" if ps else "—"
        e_str = (
            f"{ps['association_summary'].get('edge_count', 0)} ({ps['association_summary'].get('unbound_vector_count', 0)})"
            if ps
            else "—"
        )
        lines.append(
            f"| `{rname}` | `{rm['scan_strategy']}` | `{rm['helper_call_flow_mode']}` | "
            f"{rm['helper_axis_count']} | {p_str} | "
            f"**{vr['combined_exact_tuple_count']}/59** ({vr['combined_exact_tuple_rate']*100:.1f}%) | "
            f"{vr['pattern_exact_tuple_count']}/59 | "
            f"{tb['helper_consumer_bound_count']}/59 | "
            f"{tb['pattern_association_edge_vector_count']}/59 | "
            f"{tb['pattern_accepted_decision_vector_count']}/59 | "
            f"{tb['pattern_provisional_decision_vector_count']}/59 | "
            f"{tb['pattern_ambiguous_decision_vector_count']}/59 | {e_str} |"
        )

    lines.extend([
        "",
        "### EL19A Table-Binding Decision Outcomes (Separate From Vector Discovery)",
        "",
        "Candidate dispositions come from final `table_binding_decisions.json` rows. Per-vector disposition-presence counts may overlap when a vector has multiple table/role decisions; accepted decisions are not physical-semantic proof.",
        "",
        "| Run | Decisions | Accepted | Provisional | Ambiguous | Rejected | Abstained | Verified Axes with Any Decision: Accepted/Prov/Amb/Rej/Abstain/No-Decision |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for rname in (
        "el19a_helper_bounded",
        "el19a_helper_cfg",
        "el19a_pattern_first",
        "el19a_hybrid_bounded",
        "el19a_hybrid_cfg",
    ):
        ev = el_eval["per_run"][rname]
        dsum = ev.get("table_binding_decision_outcomes") or {}
        disp = dsum.get("decision_dispositions_all_vectors") or {}
        axes_disp = dsum.get("verified_axes_with_any_decision_disposition") or {}
        total_dec = sum(int(v) for v in disp.values())
        lines.append(
            f"| `{rname}` | {total_dec} | {disp.get('accepted', 0)} | {disp.get('provisional', 0)} | "
            f"{disp.get('ambiguous', 0)} | {disp.get('rejected', 0)} | {disp.get('abstained', 0)} | "
            f"{axes_disp.get('accepted', 0)}/{axes_disp.get('provisional', 0)}/{axes_disp.get('ambiguous', 0)}/"
            f"{axes_disp.get('rejected', 0)}/{axes_disp.get('abstained', 0)}/{axes_disp.get('no_decision', 0)} |"
        )

    el_pf = el_eval["per_run"]["el19a_pattern_first"]
    lines.extend([
        "",
        "### EL19A `pattern-first` Recall Breakdown (Helper Disabled, 59 Verified `ROM_AXIS`)",
        "",
        "| Axis Slice | Total | Pattern Exact Recall | Helper Consumer-Bound | Pattern Edge Proposal | Accepted Decision | Provisional Decision | Ambiguous Decision |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for k, v in el_pf["breakdown_by_storage_type"].items():
        lines.append(
            f"| storage `{k}` | {v['total']} | {v['pattern_exact']}/{v['total']} | "
            f"{v['helper_consumer_bound']}/{v['total']} | {v['pattern_edge_present']}/{v['total']} | "
            f"{v['pattern_accepted_decision']}/{v['total']} | {v['pattern_provisional_decision']}/{v['total']} | "
            f"{v['pattern_ambiguous_decision']}/{v['total']} |"
        )
    for k, v in el_pf["breakdown_by_point_count"].items():
        lines.append(
            f"| count `{k}` | {v['total']} | {v['pattern_exact']}/{v['total']} | "
            f"{v['helper_consumer_bound']}/{v['total']} | {v['pattern_edge_present']}/{v['total']} | "
            f"{v['pattern_accepted_decision']}/{v['total']} | {v['pattern_provisional_decision']}/{v['total']} | "
            f"{v['pattern_ambiguous_decision']}/{v['total']} |"
        )
    for k, v in el_pf["breakdown_by_truth_shape"].items():
        lines.append(
            f"| shape `{k}` | {v['total']} | {v['pattern_exact']}/{v['total']} | "
            f"{v['helper_consumer_bound']}/{v['total']} | {v['pattern_edge_present']}/{v['total']} | "
            f"{v['pattern_accepted_decision']}/{v['total']} | {v['pattern_provisional_decision']}/{v['total']} | "
            f"{v['pattern_ambiguous_decision']}/{v['total']} |"
        )

    hy_cfg_prov = el_eval["per_run"]["el19a_hybrid_cfg"]["vector_discovery_recall"]["provider_attribution"]
    lines.extend([
        "",
        f"### EL19A `hybrid` (`cfg`) Provider Attribution (59 `ROM_AXIS`): `both={hy_cfg_prov['both']}`, `helper_only={hy_cfg_prov['helper_only']}`, `pattern_only={hy_cfg_prov['pattern_only']}`, `neither={hy_cfg_prov['neither']}`.",
        "",
        "## 3. EM43A Controlled Comparison (`EM43A.OsirisROM.romdata.bin`, 42 Calibration Anchors)",
        "",
        f"Explicit RAM/ROM alias map preservation in `pattern-first`: decoded vector identity set identical across no-alias vs `--address-map` = **{em_eval['pattern_no_alias_vs_alias_vector_set_identical']}** (alias provenance preserved when supplied; unmapped addresses never coerced).",
        "",
        "| Run | Strategy | Flow / Alias | Helper Axes | Pattern Vectors (Unique Payloads) | `helper_axis_positive` Starts (10) | Accepted / Provisional / Ambiguous Decisions (10) | `uprev_oem_source` (15) Pattern Starts | `uprev_mirror_page` (14) Pattern Starts | `helper_map_positive` (1) | `scalar` (2) |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for rname in (
        "em43a_helper_bounded_alias",
        "em43a_helper_cfg_alias",
        "em43a_pattern_first_no_alias",
        "em43a_pattern_first_alias",
        "em43a_hybrid_cfg_alias",
    ):
        rm = runs_meta[rname]
        ev = em_eval["per_run"][rname]["by_anchor_class"]
        ps = rm["pattern_discovery_summary"]
        p_str = f"{ps['total_vectors_emitted']} ({ps['unique_raw_payload_count']})" if ps else "—"
        ha = ev["helper_axis_positive"]
        ha_hits = ha["pattern_start_hit"] if rm["scan_strategy"] == "pattern-first" else (
            ev["helper_axis_positive"]["helper_axis_hit"]
            if rm["scan_strategy"] == "helper-first"
            else ha["combined_any_hit"]
        )
        lines.append(
            f"| `{rname}` | `{rm['scan_strategy']}` | `{rm['helper_call_flow_mode']}` / `{rm['address_alias_status']}` | "
            f"{rm['helper_axis_count']} | {p_str} | "
            f"**{ha_hits}/{ha['total']}** | "
            f"{ha['pattern_accepted_decision_hit']}/{ha['total']} / "
            f"{ha['pattern_provisional_decision_hit']}/{ha['total']} / "
            f"{ha['pattern_ambiguous_decision_hit']}/{ha['total']} | "
            f"{ev['uprev_oem_source']['pattern_start_hit']}/{ev['uprev_oem_source']['total']} | "
            f"{ev['uprev_mirror_page']['pattern_start_hit']}/{ev['uprev_mirror_page']['total']} | "
            f"{ev['helper_map_positive']['combined_any_hit']}/{ev['helper_map_positive']['total']} | "
            f"{ev['scalar_data_use_target']['combined_any_hit']}/{ev['scalar_data_use_target']['total']} |"
        )

    lines.extend([
        "",
        "## 4. Cross-ROM Vector Correspondence (Address-Independent, Phase D)",
        "",
        "### 4.1 EL19A (`VERSA f501.bin`) vs EM43A (`EM43A.OsirisROM.romdata.bin`) via `--compare-rom`",
        "",
        "| Correspondence Class | Pair Count |",
        "|---|---:|",
    ])
    el_em_counts = (cross["el19a_vs_em43a_pattern_cli"]["summary"] or {}).get("counts_by_class") or {}
    for cls_name in CORRESPONDENCE_CLASSES:
        lines.append(f"| `{cls_name}` | {el_em_counts.get(cls_name, 0)} |")

    lines.extend([
        "",
        "### 4.2 EL19A (59 Verified `ROM_AXIS`) vs M4R-712/746 Donor Catalogue (574 `AXIS_PTS`, 557 Raw Available)",
        "",
        "`cross_architecture=true`, `related_family_non_independent=true`, `is_target_proof=false`, `semantic_equivalence_asserted=false`.",
        "",
        "| Correspondence Class | Pair Count |",
        "|---|---:|",
    ])
    m4r_counts = (cross["el19a_59_vs_m4r_574_donor_catalogue"]["summary"] or {}).get("counts_by_class") or {}
    for cls_name in CORRESPONDENCE_CLASSES:
        lines.append(f"| `{cls_name}` | {m4r_counts.get(cls_name, 0)} |")

    lines.extend([
        "",
        "## 5. Reproduction Commands",
        "",
    ])
    for rname, rm in runs_meta.items():
        lines.append(f"- `{rname}`: `{rm['reproduction_command']}`")

    lines.extend([
        "",
        "## 6. Portability & Explicit Limits",
        "",
        "- **Held-out SH705x portability:** **UNVERIFIED** (no valid paired held-out SH705x ROM with independent axis truth exists in this repo execution).",
        "- **Non-target / review-load boundary:** Emitted `pattern-first` vectors and edges without adjudicated negative labels measure candidate generation and review load, not precision or false-positive rate.",
        "- **Direct-reader note:** Orthogonal EM43A CFG alias-aware direct-reader full-ROM telemetry remains pinned in `EVIDENCE/TOOL_CALIBRATION_1_0.json` (`TC1-EM43A-CFG-ALIAS-DIRECT-READER-V3-001`, `V4`, `V5`); this benchmark did not alter target ROMs, LST, A2L, ECU state, or calibration XML.",
        "",
    ])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Execute WO90344 pattern-first axis discovery benchmark.")
    parser.add_argument("--work-dir", default="/tmp/wo90344_bench", help="Scratch directory for scantool run bundles.")
    parser.add_argument("--keep-work-dir", action="store_true", help="Retain temporary scantool run bundles after generating reports.")
    parser.add_argument("--reuse-work-dir", action="store_true", help="Reuse completed scantool run bundles or cached slices in --work-dir.")
    parser.add_argument(
        "--cohort",
        choices=("all", "el19a", "em43a", "cross_rom", "assemble"),
        default="all",
        help="Run a subset cohort (caching compact .slice.json files in --work-dir) or assemble the final report.",
    )
    parser.add_argument("--internal-extract-slice", help=argparse.SUPPRESS)
    args = parser.parse_args()

    if args.internal_extract_slice:
        spec = _load_json(Path(args.internal_extract_slice))
        keep_addrs = set(spec["keep_addrs"]) if spec.get("keep_addrs") is not None else None
        payload = _extract_run_slice_payload(
            name=spec["name"],
            repro_cmd=spec["repro_cmd"],
            elapsed=float(spec["elapsed"]),
            reused=bool(spec["reused"]),
            cli_summary=spec.get("cli_summary"),
            out_dir=Path(spec["out_dir"]),
            keep_addrs=keep_addrs,
            keep_vec_ids=bool(spec.get("keep_vec_ids")),
            keep_cross_corr=bool(spec.get("keep_cross_corr")),
            cache_identity_sha256=str(spec.get("cache_identity_sha256") or ""),
        )
        slice_path = Path(spec["slice_path"])
        slice_path.write_text(
            json.dumps(payload, separators=(",", ":")),
            encoding="utf-8",
        )
        slice_digest = _sha256_file(slice_path)
        Path(str(slice_path) + ".sha256").write_text(slice_digest + "\n", encoding="utf-8")
        return 0

    work_dir = Path(args.work_dir).resolve()
    is_assemble_only = args.cohort == "assemble"
    effective_reuse = bool(args.reuse_work_dir or is_assemble_only)
    if work_dir.exists() and not (effective_reuse or args.cohort in ("em43a", "cross_rom")):
        shutil.rmtree(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)

    try:
        previous_report_path = ROOT / OUT_JSON
        if effective_reuse and previous_report_path.exists():
            try:
                previous_report = _load_json(previous_report_path)
                for prev_name, prev_summary in (previous_report.get("run_summaries") or {}).items():
                    prev_elapsed = prev_summary.get("elapsed_seconds")
                    if prev_elapsed is not None:
                        _PREVIOUS_RUN_ELAPSED[prev_name] = float(prev_elapsed)
            except Exception:
                _PREVIOUS_RUN_ELAPSED.clear()
        input_pins = {
            "el19a_rom": {"path": str(EL19A_ROM), "sha256": _sha256_file(ROOT / EL19A_ROM)},
            "el19a_verified_axes": {"path": str(EL19A_AXES_JSONL), "sha256": _sha256_file(ROOT / EL19A_AXES_JSONL)},
            "em43a_rom": {"path": str(EM43A_ROM), "sha256": _sha256_file(ROOT / EM43A_ROM)},
            "em43a_alias_map": {"path": str(EM43A_ALIAS), "sha256": _sha256_file(ROOT / EM43A_ALIAS)},
            "em43a_calibration_anchors": {"path": str(EM43A_ANCHORS), "sha256": _sha256_file(ROOT / EM43A_ANCHORS)},
            "m4r_donor_axis_catalogue": {"path": str(M4R_CATALOGUE), "sha256": _sha256_file(ROOT / M4R_CATALOGUE)},
        }
        tool_pins = {
            p.stem: {"path": str(p), "sha256": _sha256_file(ROOT / p)}
            for p in TOOL_FILES
        }

        # Load target evaluation address filters (truth is ONLY joined post-discovery below, never passed to scantool)
        with (ROOT / EL19A_AXES_JSONL).open("r", encoding="utf-8") as fh:
            el19a_rows = [json.loads(line) for line in fh if line.strip()]
        el19a_rom_axes = [
            r for r in el19a_rows
            if r.get("vector_role") == "ROM_AXIS" and r.get("validation") == "DIRECT_TARGET_ROM_BYTES_VERIFIED"
        ]
        em43a_anchor_doc = _load_json(ROOT / EM43A_ANCHORS)
        el19a_keep_addrs = {a for r in el19a_rom_axes if (a := _int_addr(r.get("address"))) is not None}
        em43a_keep_addrs = {
            a for anc in (em43a_anchor_doc.get("anchors") or [])
            if isinstance(anc, Mapping) and (a := _int_addr(anc.get("address"))) is not None
        } | {0x0C0440, 0x0C0768}

        prune_tmp = not (args.keep_work_dir or args.reuse_work_dir)
        runs: Dict[str, dict[str, Any]] = {}

        # 1. EL19A controlled runs
        if args.cohort in ("all", "el19a", "assemble"):
            runs["el19a_helper_bounded"] = _run_scantool(
                "el19a_helper_bounded",
                ["--rom", str(EL19A_ROM), "--profile", "SH7058", "--scan-strategy", "helper-first", "--helper-call-flow-mode", "bounded"],
                work_dir / "el19a_helper_bounded",
                work_dir,
                reuse_existing=effective_reuse,
                keep_addrs=el19a_keep_addrs,
            )
            runs["el19a_helper_cfg"] = _run_scantool(
                "el19a_helper_cfg",
                [
                    "--rom", str(EL19A_ROM), "--profile", "SH7058",
                    "--scan-strategy", "helper-first", "--helper-call-flow-mode", "cfg",
                    "--compare-run-dir", str(work_dir / "el19a_helper_bounded"),
                ],
                work_dir / "el19a_helper_cfg",
                work_dir,
                reuse_existing=effective_reuse,
                keep_addrs=el19a_keep_addrs,
            )
            runs["el19a_pattern_first"] = _run_scantool(
                "el19a_pattern_first",
                [
                    "--rom", str(EL19A_ROM), "--profile", "SH7058",
                    "--scan-strategy", "pattern-first",
                    "--compare-run-dir", str(work_dir / "el19a_helper_bounded"),
                ],
                work_dir / "el19a_pattern_first",
                work_dir,
                reuse_existing=effective_reuse,
                keep_addrs=el19a_keep_addrs,
            )
            if prune_tmp:
                shutil.rmtree(work_dir / "el19a_pattern_first", ignore_errors=True)
            runs["el19a_hybrid_bounded"] = _run_scantool(
                "el19a_hybrid_bounded",
                [
                    "--rom", str(EL19A_ROM), "--profile", "SH7058",
                    "--scan-strategy", "hybrid", "--helper-call-flow-mode", "bounded",
                    "--compare-run-dir", str(work_dir / "el19a_helper_bounded"),
                ],
                work_dir / "el19a_hybrid_bounded",
                work_dir,
                reuse_existing=effective_reuse,
                keep_addrs=el19a_keep_addrs,
            )
            if prune_tmp:
                shutil.rmtree(work_dir / "el19a_helper_bounded", ignore_errors=True)
                shutil.rmtree(work_dir / "el19a_hybrid_bounded", ignore_errors=True)
            runs["el19a_hybrid_cfg"] = _run_scantool(
                "el19a_hybrid_cfg",
                [
                    "--rom", str(EL19A_ROM), "--profile", "SH7058",
                    "--scan-strategy", "hybrid", "--helper-call-flow-mode", "cfg",
                    "--compare-run-dir", str(work_dir / "el19a_helper_cfg"),
                ],
                work_dir / "el19a_hybrid_cfg",
                work_dir,
                reuse_existing=effective_reuse,
                keep_addrs=el19a_keep_addrs,
            )
            if prune_tmp:
                shutil.rmtree(work_dir / "el19a_helper_cfg", ignore_errors=True)
                shutil.rmtree(work_dir / "el19a_hybrid_cfg", ignore_errors=True)

        # 2. EM43A controlled runs
        if args.cohort in ("all", "em43a", "assemble"):
            runs["em43a_helper_bounded_alias"] = _run_scantool(
                "em43a_helper_bounded_alias",
                [
                    "--rom", str(EM43A_ROM), "--profile", "SH7058",
                    "--scan-strategy", "helper-first", "--helper-call-flow-mode", "bounded",
                    "--address-map", str(EM43A_ALIAS),
                ],
                work_dir / "em43a_helper_bounded_alias",
                work_dir,
                reuse_existing=effective_reuse,
                keep_addrs=em43a_keep_addrs,
            )
            runs["em43a_helper_cfg_alias"] = _run_scantool(
                "em43a_helper_cfg_alias",
                [
                    "--rom", str(EM43A_ROM), "--profile", "SH7058",
                    "--scan-strategy", "helper-first", "--helper-call-flow-mode", "cfg",
                    "--address-map", str(EM43A_ALIAS),
                    "--calibration-anchors", str(EM43A_ANCHORS),
                    "--compare-run-dir", str(work_dir / "em43a_helper_bounded_alias"),
                ],
                work_dir / "em43a_helper_cfg_alias",
                work_dir,
                reuse_existing=effective_reuse,
                keep_addrs=em43a_keep_addrs,
            )
            if prune_tmp:
                shutil.rmtree(work_dir / "em43a_helper_bounded_alias", ignore_errors=True)
            runs["em43a_pattern_first_no_alias"] = _run_scantool(
                "em43a_pattern_first_no_alias",
                [
                    "--rom", str(EM43A_ROM), "--profile", "SH7058",
                    "--scan-strategy", "pattern-first",
                ],
                work_dir / "em43a_pattern_first_no_alias",
                work_dir,
                reuse_existing=effective_reuse,
                keep_addrs=em43a_keep_addrs,
                keep_vec_ids=True,
            )
            runs["em43a_pattern_first_alias"] = _run_scantool(
                "em43a_pattern_first_alias",
                [
                    "--rom", str(EM43A_ROM), "--profile", "SH7058",
                    "--scan-strategy", "pattern-first",
                    "--address-map", str(EM43A_ALIAS),
                    "--calibration-anchors", str(EM43A_ANCHORS),
                    "--compare-run-dir", str(work_dir / "em43a_pattern_first_no_alias"),
                ],
                work_dir / "em43a_pattern_first_alias",
                work_dir,
                reuse_existing=effective_reuse,
                keep_addrs=em43a_keep_addrs,
                keep_vec_ids=True,
            )
            if prune_tmp:
                shutil.rmtree(work_dir / "em43a_pattern_first_no_alias", ignore_errors=True)
                shutil.rmtree(work_dir / "em43a_pattern_first_alias", ignore_errors=True)
            runs["em43a_hybrid_cfg_alias"] = _run_scantool(
                "em43a_hybrid_cfg_alias",
                [
                    "--rom", str(EM43A_ROM), "--profile", "SH7058",
                    "--scan-strategy", "hybrid", "--helper-call-flow-mode", "cfg",
                    "--address-map", str(EM43A_ALIAS),
                    "--calibration-anchors", str(EM43A_ANCHORS),
                    "--compare-run-dir", str(work_dir / "em43a_helper_cfg_alias"),
                ],
                work_dir / "em43a_hybrid_cfg_alias",
                work_dir,
                reuse_existing=effective_reuse,
                keep_addrs=em43a_keep_addrs,
            )
            if prune_tmp:
                shutil.rmtree(work_dir / "em43a_helper_cfg_alias", ignore_errors=True)
                shutil.rmtree(work_dir / "em43a_hybrid_cfg_alias", ignore_errors=True)

        # 3. Cross-ROM CLI run: EL19A vs EM43A pattern-first
        if args.cohort in ("all", "cross_rom", "assemble"):
            runs["el19a_vs_em43a_pattern"] = _run_scantool(
                "el19a_vs_em43a_pattern",
                [
                    "--rom", str(EL19A_ROM), "--profile", "SH7058",
                    "--scan-strategy", "pattern-first",
                    "--compare-rom", str(EM43A_ROM),
                    "--compare-address-map", str(EM43A_ALIAS),
                ],
                work_dir / "el19a_vs_em43a_pattern",
                work_dir,
                reuse_existing=effective_reuse,
                keep_addrs=None,
                keep_cross_corr=True,
            )
            if prune_tmp:
                shutil.rmtree(work_dir / "el19a_vs_em43a_pattern", ignore_errors=True)

        if args.cohort in ("el19a", "em43a", "cross_rom"):
            print(json.dumps({
                "cohort": args.cohort,
                "completed_runs": list(runs.keys()),
                "work_dir": str(work_dir),
            }, indent=2))
            return 0

        el19a_eval = _evaluate_el19a(runs, el19a_rom_axes)
        em43a_eval = _evaluate_em43a(runs, em43a_anchor_doc)
        cross_eval = _evaluate_cross_rom(runs["el19a_vs_em43a_pattern"], el19a_rom_axes)

        run_summaries = {name: _extract_run_metrics(run, tool_pins) for name, run in runs.items()}
        run_source_state = _build_run_source_state(runs, tool_pins)

        report = {
            "schema": "wo90344-pattern-first-axis-benchmark-v2",
            "output_schema_version": "2.0.0",
            "work_order": "WO90344",
            "governing_calibration": "WO90341",
            "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "input_pins": input_pins,
            "tool_pins": tool_pins,
            "run_source_state": run_source_state,
            "run_summaries": run_summaries,
            "el19a_evaluation": el19a_eval,
            "em43a_evaluation": em43a_eval,
            "cross_rom_correspondence": cross_eval,
            "portability": {
                "held_out_sh705x_portability": "UNVERIFIED",
                "reason": "No separately held-out SH705x ROM with independent paired axis ground truth is available in this workspace execution.",
                "related_m4r_variants_independent": False,
                "precision_claimed": False,
                "precision_note": "Candidate additions without an independently adjudicated negative set represent review-load proxies, not false-positive rates.",
            },
            "safety_and_scope": {
                "labels_joined_after_discovery_only": True,
                "expected_positives_used_as_seeds": False,
                "target_rom_or_xml_modified": False,
                "helper_first_preserved_unchanged": True,
                "unmapped_addresses_coerced": False,
                "is_target_proof": False,
                "semantic_equivalence_asserted": False,
            },
        }

        out_json = ROOT / OUT_JSON
        out_md = ROOT / OUT_MD
        out_json.write_text(json.dumps(report, indent=2, sort_keys=False) + "\n", encoding="utf-8")
        out_md.write_text(_render_markdown(report), encoding="utf-8")

        summary_print = {
            "out_json": str(OUT_JSON),
            "out_json_sha256": _sha256_file(out_json),
            "out_md": str(OUT_MD),
            "out_md_sha256": _sha256_file(out_md),
            "el19a_pattern_first_exact_recall": el19a_eval["per_run"]["el19a_pattern_first"]["vector_discovery_recall"]["combined_exact_tuple_count"],
            "el19a_hybrid_cfg_exact_recall": el19a_eval["per_run"]["el19a_hybrid_cfg"]["vector_discovery_recall"]["combined_exact_tuple_count"],
            "em43a_pattern_first_helper_axes": em43a_eval["per_run"]["em43a_pattern_first_alias"]["by_anchor_class"]["helper_axis_positive"]["pattern_start_hit"],
            "em43a_hybrid_cfg_helper_axes": em43a_eval["per_run"]["em43a_hybrid_cfg_alias"]["by_anchor_class"]["helper_axis_positive"]["combined_any_hit"],
            "held_out_sh705x_portability": report["portability"]["held_out_sh705x_portability"],
        }
        print(json.dumps(summary_print, indent=2))
        return 0
    finally:
        if args.cohort in ("all", "assemble") and not args.keep_work_dir and work_dir.exists():
            shutil.rmtree(work_dir, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
