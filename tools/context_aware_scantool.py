#!/usr/bin/env python3
"""Single-run façade over existing SH705x scan and evidence components.

The command is read-only with respect to input ROMs and calibration XML. It
writes a separate output package containing the canonical per-address
catalogue, an explainable whole-run dossier, and a source-pinned run manifest.
No sibling ROMs or optional evidence sources are discovered implicitly.
"""
from __future__ import annotations

import argparse
import contextlib
import gzip
import hashlib
import io
import json
import os
import sys
import tempfile
import traceback
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
for candidate in (str(ROOT), str(TOOLS)):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

_DEPENDENCY_IMPORT_ERROR: Optional[dict[str, str]] = None
try:
    from nissan_sh705x_address_aliases import apply_address_aliases, validate_address_alias_map  # noqa: E402
    from sh7058_cross_rom_scanner import (  # noqa: E402
        build_scan_export,
        discover_helpers,
        extract_calls,
    )
    from sh705x_discovery_v2 import (  # noqa: E402
        extract_implicit_grids,
        to_per_address_catalogue,
    )
    from sh705x_rom_loader import load_any_rom, parse_nissan_metadata  # noqa: E402
    from romraider_ref_index import build_reference_index, match_target_against_index  # noqa: E402
    from lib.romtool.application_context import resolve_image_application_context  # noqa: E402
    from lib.romtool.context_scan import (  # noqa: E402
        atomic_write_gzip_json,
        atomic_write_json,
        build_run_dossier,
        build_run_manifest,
        build_scan_diff,
        sha256_file,
        source_record,
        stable_identity_sha256,
    )
    from lib.romtool.exemplar_templates import (  # noqa: E402
        load_exemplar_index,
        match_exemplars,
    )
    from lib.romtool.cross_rom_axis_reader import (  # noqa: E402
        compare_rom_profiles,
        profile_rom_tables_and_readers,
    )
    from lib.romtool.evidence.reader_trace_provider import ReaderTraceProvider  # noqa: E402
    from lib.romtool.evidence.variant_provider import VariantProvider  # noqa: E402
    from lib.romtool.evidence.direct_reader_audit_provider import (  # noqa: E402
        TARGET_DECODED_ROM_SHA256 as DIRECT_READER_TARGET_ROM_SHA256,
        load_direct_reader_audit,
    )
    from lib.romtool.evidence.access_index_provider import AccessIndexProvider  # noqa: E402
    from lib.romtool.evidence.diagnostic_provider import (  # noqa: E402
        DiagnosticProvider,
        DtcProvider,
        filter_dtc_payload,
    )
    from lib.romtool.processors.sh705x_direct import discover_direct_rom_reads  # noqa: E402
    from lib.romtool.pattern_axis_discovery import (  # noqa: E402
        associate_vectors_to_tables,
        classify_cross_rom_vector_correspondence,
        classify_rom_regions,
        discover_pattern_vectors,
        discover_target_local_table_candidates,
    )
    from lib.romtool.axis_isolation import (  # noqa: E402
        adjudicate_table_dimensions,
        build_axis_isolation_records,
        resolve_table_dimensions,
    )
    from lib.romtool.axis_clusters import (  # noqa: E402
        build_axis_cluster_registry,
        build_unavailable_axis_cluster_registry,
    )
    from lib.romtool.semantic_context_portability import build_portable_query_context  # noqa: E402
except Exception as exc:
    # Keep the CLI importable so main() can write a failure manifest if a
    # required module or one of its transitive imports is missing.
    _DEPENDENCY_IMPORT_ERROR = {"type": type(exc).__name__, "message": str(exc)}

TOOL_NAME = "context_aware_scantool.py"
TOOL_VERSION = "0.1.0"


def _json_load(path: Path) -> Any:
    opener = gzip.open if path.suffix.lower() == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        return json.load(stream)


def _hash_specs(values: Sequence[str]) -> dict[str, str]:
    result: dict[str, str] = {}
    for raw in values:
        if "=" not in raw:
            raise ValueError("expected NAME=SHA256, got {!r}".format(raw))
        name, digest = raw.split("=", 1)
        name = Path(name).name.strip()
        digest = digest.strip().lower()
        if not name or len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
            raise ValueError("invalid NAME=SHA256 value {!r}".format(raw))
        result[name] = digest
    return result


def _sha256_file_local(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _source_record_local(
    source_id: str,
    path: str | Path,
    *,
    evidence_class: str,
    required: bool = False,
) -> dict[str, Any]:
    source_path = Path(path)
    exists = source_path.is_file()
    observed = _sha256_file_local(source_path) if exists else ""
    reason = "" if exists else ("required_source_missing" if required else "optional_source_not_present")
    return {
        "source_id": str(source_id),
        "path": str(source_path),
        "availability_state": "available" if exists else "unavailable",
        "required": bool(required),
        "evidence_class": str(evidence_class),
        "expected_sha256": None,
        "observed_sha256": observed or None,
        "size_bytes": source_path.stat().st_size if exists else None,
        "reason": reason,
    }


def _atomic_write_json_local(path: str | Path, value: Any) -> dict[str, Any]:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
    fd, temp_name = tempfile.mkstemp(prefix=target.name + ".", suffix=".tmp", dir=str(target.parent))
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, target)
    except Exception:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise
    return {"path": str(target), "sha256": hashlib.sha256(payload).hexdigest(), "size_bytes": len(payload)}


def _atomic_write_compact_json_local(path: str | Path, value: Any) -> dict[str, Any]:
    """Write deterministic compact JSON by streaming to disk for large decision files."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=target.name + ".", suffix=".tmp", dir=str(target.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, target)
    except Exception:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise
    return {"path": str(target), "sha256": _sha256_file_local(target), "size_bytes": target.stat().st_size}


def _portable_artifact_rows(
    artifacts: Sequence[Mapping[str, Any]],
    out_dir: str | Path,
) -> list[dict[str, Any]]:
    """Store run-output artifact paths relative to the run directory."""
    root = Path(out_dir).resolve()
    portable: list[dict[str, Any]] = []
    for source in artifacts:
        row = dict(source)
        raw_path = row.get("path")
        if raw_path:
            try:
                row["path"] = Path(str(raw_path)).resolve().relative_to(root).as_posix()
            except (OSError, ValueError, RuntimeError):
                # External input paths remain as recorded.
                pass
        portable.append(row)
    return portable


def _write_preflight_failure(
    out_dir: Path,
    command_line: Sequence[str],
    target_path: Path,
    args: Any,
    tool_sources: Sequence[Mapping[str, Any]],
    stages: Mapping[str, Mapping[str, Any]],
    errors: Sequence[str],
) -> int:
    target_exists = target_path.is_file()
    logs = {
        str(name) + ".stderr": str(value.get("reason") or "")
        for name, value in stages.items()
        if value.get("status") == "failed"
    }
    log_artifact = _atomic_write_json_local(out_dir / "run_logs.json", logs)
    target = {
        "input_path": str(target_path),
        "container_sha256": _sha256_file_local(target_path) if target_exists else None,
        "container_size_bytes": target_path.stat().st_size if target_exists else None,
        "decoded_rom_sha256": None,
        "decoded_rom_size_bytes": None,
        "processor_profile": args.profile,
        "address_space": args.address_space,
    }
    manifest = {
        "schema": "context-aware-sh705x-run-manifest-v1",
        "python_version": sys.version.split()[0],
        "working_directory": os.getcwd(),
        "command_line": [TOOL_NAME] + [str(value) for value in command_line],
        "exit_status": 1,
        "run_status": "failure",
        "target": target,
        "tool_sources": sorted([dict(row) for row in tool_sources], key=lambda row: str(row.get("path") or "")),
        "sources": [],
        "stages": {str(k): dict(v) for k, v in sorted(stages.items())},
        "artifacts": _portable_artifact_rows([log_artifact], out_dir),
        "logs": {"run_logs.json": log_artifact["sha256"]},
        "warnings": [],
        "errors": sorted({str(value) for value in errors}),
        "manifest_policy": {
            "deterministic": True,
            "timestamps_included": False,
            "manifest_self_hash": "omitted to avoid recursive hashing",
            "all_artifacts_except_this_manifest_are_hash_pinned": True,
        },
    }
    manifest["deterministic_id"] = stable_identity_sha256(manifest)
    manifest_result = _atomic_write_json_local(out_dir / "run_manifest.json", manifest)
    print(json.dumps({
        "run_status": "failure",
        "exit_status": 1,
        "manifest": manifest_result,
        "tool_source_count": len(tool_sources),
    }, indent=2, sort_keys=True))
    return 1


def _stage(
    name: str,
    action,
    stages: dict[str, dict[str, Any]],
    logs: dict[str, str],
    *,
    required: bool,
    errors: list[str],
    warnings: list[str],
):
    stdout, stderr = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            value = action()
        stages[name] = {**stages.get(name, {}), "status": "completed", "required": required}
        logs[name + ".stdout"] = stdout.getvalue()
        logs[name + ".stderr"] = stderr.getvalue()
        return value
    except Exception as exc:  # stage errors are captured into the run manifest
        message = "{}: {}".format(type(exc).__name__, exc)
        stages[name] = {**stages.get(name, {}), "status": "failed", "required": required, "reason": message}
        logs[name + ".stdout"] = stdout.getvalue()
        logs[name + ".stderr"] = stderr.getvalue() + traceback.format_exc()
        if required:
            errors.append("{}: {}".format(name, message))
        else:
            warnings.append("{}: {}".format(name, message))
        return None


def _not_requested(provider_id: str, evidence_class: str, reason: str) -> dict[str, Any]:
    return {
        "provider_id": provider_id,
        "schema_version": "sh705x-evidence-provider-v1",
        "availability_state": "not_requested",
        "reason": reason,
        "evidence_class": evidence_class,
        "source_paths": [],
        "source_hashes": {},
        "payload": {},
        "payload_reference": None,
    }


def _add_source(
    sources: list[dict[str, Any]],
    seen: set[tuple[str, str]],
    source_id: str,
    path: Path,
    evidence_class: str,
    *,
    required: bool = False,
    expected_sha256: str = "",
) -> dict[str, Any]:
    row = source_record(
        source_id,
        path,
        evidence_class=evidence_class,
        required=required,
        expected_sha256=expected_sha256,
    )
    key = (source_id, str(path))
    if key not in seen:
        sources.append(row)
        seen.add(key)
    return row


def _positive_int(raw: str) -> int:
    value = int(raw)
    if value <= 0:
        raise argparse.ArgumentTypeError("value must be positive")
    return value


def _address_arg(raw: str) -> int:
    try:
        value = int(raw, 0)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("address must be an integer or 0x-prefixed hexadecimal value") from exc
    if value < 0:
        raise argparse.ArgumentTypeError("address must be nonnegative")
    return value


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=TOOL_NAME,
        description="Read-only SH705x structural scan with optional hash-pinned evidence joins.",
    )
    parser.add_argument("--rom", required=True, help="Target BIN/ZIP/S19/HEX/DAT/OLS/OsirisROM input")
    parser.add_argument("--out-dir", required=True, help="New output directory for this run")
    parser.add_argument(
        "--profile", default="UNKNOWN", choices=("UNKNOWN", "SH7055", "SH7058"),
        help="Explicit processor profile; UNKNOWN is not inferred as SH7058.",
    )
    parser.add_argument(
        "--address-space", default="file_offset",
        choices=("file_offset",),
        help="Scanner candidates are decoded-image offsets; ROM-EA translation is not yet implemented.",
    )
    parser.add_argument("--a2l", action="append", default=[], help="Optional A2L reference source (repeatable)")
    parser.add_argument("--xml-source", action="append", default=[], help="Optional XML reference source (repeatable)")
    parser.add_argument("--donor-rom", action="append", default=[], help="Optional donor ROM reference source (repeatable)")
    parser.add_argument("--reference-index", help="Optional prebuilt relational reference index (.json or .json.gz)")
    parser.add_argument("--expected-reference-sha256", help="Required SHA-256 pin when --reference-index is used")
    parser.add_argument("--expected-reference-source-hash", action="append", default=[],
                        help="Optional source pin NAME=SHA256 for an A2L/XML/donor-ROM file")
    parser.add_argument("--masterrom-context", help="Optional MasterROM context JSON or deterministic .json.gz")
    parser.add_argument("--expected-masterrom-sha256", help="Required SHA-256 pin when --masterrom-context is supplied")
    parser.add_argument("--reader-source", action="append", default=[],
                        help="Optional reader trace JSON/TSV source (repeatable)")
    parser.add_argument(
        "--include-pinned-direct-reader-audit",
        action="store_true",
        help="Import the existing hash-pinned WO70090 EL19A listing audit as separate evidence; does not run a new reader scan or inject candidates.",
    )
    parser.add_argument("--expected-reader-hash", action="append", default=[],
                        help="Optional reader source pin NAME=SHA256 (repeatable)")
    parser.add_argument("--variant-source", action="append", default=[],
                        help="Optional variant/cross-ROM JSON/TSV source (repeatable)")
    parser.add_argument("--access-index-dir", help="Optional EL19A static access-index directory; validates exact raw ROM MD5 and listing SHA-256")
    parser.add_argument("--diagnostic-index-dir", help="Optional EL19A diagnostic-index directory; validates exact raw ROM MD5 and listing SHA-256")
    parser.add_argument("--dtc-index-dir", help="Optional WO90353 typed 198-slot DTC index directory (writes separate diagnostic_dtc.json artifact; never alters default calibration candidates)")
    parser.add_argument("--dtc-code", help="Optional DTC code filter when --dtc-index-dir is supplied (e.g. P0456)")
    parser.add_argument("--dtc-slot", type=int, help="Optional DTC slot index filter (0..197) when --dtc-index-dir is supplied")
    parser.add_argument("--dtc-helper", help="Optional writer/reader helper filter when --dtc-index-dir is supplied (e.g. sub_A6E1C)")
    parser.add_argument("--dtc-function", help="Optional monitor/caller function filter when --dtc-index-dir is supplied (e.g. sub_76736)")
    parser.add_argument("--index-listing", help="Annotated listing required by the EL19A access/diagnostic providers")
    parser.add_argument("--expected-index-rom-md5", help="Required 32-hex raw ROM MD5 for EL19A access/diagnostic providers")
    parser.add_argument("--expected-index-listing-sha256", help="Required 64-hex listing SHA-256 for EL19A access/diagnostic providers")
    parser.add_argument("--expected-variant-hash", action="append", default=[],
                        help="Optional variant source pin NAME=SHA256 (repeatable)")
    parser.add_argument(
        "--direct-reader-scan",
        action="store_true",
        help="Opt in to a bounded direct-ROM-read scan on a non-EL19A target; requires explicit code start and decoded-image data window. Results stay in a separate inventory, not calibration candidates or axes.",
    )
    parser.add_argument("--direct-reader-code-start", type=_address_arg,
                        help="Explicit decoded-image code start for --direct-reader-scan")
    parser.add_argument("--direct-reader-data-low", type=_address_arg,
                        help="Inclusive decoded-image data-window start for --direct-reader-scan")
    parser.add_argument("--direct-reader-data-high", type=_address_arg,
                        help="Exclusive decoded-image data-window end for --direct-reader-scan")
    parser.add_argument("--compare-rom", action="append", default=[],
                        help="Explicit ROM to profile and compare to the target (repeatable)")
    parser.add_argument("--exemplar-index",
                        help="Optional prebuilt cross-ROM function-role exemplar index (.json or .json.gz)")
    parser.add_argument("--expected-exemplar-index-sha256",
                        help="Required SHA-256 pin when --exemplar-index is used")
    parser.add_argument("--address-map", help="Optional explicit, decoded-ROM-hash-pinned target address alias map")
    parser.add_argument("--compare-address-map", action="append", default=[],
                        help="Optional hash-pinned address alias map for the corresponding --compare-rom (one entry per comparison image)")
    parser.add_argument("--helper-call-flow-mode", choices=("bounded", "cfg"), default="bounded",
                        help="Helper-call argument analysis: unchanged bounded baseline or opt-in path-sensitive CFG")
    parser.add_argument(
        "--scan-strategy",
        choices=("helper-first", "pattern-first", "hybrid"),
        default="helper-first",
        help="Axis/table discovery strategy: default helper-first, independent pattern-first, or hybrid union",
    )
    parser.add_argument("--pattern-min-points", type=_positive_int, default=6,
                        help="Minimum vector length in points for pattern-first / hybrid discovery (default: 6)")
    parser.add_argument("--pattern-min-distinct", type=_positive_int, default=4,
                        help="Minimum distinct decoded values for monotonic pattern vectors >=6 pts (default: 4)")
    parser.add_argument("--pattern-include-32bit", action="store_true",
                        help="Include uint32/int32 interpretations in pattern-first / hybrid discovery")
    parser.add_argument("--pattern-max-controls", type=int, default=64,
                        help="Maximum retained constant_flat and non_monotonic_control samples per run (default: 64)")
    parser.add_argument("--crossrom-window", type=_positive_int, default=128,
                        help="Enhanced helper-call register window for explicitly requested ROM profiles")
    parser.add_argument("--crossrom-cfg", action="store_true",
                        help="Enable bounded CFG for explicitly requested cross-ROM profiles (more expensive)")
    parser.add_argument("--include-uniform-crossrom", action="store_true",
                        help="Include uniform-byte payloads in explicit cross-ROM comparisons")
    parser.add_argument("--compare-run-dir", help="Prior scan output directory containing catalogue.json and run_manifest.json; target SHA-256 must match")
    parser.add_argument("--calibration-anchors", help="Target-hash-pinned anchor-set JSON used only with --compare-run-dir")
    parser.add_argument("--root", default=str(ROOT), help="Repository root for resolving relative inputs")
    return parser


def _resolve(root: Path, raw: str) -> Path:
    path = Path(raw)
    return path if path.is_absolute() else root / path


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = _parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    if args.compare_address_map and len(args.compare_address_map) != len(args.compare_rom):
        parser.error("supply exactly one --compare-address-map for each --compare-rom")
    if args.compare_address_map and not args.compare_rom:
        parser.error("--compare-address-map requires --compare-rom")
    if args.calibration_anchors and not args.compare_run_dir:
        parser.error("--calibration-anchors requires --compare-run-dir")
    if bool(args.exemplar_index) != bool(args.expected_exemplar_index_sha256):
        parser.error("--exemplar-index and --expected-exemplar-index-sha256 must be supplied together")
    command_line = list(argv if argv is not None else sys.argv[1:])
    root = Path(args.root).resolve()
    out_dir = _resolve(root, args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    target_path = _resolve(root, args.rom)
    stages: dict[str, dict[str, Any]] = {}
    logs: dict[str, str] = {}
    sources: list[dict[str, Any]] = []
    source_keys: set[tuple[str, str]] = set()
    tool_sources: list[dict[str, Any]] = []
    artifacts: list[dict[str, Any]] = []
    warnings: list[str] = []
    errors: list[str] = []
    exit_status = 0
    raw_container_sha = _sha256_file_local(target_path) if target_path.is_file() else ""
    raw_container_size = target_path.stat().st_size if target_path.is_file() else None

    tool_paths = [
        Path(__file__),
        TOOLS / "sh7058_cross_rom_scanner.py",
        TOOLS / "osiris_rom_inspector.py",
        TOOLS / "sh705x_discovery_v2.py",
        TOOLS / "sh705x_rom_loader.py",
        TOOLS / "romraider_ref_index.py",
        ROOT / "lib/romtool/context_scan.py",
        ROOT / "lib/romtool/exemplar_templates.py",
        ROOT / "lib/romtool/processors/__init__.py",
        ROOT / "lib/romtool/processors/sh705x.py",
        ROOT / "lib/romtool/profiles/__init__.py",
        ROOT / "lib/romtool/profiles/nissan_sh705x.py",
        ROOT / "lib/romtool/application_context.py",
        ROOT / "lib/romtool/cross_rom_axis_reader.py",
        ROOT / "lib/romtool/processors/sh705x_cfg.py",
        ROOT / "lib/romtool/processors/sh705x_direct.py",
        ROOT / "lib/romtool/evidence/provider.py",
        ROOT / "lib/romtool/evidence/reader_trace_provider.py",
        ROOT / "lib/romtool/evidence/variant_provider.py",
        ROOT / "lib/romtool/evidence/direct_reader_audit_provider.py",
        ROOT / "lib/romtool/evidence/access_index_provider.py",
        ROOT / "lib/romtool/evidence/diagnostic_provider.py",
    ]
    # Pin this shared resolver only for opt-in alias-aware runs so no-map source
    # manifests retain their existing tool list and identities.
    if args.address_map or args.compare_address_map:
        tool_paths.append(TOOLS / "nissan_sh705x_address_aliases.py")
    if args.scan_strategy != "helper-first":
        tool_paths.append(ROOT / "lib/romtool/pattern_axis_discovery.py")
    for tool_path in tool_paths:
        tool_row = _source_record_local(
            "tool:" + tool_path.name,
            tool_path,
            evidence_class="tooling",
            required=True,
        )
        if tool_path == Path(__file__):
            tool_row["tool_version"] = TOOL_VERSION
        tool_sources.append(tool_row)

    unavailable_tool_sources = [
        row for row in tool_sources
        if row.get("required") and row.get("availability_state") != "available"
    ]
    if unavailable_tool_sources:
        reason = "; ".join(
            "{}: {}".format(row.get("path"), row.get("reason") or row.get("availability_state"))
            for row in unavailable_tool_sources
        )
        stages["tool_source_integrity"] = {
            "status": "failed",
            "required": True,
            "unavailable_count": len(unavailable_tool_sources),
            "reason": reason,
        }
        errors.append("required tool source integrity failure: " + reason)
    else:
        stages["tool_source_integrity"] = {
            "status": "completed",
            "required": True,
            "source_count": len(tool_sources),
        }

    if _DEPENDENCY_IMPORT_ERROR is not None:
        import_reason = "{}: {}".format(
            _DEPENDENCY_IMPORT_ERROR.get("type", "ImportError"),
            _DEPENDENCY_IMPORT_ERROR.get("message", "required dependency import failed"),
        )
        stages["dependency_import"] = {
            "status": "failed",
            "required": True,
            "reason": import_reason,
        }
        errors.append("required dependency import failure: " + import_reason)

    if errors:
        return _write_preflight_failure(
            out_dir, command_line, target_path, args, tool_sources, stages, errors
        )

    target_rom = _stage(
        "target_decode",
        lambda: load_any_rom(target_path),
        stages,
        logs,
        required=True,
        errors=errors,
        warnings=warnings,
    )
    target: dict[str, Any] = {
        "input_path": str(target_path),
        "container_sha256": raw_container_sha or None,
        "container_size_bytes": raw_container_size,
        "decoded_rom_sha256": None,
        "decoded_rom_size_bytes": None,
        "processor_profile": args.profile,
        "address_space": args.address_space,
    }
    catalogue: dict[str, Any] = {"schema": "sh705x-per-address-catalogue-v1", "candidates": [], "observations": [], "axes": []}
    decoded_sha = ""
    cluster_registry_written = False
    reference_matches = None
    masterrom_resolution = None
    cross_comparison = None
    provider_results: list[dict[str, Any]] = []
    direct_reader_audit: Optional[dict[str, Any]] = None
    direct_reader_discovery: Optional[dict[str, Any]] = None
    target_alias_map: Optional[dict[str, Any]] = None
    target_alias_details: Optional[dict[str, Any]] = None

    if target_rom is not None:
        decoded_sha = hashlib.sha256(target_rom).hexdigest()
        target_metadata = _stage(
            "target_metadata",
            lambda: parse_nissan_metadata(target_rom),
            stages,
            logs,
            required=False,
            errors=errors,
            warnings=warnings,
        ) or {}
        target.update({
            "decoded_rom_sha256": decoded_sha,
            "decoded_rom_size_bytes": len(target_rom),
            "fid": target_metadata.get("fid"),
            "fid_cpu": target_metadata.get("fid_cpu"),
            "loader_id": target_metadata.get("loader"),
            "loader_offset": target_metadata.get("loader_addr"),
            "fid_offset": target_metadata.get("fid_addr"),
            "metadata": target_metadata,
        })
        sources.append({
            "source_id": "target-rom",
            "path": str(target_path),
            "availability_state": "available",
            "required": True,
            "evidence_class": "target",
            "expected_sha256": None,
            "observed_sha256": raw_container_sha,
            "decoded_sha256": decoded_sha,
            "size_bytes": raw_container_size,
            "decoded_size_bytes": len(target_rom),
            "reason": "",
        })

        target_pattern_doc: Optional[dict[str, Any]] = None

        def _scan():
            nonlocal direct_reader_discovery, target_alias_map, target_alias_details, target_pattern_doc
            if args.scan_strategy == "pattern-first":
                helpers = {}
                cfg_coverage = None
                calls = []
            else:
                helpers = discover_helpers(target_rom)
                cfg_coverage = [] if args.helper_call_flow_mode == "cfg" else None
                calls = extract_calls(
                    target_rom, helpers, flow_mode=args.helper_call_flow_mode,
                    cfg_coverage_out=cfg_coverage,
                )
            alias_stats = None
            if args.address_map:
                map_path = _resolve(root, args.address_map)
                map_source = _add_source(
                    sources, source_keys, "target-address-alias-map", map_path,
                    "catalogue", required=True,
                )
                if map_source.get("availability_state") != "available":
                    stages["address_aliases"] = {
                        "status": "failed",
                        "reason": map_source.get("reason") or "map source unavailable",
                        "path": str(map_path),
                    }
                    raise ValueError("target address alias map unavailable: {}".format(map_source.get("reason")))
                raw_map = _json_load(map_path)
                ok, alias_errors, normalized = validate_address_alias_map(
                    raw_map, decoded_sha, len(target_rom)
                )
                if not ok:
                    stages["address_aliases"] = {
                        "status": "failed",
                        "reason": "; ".join(alias_errors),
                        "map_path": str(map_path),
                        "observed_sha256": map_source.get("observed_sha256"),
                    }
                    raise ValueError("target address alias map validation failed: " + "; ".join(alias_errors))
                target_alias_map = normalized
                target_alias_details = {
                    "path": str(map_path),
                    "file_sha256": map_source.get("observed_sha256"),
                    "file_size_bytes": map_source.get("size_bytes"),
                    "schema": normalized["schema"],
                    "alias_map_id": normalized["alias_id"],
                    "target_rom_sha256": normalized["target_rom_sha256"],
                    "alias_count": len(normalized["aliases"]),
                }
                alias_stats = apply_address_aliases(calls, target_alias_map, target_rom)
                target["address_alias_map"] = dict(target_alias_details)
                stages["address_aliases"] = {
                    "status": "completed",
                    **target_alias_details,
                    **alias_stats,
                }
            scan_doc = build_scan_export(
                str(target_path), target_rom, helpers, calls,
                cfg_coverage=cfg_coverage,
            )
            if target_alias_map is not None and target_alias_details is not None:
                scan_doc["address_alias_resolution"] = {
                    "map": dict(target_alias_details),
                    "stats": dict(alias_stats or {}),
                    "semantic_equivalence_asserted": False,
                    "is_target_proof": False,
                }
                artifacts.append(atomic_write_json(
                    out_dir / "address_alias_resolution.json",
                    scan_doc["address_alias_resolution"],
                ))

            if args.direct_reader_scan:
                bounds = (
                    args.direct_reader_code_start,
                    args.direct_reader_data_low,
                    args.direct_reader_data_high,
                )
                if any(value is None for value in bounds):
                    reason = "--direct-reader-scan requires --direct-reader-code-start, --direct-reader-data-low, and --direct-reader-data-high"
                    stages["direct_reader_scan"] = {"status": "unavailable", "reason": reason}
                    warnings.append("direct_reader_scan: " + reason)
                elif decoded_sha.lower() == DIRECT_READER_TARGET_ROM_SHA256:
                    reason = "live direct-reader scan is blocked for the pinned EL19A target while WO90258 owns the active sink-first target-reader discovery; use the existing pinned audit import instead"
                    stages["direct_reader_scan"] = {"status": "unavailable", "reason": reason}
                    warnings.append("direct_reader_scan: " + reason)
                else:
                    direct_reader_discovery = _stage(
                        "direct_reader_scan",
                        lambda: discover_direct_rom_reads(
                            target_rom,
                            code_start=args.direct_reader_code_start,
                            data_low=args.direct_reader_data_low,
                            data_high=args.direct_reader_data_high,
                            helper_addresses=helpers.keys(),
                            ram_aliases=(target_alias_map or {}).get("aliases", []),
                            evidence_ref="ev:context-aware-scantool:direct-reader:" + decoded_sha,
                            data_window_basis=(
                                "explicit user-supplied decoded-image interval "
                                "[0x{:X},0x{:X}); no physical semantics inferred"
                            ).format(args.direct_reader_data_low, args.direct_reader_data_high),
                        ),
                        stages,
                        logs,
                        required=False,
                        errors=errors,
                        warnings=warnings,
                    )
                    if direct_reader_discovery is not None:
                        direct_path = out_dir / "direct_reader_discovery.json"
                        artifacts.append(atomic_write_json(direct_path, direct_reader_discovery))
                        stages["direct_reader_scan"].update({
                            "candidate_count": len(direct_reader_discovery.get("candidates") or []),
                            "observation_count": len(direct_reader_discovery.get("observations") or []),
                            "coverage": dict(direct_reader_discovery.get("coverage") or {}),
                        })
            else:
                stages["direct_reader_scan"] = {
                    "status": "not_requested",
                    "reason": "No explicit direct-reader scan window supplied",
                }

            scan_path = out_dir / "scan_export.json"
            artifacts.append(atomic_write_json(scan_path, scan_doc))
            stages["scan"] = {
                "status": "completed",
                "helper_count": len(helpers),
                "helper_call_flow_mode": args.helper_call_flow_mode,
                "call_count": len(scan_doc.get("calls") or []),
                "resolved_call_count": (scan_doc.get("summary") or {}).get("resolved_call_count", 0),
                "unresolved_call_count": (scan_doc.get("summary") or {}).get("unresolved_call_count", 0),
                "cfg_function_count": (scan_doc.get("cfg_coverage") or {}).get("function_count"),
                "cfg_function_counts_by_status": (scan_doc.get("cfg_coverage") or {}).get("function_counts_by_status"),
                "cfg_termination_counts": (scan_doc.get("cfg_coverage") or {}).get("termination_counts"),
            }
            if args.scan_strategy != "helper-first":
                stages["scan"]["scan_strategy"] = args.scan_strategy
            cat = to_per_address_catalogue(
                scan_doc,
                address_space=args.address_space,
                processor_profile=args.profile,
                direct_reader_discovery=direct_reader_discovery,
            )
            cat["implicit_grids"] = {} if args.scan_strategy == "pattern-first" else extract_implicit_grids(target_rom, helpers)
            cat["target_identity"] = dict(target)

            if args.scan_strategy in ("pattern-first", "hybrid"):
                region_cov = classify_rom_regions(
                    target_rom,
                    address_space=args.address_space,
                    address_alias_map=target_alias_map,
                    alias_map_sha256=(target_alias_details or {}).get("file_sha256"),
                    fill_boundary_margin=4 if args.pattern_include_32bit else 2,
                )
                pattern_res = discover_pattern_vectors(
                    target_rom,
                    address_space=args.address_space,
                    region_coverage=region_cov,
                    address_alias_map=target_alias_map,
                    alias_map_sha256=(target_alias_details or {}).get("file_sha256"),
                    target_rom_sha256=decoded_sha,
                    input_path=str(target_path),
                    container_sha256=raw_container_sha or None,
                    min_points=int(args.pattern_min_points),
                    min_distinct=int(args.pattern_min_distinct),
                    include_32bit=bool(args.pattern_include_32bit),
                    max_controls=max(0, int(args.pattern_max_controls)),
                )
                target_local_table_provider = None
                if args.scan_strategy in ("pattern-first", "hybrid"):
                    target_local_table_provider = discover_target_local_table_candidates(
                        target_rom,
                        pattern_res["vectors"],
                        region_coverage=region_cov,
                        address_space=args.address_space,
                        target_rom_sha256=decoded_sha,
                    )
                assoc_res = associate_vectors_to_tables(
                    pattern_res["vectors"],
                    candidates=cat.get("candidates") or [],
                    direct_reader_candidates=cat.get("direct_reader_candidates") or [],
                    observations=cat.get("observations") or [],
                    helper_axes=cat.get("axes") or [],
                    table_candidates=(target_local_table_provider or {}).get("candidates") or (),
                    implicit_grids=cat.get("implicit_grids") or {},
                )
                context_by_addr = build_portable_query_context(
                    cat,
                    target_rom_sha256=decoded_sha,
                    processor_profile=args.profile,
                )["context_by_address"]
                axis_isolation_records = build_axis_isolation_records(
                    pattern_res["vectors"],
                    associations=assoc_res,
                    helper_axes=cat.get("axes") or [],
                    observations=cat.get("observations") or [],
                    context_by_address=context_by_addr,
                )
                decisions_doc = adjudicate_table_dimensions(axis_isolation_records)
                decisions_artifact = _atomic_write_compact_json_local(
                    out_dir / "table_binding_decisions.json", decisions_doc
                )
                artifacts.append(decisions_artifact)
                axis_isolation_summary = {
                    "total": len(axis_isolation_records),
                    "selected": sum(1 for r in axis_isolation_records if r["adjudication"]["status"] == "selected"),
                    "ambiguous": sum(1 for r in axis_isolation_records if r["adjudication"]["status"] == "ambiguous"),
                    "abstained": sum(1 for r in axis_isolation_records if r["adjudication"]["status"] == "abstained"),
                    "binding_dispositions": dict((decisions_doc.get("summary") or {}).get("decisions_by_disposition") or {}),
                }
                helper_addrs = {
                    (int(a["address"]), str(a.get("axis_type") or a.get("type") or "").lower(), int(a["count"]))
                    for a in (cat.get("axes") or [])
                    if a.get("address") is not None and a.get("count") is not None
                }
                pattern_addrs = {
                    (int(v["address"]), str(v["element_type"]), int(v["count"]))
                    for v in pattern_res["vectors"]
                }
                provider_comparison = {
                    "scan_strategy": args.scan_strategy,
                    "helper_axis_vector_count": len(cat.get("axes") or []),
                    "pattern_vector_count": len(pattern_res["vectors"]),
                    "exact_tuple_overlap_count": len(helper_addrs & pattern_addrs),
                    "helper_only_tuple_count": len(helper_addrs - pattern_addrs),
                    "pattern_only_tuple_count": len(pattern_addrs - helper_addrs),
                }
                target_pattern_doc = {
                    **pattern_res,
                    "scan_strategy": args.scan_strategy,
                    "provider_comparison": provider_comparison,
                    "associations": assoc_res,
                    "axis_isolation_summary": axis_isolation_summary,
                    "table_binding_decisions_summary": decisions_doc["summary"],
                    "table_binding_decisions_artifact": "table_binding_decisions.json",
                    "table_binding_decisions_sha256": decisions_artifact["sha256"],
                    "target_local_table_candidate_summary": (
                        {
                            "summary": (target_local_table_provider or {}).get("summary"),
                            "configuration": (target_local_table_provider or {}).get("configuration"),
                            "evidence_policy": (target_local_table_provider or {}).get("evidence_policy"),
                        }
                        if target_local_table_provider is not None
                        else {"enabled": False, "reason": "scan_strategy_does_not_request_pattern_table_provider"}
                    ),
                    "context_summary": {"address_count": len(context_by_addr)},
                    "axis_isolation_records": axis_isolation_records,
                }
                pat_artifact = _atomic_write_compact_json_local(out_dir / "pattern_axis_discovery.json", target_pattern_doc)
                with (out_dir / "axis_isolation.jsonl").open("w", encoding="utf-8") as fh:
                    for rec in axis_isolation_records:
                        fh.write(json.dumps(rec, sort_keys=True, separators=(",", ":")) + "\n")
                artifacts.append(pat_artifact)
                cat["pattern_axis_discovery"] = {
                    "schema": pattern_res["schema"],
                    "scan_strategy": args.scan_strategy,
                    "artifact": "pattern_axis_discovery.json",
                    "artifact_sha256": pat_artifact["sha256"],
                    "configuration": pattern_res["configuration"],
                    "region_coverage_summary": {
                        "rom_size_bytes": region_cov["rom_size_bytes"],
                        "scanned_bytes": region_cov["scanned_bytes"],
                        "excluded_bytes": region_cov["excluded_bytes"],
                        "unknown_bytes": region_cov["unknown_bytes"],
                        "unsupported_bytes": region_cov["unsupported_bytes"],
                        "region_counts": region_cov["region_counts"],
                    },
                    "summary": pattern_res["summary"],
                    "association_summary": assoc_res["summary"],
                    "provider_comparison": provider_comparison,
                    "binding_decisions_summary": decisions_doc["summary"],
                    "binding_decisions_artifact": "table_binding_decisions.json",
                    "evidence_policy": pattern_res["evidence_policy"],
                }
                stages["pattern_axis_discovery"] = {
                    "status": "completed",
                    "scan_strategy": args.scan_strategy,
                    "vector_count": pattern_res["summary"]["total_vectors_emitted"],
                    "unique_raw_payload_count": pattern_res["summary"]["unique_raw_payload_count"],
                    "association_edge_count": assoc_res["summary"]["edge_count"],
                    "binding_decision_count": decisions_doc["summary"]["total_decisions"],
                    "unbound_vector_count": assoc_res["summary"]["unbound_vector_count"],
                    "scanned_bytes": region_cov["scanned_bytes"],
                    "excluded_bytes": region_cov["excluded_bytes"],
                    "artifact": "pattern_axis_discovery.json",
                }

            cat_path = out_dir / "catalogue.json"
            artifacts.append(atomic_write_json(cat_path, cat))
            stages["catalogue"] = {
                "status": "completed",
                "candidate_count": len(cat.get("candidates") or []),
                "observation_count": len(cat.get("observations") or []),
                "axis_count": len(cat.get("axes") or []),
                "implicit_grid_count": len(cat.get("implicit_grids") or {}),
                "direct_reader_candidate_count": len(cat.get("direct_reader_candidates") or []),
                "direct_reader_observation_count": len(cat.get("direct_reader_observations") or []),
            }
            if isinstance(cat.get("pattern_axis_discovery"), Mapping):
                stages["catalogue"]["pattern_vector_count"] = cat["pattern_axis_discovery"]["summary"]["total_vectors_emitted"]
            return cat

        catalogue = _stage(
            "scan",
            _scan,
            stages,
            logs,
            required=True,
            errors=errors,
            warnings=warnings,
        ) or catalogue
        if stages.get("scan", {}).get("status") == "failed":
            exit_status = 1
    else:
        stages["scan"] = {"status": "skipped", "required": True, "reason": "target_decode_failed"}
        stages["catalogue"] = {"status": "skipped", "reason": "target_decode_failed"}
        stages["direct_reader_scan"] = {"status": "skipped", "reason": "target_decode_failed"}

    portable_context = build_portable_query_context(
        catalogue,
        target_rom_sha256=decoded_sha,
        processor_profile=args.profile,
    )
    query_ctx_art = atomic_write_json(out_dir / "query_site_context.json", portable_context)
    artifacts.append(query_ctx_art)
    stages["query_site_context"] = {
        "status": portable_context["status"],
        "artifact": "query_site_context.json",
        "artifact_sha256": query_ctx_art["sha256"],
        **portable_context["summary"],
    }
    catalogue["query_site_context"] = {
        "artifact": "query_site_context.json",
        "artifact_sha256": query_ctx_art["sha256"],
        "status": portable_context["status"],
        "summary": portable_context["summary"],
        "rom_specific_context_features": portable_context["rom_specific_context_features"],
        "is_target_proof": False,
    }

    # Optional relational reference index: load a pinned index or build only from
    # explicitly supplied reference inputs. Missing sources never become empty success.
    try:
        reference_expected = str(args.expected_reference_sha256 or "").strip().lower()
        reference_hash_pins = _hash_specs(args.expected_reference_source_hash)
    except ValueError as exc:
        reference_hash_pins = {}
        warnings.append("reference_hash_options: {}".format(exc))
        stages["reference_index"] = {"status": "unavailable", "reason": str(exc)}
    else:
        reference_file = _resolve(root, args.reference_index) if args.reference_index else None
        reference_inputs = list(args.a2l) + list(args.xml_source) + list(args.donor_rom)
        if target_rom is None and (reference_file or reference_inputs):
            stages["reference_index"] = {
                "status": "unavailable",
                "reason": "target ROM decode failed; reference matching was not attempted",
            }
            warnings.append(stages["reference_index"]["reason"])
        elif reference_file and reference_inputs:
            stages["reference_index"] = {
                "status": "unavailable",
                "reason": "Choose --reference-index or explicit --a2l/--xml-source/--donor-rom inputs, not both",
            }
            warnings.append(stages["reference_index"]["reason"])
        elif reference_file:
            row = _add_source(
                sources, source_keys, "reference-index", reference_file, "donor",
                expected_sha256=reference_expected,
            )
            if not reference_expected:
                row["availability_state"] = "unavailable"
                row["reason"] = "expected_reference_sha256_required"
                stages["reference_index"] = {
                    "status": "unavailable",
                    "reason": "expected_reference_sha256_required",
                }
                warnings.append("reference_index: expected_reference_sha256_required")
            elif row["availability_state"] != "available":
                stages["reference_index"] = {"status": "unavailable", "reason": row["reason"]}
                warnings.append("reference_index: " + row["reason"])
            else:
                def _load_ref():
                    return _json_load(reference_file)
                ref_index = _stage("reference_index_load", _load_ref, stages, logs,
                                   required=False, errors=errors, warnings=warnings)
                if ref_index is not None:
                    reference_matches = _stage(
                        "reference_match",
                        lambda: match_target_against_index(catalogue, ref_index, target_rom=target_rom),
                        stages, logs, required=False, errors=errors, warnings=warnings,
                    )
                    if reference_matches is not None:
                        artifacts.append(atomic_write_json(out_dir / "reference_matches.json", reference_matches))
                        stages["reference_index"] = {
                            "status": "completed",
                            "source": row,
                            "candidate_count": len(reference_matches.get("candidates") or {}),
                        }
        elif reference_inputs:
            input_paths = [("a2l", args.a2l), ("xml", args.xml_source), ("donor_rom", args.donor_rom)]
            for family, values in input_paths:
                for index, raw in enumerate(values):
                    p = _resolve(root, raw)
                    pin = reference_hash_pins.get(p.name, "")
                    row = _add_source(
                        sources, source_keys, "reference:{}:{}".format(family, index), p, "donor",
                        expected_sha256=pin,
                    )
                    if row["availability_state"] != "available":
                        stages["reference_index"] = {"status": "unavailable", "reason": row["reason"]}
                        warnings.append("reference source {}: {}".format(p, row["reason"]))
            if stages.get("reference_index", {}).get("status") != "unavailable":
                def _build_ref():
                    idx = build_reference_index(
                        a2l_paths=[_resolve(root, p) for p in args.a2l],
                        xml_inputs=[_resolve(root, p) for p in args.xml_source],
                        rom_paths=[_resolve(root, p) for p in args.donor_rom],
                    )
                    artifacts.append(atomic_write_gzip_json(out_dir / "reference_index.json.gz", idx))
                    return idx
                ref_index = _stage("reference_index_build", _build_ref, stages, logs,
                                   required=False, errors=errors, warnings=warnings)
                if ref_index is not None:
                    reference_matches = _stage(
                        "reference_match",
                        lambda: match_target_against_index(catalogue, ref_index, target_rom=target_rom),
                        stages, logs, required=False, errors=errors, warnings=warnings,
                    )
                    if reference_matches is not None:
                        artifacts.append(atomic_write_json(out_dir / "reference_matches.json", reference_matches))
                        stages["reference_index"] = {
                            "status": "completed",
                            "a2l_source_count": len(args.a2l),
                            "xml_source_count": len(args.xml_source),
                            "donor_rom_count": len(args.donor_rom),
                            "candidate_count": len(reference_matches.get("candidates") or {}),
                        }
        else:
            stages["reference_index"] = {
                "status": "not_requested",
                "reason": "No reference index, A2L, XML or donor ROM inputs supplied",
            }

    # MasterROM application context is joined only by decoded target SHA-256.
    if args.masterrom_context:
        master_path = _resolve(root, args.masterrom_context)
        master_source = _add_source(
            sources, source_keys, "masterrom-application-context", master_path, "catalogue",
            expected_sha256=str(args.expected_masterrom_sha256 or ""),
        )
        if not str(args.expected_masterrom_sha256 or "").strip():
            master_source["availability_state"] = "unavailable"
            master_source["reason"] = "expected_masterrom_sha256_required"
        if master_source["availability_state"] != "available":
            masterrom_resolution = {
                "resolution_status": "MASTERROM_CONTEXT_UNAVAILABLE",
                "reason": master_source["reason"],
                "context_source": master_source,
                "evidence_class": "catalogue",
            }
            stages["masterrom"] = {"status": "unavailable", "reason": master_source["reason"]}
            warnings.append("masterrom: " + master_source["reason"])
        elif target_rom is None:
            masterrom_resolution = {
                "resolution_status": "MASTERROM_CONTEXT_UNAVAILABLE",
                "reason": "target ROM decode failed; exact SHA-256 join was not attempted",
                "context_source": master_source,
                "evidence_class": "catalogue",
            }
            stages["masterrom"] = {"status": "unavailable", "reason": masterrom_resolution["reason"]}
        else:
            def _load_master():
                return _json_load(master_path)
            context = _stage("masterrom_load", _load_master, stages, logs,
                             required=False, errors=errors, warnings=warnings)
            if context is None:
                masterrom_resolution = {
                    "resolution_status": "MASTERROM_CONTEXT_UNAVAILABLE",
                    "reason": stages.get("masterrom_load", {}).get("reason", "context_load_failed"),
                    "context_source": master_source,
                    "evidence_class": "catalogue",
                }
                stages["masterrom"] = {"status": "unavailable", "reason": masterrom_resolution["reason"]}
            else:
                masterrom_resolution = resolve_image_application_context(
                    context,
                    decoded_rom_sha256=str(target.get("decoded_rom_sha256") or ""),
                )
                masterrom_resolution["evidence_class"] = "catalogue"
                masterrom_resolution["context_source"] = master_source
                stages["masterrom"] = {
                    "status": "completed",
                    "resolution_status": masterrom_resolution.get("resolution_status"),
                    "candidate_application_count": len(masterrom_resolution.get("candidate_application_ids") or []),
                }
    else:
        masterrom_resolution = {
            "resolution_status": "NOT_REQUESTED",
            "reason": "No --masterrom-context source supplied",
            "evidence_class": "catalogue",
        }
        stages["masterrom"] = {"status": "not_requested"}

    # Typed reader/variant providers are deliberately opt-in.
    for provider_id, raw_paths, hash_args, cls in (
        ("reader_trace", args.reader_source, args.expected_reader_hash, ReaderTraceProvider),
        ("variant_metadata", args.variant_source, args.expected_variant_hash, VariantProvider),
    ):
        if not raw_paths:
            provider_results.append(_not_requested(
                "sh705x." + provider_id,
                "heuristic" if provider_id == "reader_trace" else "cross_arch",
                "No optional source paths supplied",
            ))
            stages[provider_id] = {"status": "not_requested"}
            continue
        try:
            pins = _hash_specs(hash_args)
            paths = [_resolve(root, p) for p in raw_paths]
            for index, p in enumerate(paths):
                _add_source(sources, source_keys, provider_id + ":" + str(index), p,
                            "heuristic" if provider_id == "reader_trace" else "cross_arch",
                            expected_sha256=pins.get(p.name, ""))
            if provider_id == "variant_metadata":
                provider = cls(
                    paths,
                    expected_hashes=pins,
                    target_sha256=str(target.get("decoded_rom_sha256") or ""),
                )
            else:
                provider = cls(paths, expected_hashes=pins)
            result = provider.fetch().to_dict()
            provider_results.append(result)
            stages[provider_id] = {
                "status": result["availability_state"],
                "reason": result["reason"],
                "source_count": len(result.get("source_paths") or []),
            }
            if result["availability_state"] == "unavailable":
                warnings.append(provider_id + ": " + result["reason"])
        except Exception as exc:
            message = "{}: {}".format(type(exc).__name__, exc)
            provider_results.append({
                "provider_id": "sh705x." + provider_id,
                "schema_version": "sh705x-evidence-provider-v1",
                "availability_state": "unavailable",
                "reason": message,
                "evidence_class": "heuristic" if provider_id == "reader_trace" else "cross_arch",
                "source_paths": list(raw_paths),
                "source_hashes": {},
                "payload": {},
            })
            stages[provider_id] = {"status": "unavailable", "reason": message}
            warnings.append(provider_id + ": " + message)

    # The archived WO70090 register is imported only by explicit request.
    # It is listing-derived evidence (not a new direct-reader census) and stays
    # separate from live helper candidates and axes.
    if args.include_pinned_direct_reader_audit:
        audit_root = _resolve(root, "EVIDENCE/EL19A_DIRECT_INDEX_STRUCTURES")
        object_register = audit_root / "direct_index_object_register_v1.tsv"
        access_paths = audit_root / "direct_index_access_paths_v1.tsv"
        _add_source(
            sources, source_keys, "direct-reader-audit:object-register",
            object_register, "heuristic", required=False,
        )
        _add_source(
            sources, source_keys, "direct-reader-audit:access-paths",
            access_paths, "heuristic", required=False,
        )
        try:
            direct_reader_audit = load_direct_reader_audit(
                object_register,
                access_paths,
                expected_object_blob_sha1="1b14867232f4479c3318b7f923ed117eed1513de",
                expected_paths_blob_sha1="b1ccf6e2cb6b2f2fe0ac746bae00678474777cd8",
                expected_target_decoded_rom_sha256=str(target.get("decoded_rom_sha256") or ""),
            )
            stages["direct_reader_audit"] = {
                "status": direct_reader_audit.get("status", "available"),
                "object_count": direct_reader_audit.get("object_count", len(direct_reader_audit.get("objects") or [])),
                "reader_path_count": direct_reader_audit.get("reader_path_count", len(direct_reader_audit.get("reader_paths") or [])),
                "promotion_performed": False,
            }
        except Exception as exc:
            reason = "{}: {}".format(type(exc).__name__, exc)
            direct_reader_audit = {
                "schema": "sh705x-audited-direct-reader-evidence-v1",
                "status": "unavailable",
                "reason": reason,
                "objects": [],
                "reader_paths": [],
                "regression_examples": [],
                "promotion_performed": False,
                "is_target_proof": False,
            }
            stages["direct_reader_audit"] = {"status": "unavailable", "reason": reason}
            warnings.append("direct_reader_audit: " + reason)
    else:
        stages["direct_reader_audit"] = {
            "status": "not_requested",
            "reason": "Use --include-pinned-direct-reader-audit to import the closed WO70090 Stage-16 listing fixture; no live direct-reader scan is run by this option.",
        }

    # EL19A-specific access/diagnostic indexes are only attached by explicit
    # request and only after validating both raw-ROM and annotated-listing pins.
    for provider_id, raw_index_dir, provider_cls in (
        ("access_index", args.access_index_dir, AccessIndexProvider),
        ("diagnostic_index", args.diagnostic_index_dir, DiagnosticProvider),
    ):
        if not raw_index_dir:
            provider_results.append(_not_requested(
                "sh705x." + provider_id,
                "heuristic",
                "No explicit --{} supplied".format(
                    "access-index-dir" if provider_id == "access_index" else "diagnostic-index-dir"
                ),
            ))
            stages[provider_id] = {"status": "not_requested"}
            continue

        missing_pins = []
        if not args.index_listing:
            missing_pins.append("--index-listing")
        if not args.expected_index_rom_md5:
            missing_pins.append("--expected-index-rom-md5")
        if not args.expected_index_listing_sha256:
            missing_pins.append("--expected-index-listing-sha256")
        if missing_pins:
            reason = "required provider inputs/pins missing: " + ", ".join(missing_pins)
            provider_results.append({
                "provider_id": "sh705x." + provider_id,
                "schema_version": "sh705x-evidence-provider-v1",
                "availability_state": "unavailable",
                "reason": reason,
                "evidence_class": "heuristic",
                "source_paths": [str(_resolve(root, raw_index_dir))],
                "source_hashes": {},
                "payload": {},
                "payload_reference": None,
            })
            stages[provider_id] = {"status": "unavailable", "reason": reason}
            warnings.append(provider_id + ": " + reason)
            continue
        if target_path.suffix.lower() not in {".bin", ".rom"}:
            reason = "EL19A access/diagnostic providers require the original raw ROM file, not a container"
            provider_results.append({
                "provider_id": "sh705x." + provider_id,
                "schema_version": "sh705x-evidence-provider-v1",
                "availability_state": "unavailable",
                "reason": reason,
                "evidence_class": "heuristic",
                "source_paths": [str(target_path), str(_resolve(root, args.index_listing))],
                "source_hashes": {},
                "payload": {},
                "payload_reference": None,
            })
            stages[provider_id] = {"status": "unavailable", "reason": reason}
            warnings.append(provider_id + ": " + reason)
            continue
        if target_rom is None:
            reason = "target ROM decode failed; EL19A access/diagnostic provider not run"
            provider_results.append({
                "provider_id": "sh705x." + provider_id,
                "schema_version": "sh705x-evidence-provider-v1",
                "availability_state": "unavailable",
                "reason": reason,
                "evidence_class": "heuristic",
                "source_paths": [str(target_path), str(_resolve(root, args.index_listing))],
                "source_hashes": {},
                "payload": {},
                "payload_reference": None,
            })
            stages[provider_id] = {"status": "unavailable", "reason": reason}
            warnings.append(provider_id + ": " + reason)
            continue

        provider_rom_md5 = str(args.expected_index_rom_md5).strip().lower()
        provider_listing_sha = str(args.expected_index_listing_sha256).strip().lower()
        if len(provider_rom_md5) != 32 or any(ch not in "0123456789abcdef" for ch in provider_rom_md5):
            reason = "expected-index-rom-md5 must be a 32-character hexadecimal MD5"
            provider_results.append({
                "provider_id": "sh705x." + provider_id, "schema_version": "sh705x-evidence-provider-v1",
                "availability_state": "unavailable", "reason": reason, "evidence_class": "heuristic",
                "source_paths": [], "source_hashes": {}, "payload": {}, "payload_reference": None,
            })
            stages[provider_id] = {"status": "unavailable", "reason": reason}
            warnings.append(provider_id + ": " + reason)
            continue
        if len(provider_listing_sha) != 64 or any(ch not in "0123456789abcdef" for ch in provider_listing_sha):
            reason = "expected-index-listing-sha256 must be a 64-character hexadecimal SHA-256"
            provider_results.append({
                "provider_id": "sh705x." + provider_id, "schema_version": "sh705x-evidence-provider-v1",
                "availability_state": "unavailable", "reason": reason, "evidence_class": "heuristic",
                "source_paths": [], "source_hashes": {}, "payload": {}, "payload_reference": None,
            })
            stages[provider_id] = {"status": "unavailable", "reason": reason}
            warnings.append(provider_id + ": " + reason)
            continue

        listing_path = _resolve(root, args.index_listing)
        index_dir = _resolve(root, raw_index_dir)
        _add_source(
            sources, source_keys, provider_id + ":listing", listing_path, "heuristic",
            expected_sha256=provider_listing_sha,
        )
        for index_name in (
            ("wo65115_validation.tsv", "function_gbr_map.tsv", "catalog_179_consumer_summary.tsv")
            if provider_id == "access_index"
            else ("obd_mode01_pid_map.tsv", "consult_mode22_pid_map.tsv", "dtc_198_and_writers.tsv", "sh7058_mmio_census.tsv")
        ):
            _add_source(sources, source_keys, provider_id + ":" + index_name,
                        index_dir / index_name, "heuristic")
        provider = provider_cls(
            target_path,
            listing_path,
            index_dir=index_dir,
            expected_rom_md5=provider_rom_md5,
            expected_listing_sha256=provider_listing_sha,
        )
        result = _stage(
            provider_id,
            lambda provider=provider: provider.fetch().to_dict(),
            stages,
            logs,
            required=False,
            errors=errors,
            warnings=warnings,
        )
        if result is None:
            result = {
                "provider_id": "sh705x." + provider_id,
                "schema_version": "sh705x-evidence-provider-v1",
                "availability_state": "unavailable",
                "reason": stages[provider_id].get("reason", "provider execution failed"),
                "evidence_class": "heuristic",
                "source_paths": [str(target_path), str(listing_path), str(index_dir)],
                "source_hashes": {},
                "payload": {},
                "payload_reference": None,
            }
        provider_results.append(result)
        stages[provider_id] = {
            "status": result.get("availability_state", "unavailable"),
            "reason": result.get("reason", ""),
            "source_count": len(result.get("source_paths") or []),
        }
        if result.get("availability_state") == "unavailable":
            warnings.append(provider_id + ": " + str(result.get("reason") or "unavailable"))
        for source_path, digest in (result.get("source_hashes") or {}).items():
            sources.append({
                "source_id": provider_id + ":" + source_path,
                "path": source_path,
                "availability_state": "available",
                "required": True,
                "evidence_class": "heuristic",
                "expected_sha256": None,
                "observed_sha256": digest,
                "size_bytes": None,
                "reason": "",
            })

    diagnostic_dtc_doc = None
    if args.dtc_index_dir:
        dtc_index_dir = _resolve(root, args.dtc_index_dir)
        if target_path.suffix.lower() not in {".bin", ".rom"} or target_rom is None:
            dtc_reason = "typed DTC provider requires a readable raw ROM image"
            dtc_result = {
                "provider_id": DtcProvider.provider_id,
                "schema_version": "sh705x-evidence-provider-v1",
                "availability_state": "unavailable",
                "reason": dtc_reason,
                "evidence_class": "heuristic",
                "source_paths": [str(target_path), str(dtc_index_dir)],
                "source_hashes": {},
                "payload": {},
                "payload_reference": None,
            }
            stages["dtc_index"] = {"status": "unavailable", "reason": dtc_reason}
            warnings.append("dtc_index: " + dtc_reason)
        else:
            dtc_listing = _resolve(root, args.index_listing) if args.index_listing else None
            dtc_provider = DtcProvider(
                rom_path=target_path,
                index_dir=dtc_index_dir,
                listing_path=dtc_listing,
                expected_rom_sha256=target.get("decoded_rom_sha256"),
                expected_rom_md5=(str(args.expected_index_rom_md5).strip().lower() if args.expected_index_rom_md5 else None),
                expected_listing_sha256=(str(args.expected_index_listing_sha256).strip().lower() if args.expected_index_listing_sha256 else None),
            )
            dtc_result = _stage(
                "dtc_index",
                lambda dtc_provider=dtc_provider: dtc_provider.fetch().to_dict(),
                stages,
                logs,
                required=False,
                errors=errors,
                warnings=warnings,
            )
            if dtc_result is None:
                dtc_result = {
                    "provider_id": DtcProvider.provider_id,
                    "schema_version": "sh705x-evidence-provider-v1",
                    "availability_state": "unavailable",
                    "reason": stages["dtc_index"].get("reason", "DTC provider failed"),
                    "evidence_class": "heuristic",
                    "source_paths": [str(target_path), str(dtc_index_dir)],
                    "source_hashes": {},
                    "payload": {},
                    "payload_reference": None,
                }
        stages["dtc_index"] = {
            "status": dtc_result.get("availability_state", "unavailable"),
            "reason": dtc_result.get("reason", ""),
            "source_count": len(dtc_result.get("source_paths") or []),
        }
        for name in ("dtc_198_crosswalk.tsv", "dtc_198_and_writers.tsv"):
            _add_source(sources, source_keys, "dtc_index:" + name, dtc_index_dir / name, "heuristic")
        if dtc_result.get("availability_state") == "available":
            payload_dtc = dtc_result.get("payload") or {}
            filtered = filter_dtc_payload(
                payload_dtc,
                pcode=args.dtc_code,
                slot_idx=args.dtc_slot,
                helper=args.dtc_helper,
                function=args.dtc_function,
            )
            dtc_artifact = atomic_write_json(
                out_dir / "diagnostic_dtc.json",
                {
                    "schema": "wo90353-typed-dtc-index-v1",
                    "provider_id": dtc_result.get("provider_id"),
                    "availability_state": "available",
                    "source_hashes": dtc_result.get("source_hashes") or {},
                    "summary": payload_dtc.get("summary") or {},
                    "filters": {
                        "dtc_code": args.dtc_code,
                        "dtc_slot": args.dtc_slot,
                        "dtc_helper": args.dtc_helper,
                        "dtc_function": args.dtc_function,
                    },
                    "navigation_matches": filtered,
                    "dtc_records": payload_dtc.get("dtc_records") or [],
                    "runtime_status_slots": payload_dtc.get("runtime_status_slots") or [],
                    "descriptor_pointers": payload_dtc.get("descriptor_pointers") or [],
                    "monitor_associations": payload_dtc.get("monitor_associations") or [],
                },
            )
            artifacts.append(dtc_artifact)
            diagnostic_dtc_doc = {
                "status": "available",
                "artifact": "diagnostic_dtc.json",
                "artifact_sha256": dtc_artifact["sha256"],
                "summary": payload_dtc.get("summary") or {},
                "filtered_match_count": filtered["match_count"],
                "non_calibration_policy": "research_evidence_only_never_promote_as_tunable_calibration",
            }
            # Attach summary metadata in provider_results without duplicating raw payloads inline.
            provider_results.append({
                **{k: v for k, v in dtc_result.items() if k != "payload"},
                "payload": {"summary": payload_dtc.get("summary") or {}, "artifact": "diagnostic_dtc.json"},
            })
        else:
            warnings.append("dtc_index: " + str(dtc_result.get("reason") or "unavailable"))
            provider_results.append(dtc_result)
            diagnostic_dtc_doc = {
                "status": "unavailable",
                "reason": dtc_result.get("reason", "unavailable"),
            }

    # Cross-ROM profiling executes only for explicit --compare-rom arguments.
    if args.compare_rom and target_rom is not None:
        def _cross_compare():
            profiles = [profile_rom_tables_and_readers(
                target_rom,
                rom_label=str(target_path),
                raw_container_sha256=raw_container_sha,
                enhanced_window=args.crossrom_window,
                index_dir=None,
                enable_cfg=bool(args.crossrom_cfg),
                address_alias_map=target_alias_map,
            )]
            compare_sources = []
            for index, raw in enumerate(args.compare_rom):
                compare_path = _resolve(root, raw)
                row = _add_source(sources, source_keys, "comparison-rom:{}".format(index),
                                  compare_path, "cross_arch", required=True)
                if row["availability_state"] != "available":
                    raise ValueError("comparison ROM unavailable: {}: {}".format(compare_path, row["reason"]))
                compare_container_sha = row["observed_sha256"]
                compare_rom = load_any_rom(compare_path)
                compare_alias_map = None
                compare_alias_details = None
                if index < len(args.compare_address_map):
                    compare_map_path = _resolve(root, args.compare_address_map[index])
                    compare_map_source = _add_source(
                        sources, source_keys,
                        "comparison-address-alias-map:{}".format(index),
                        compare_map_path, "catalogue", required=True,
                    )
                    if compare_map_source.get("availability_state") != "available":
                        raise ValueError("comparison address alias map unavailable: {}".format(compare_map_source.get("reason")))
                    raw_compare_map = _json_load(compare_map_path)
                    compare_decoded_sha = hashlib.sha256(compare_rom).hexdigest()
                    ok, compare_alias_errors, normalized_compare_map = validate_address_alias_map(
                        raw_compare_map, compare_decoded_sha, len(compare_rom)
                    )
                    if not ok:
                        raise ValueError(
                            "comparison address alias map validation failed for {}: {}".format(
                                compare_map_path, "; ".join(compare_alias_errors)
                            )
                        )
                    compare_alias_map = normalized_compare_map
                    compare_alias_details = {
                        "path": str(compare_map_path),
                        "file_sha256": compare_map_source.get("observed_sha256"),
                        "file_size_bytes": compare_map_source.get("size_bytes"),
                        "schema": compare_alias_map["schema"],
                        "alias_map_id": compare_alias_map["alias_id"],
                        "target_rom_sha256": compare_alias_map["target_rom_sha256"],
                        "alias_count": len(compare_alias_map["aliases"]),
                    }
                profiles.append(profile_rom_tables_and_readers(
                    compare_rom,
                    rom_label=str(compare_path),
                    raw_container_sha256=compare_container_sha,
                    enhanced_window=args.crossrom_window,
                    index_dir=None,
                    enable_cfg=bool(args.crossrom_cfg),
                    address_alias_map=compare_alias_map,
                ))
                compare_source_details = {
                    "path": str(compare_path),
                    "container_sha256": compare_container_sha,
                    "decoded_sha256": hashlib.sha256(compare_rom).hexdigest(),
                    "decoded_size_bytes": len(compare_rom),
                }
                if compare_alias_details is not None:
                    compare_source_details["address_alias_map"] = compare_alias_details
                compare_sources.append(compare_source_details)
            comparison = compare_rom_profiles(
                profiles,
                include_uniform=bool(args.include_uniform_crossrom),
            )
            artifacts.append(atomic_write_json(out_dir / "cross_rom_profiles.json", profiles))
            artifacts.append(atomic_write_json(out_dir / "cross_rom_comparison.json", comparison))
            cluster_reg = build_unavailable_axis_cluster_registry(
                status="unavailable",
                reason="pattern_axis_discovery_not_available_for_cross_rom_identity",
                target_rom_sha256=decoded_sha,
            )
            compare_pattern_docs: List[dict[str, Any]] = []
            corr_results: List[dict[str, Any]] = []
            if args.scan_strategy != "helper-first" and target_pattern_doc is not None:
                for idx_c, src_info in enumerate(compare_sources):
                    cmp_rom = load_any_rom(_resolve(root, args.compare_rom[idx_c]))
                    cmp_sha = src_info["decoded_sha256"]
                    cmp_pat = discover_pattern_vectors(
                        cmp_rom,
                        address_space=args.address_space,
                        address_alias_map=compare_alias_map,
                        alias_map_sha256=(compare_alias_details or {}).get("file_sha256"),
                        target_rom_sha256=cmp_sha,
                        input_path=src_info["path"],
                        container_sha256=src_info["container_sha256"],
                        min_points=int(args.pattern_min_points),
                        min_distinct=int(args.pattern_min_distinct),
                        include_32bit=bool(args.pattern_include_32bit),
                        max_controls=max(0, int(args.pattern_max_controls)),
                    )
                    compare_pattern_docs.append(cmp_pat)
                    corr_results.append(classify_cross_rom_vector_correspondence(
                        target_pattern_doc["vectors"],
                        cmp_pat["vectors"],
                        image_a_sha256=decoded_sha,
                        image_b_sha256=cmp_sha,
                        cross_architecture=False,
                    ))
                corr_bundle = {
                    "schema": "sh705x-cross-rom-vector-correspondence-bundle-v1",
                    "target_rom_sha256": decoded_sha,
                    "comparisons": corr_results,
                }
                corr_art = atomic_write_json(out_dir / "cross_rom_vector_correspondence.json", corr_bundle)
                artifacts.append(corr_art)
                comparison["pattern_vector_correspondence"] = {
                    "artifact": "cross_rom_vector_correspondence.json",
                    "artifact_sha256": corr_art["sha256"],
                    "comparison_count": len(corr_results),
                    "summaries": [row["summary"] for row in corr_results],
                }

            vectors_by_rom = {decoded_sha: list(target_pattern_doc.get("vectors") or [])} if target_pattern_doc is not None else {}
            compare_labels = {src["decoded_sha256"]: src["path"] for src in compare_sources}
            for cmp_pat in compare_pattern_docs:
                cmp_sha = str(cmp_pat.get("target_rom_sha256") or "").strip().lower()
                if cmp_sha:
                    vectors_by_rom[cmp_sha] = list(cmp_pat.get("vectors") or [])
            if target_pattern_doc is not None and compare_sources:
                cluster_reg = build_axis_cluster_registry(
                    vectors_by_rom,
                    correspondence_results=corr_results,
                    status="available",
                    target_rom_sha256=decoded_sha,
                    rom_labels=compare_labels,
                )
            cluster_art = atomic_write_json(out_dir / "axis_cluster_registry.json", cluster_reg)
            artifacts.append(cluster_art)
            cluster_registry_written = True
            stages["axis_cluster_registry"] = {
                "status": cluster_reg["status"],
                "artifact": "axis_cluster_registry.json",
                "artifact_sha256": cluster_art["sha256"],
                "cluster_count": cluster_reg["cluster_count"],
                "is_target_proof": False,
            }
            comparison["axis_cluster_registry"] = {
                "artifact": "axis_cluster_registry.json",
                "artifact_sha256": cluster_art["sha256"],
                "status": cluster_reg["status"],
                "cluster_count": cluster_reg["cluster_count"],
                "is_target_proof": False,
            }

            if target_pattern_doc is not None and target_pattern_doc.get("vectors") and cluster_reg.get("clusters"):
                cluster_by_pair: Dict[Tuple[str, str], dict[str, Any]] = {}
                for cluster in cluster_reg["clusters"]:
                    for member in cluster.get("members") or ():
                        key = (
                            str(member.get("rom_sha256") or "").lower(),
                            str(member.get("vector_id") or member.get("address_hex") or member.get("address") or ""),
                        )
                        cluster_by_pair[key] = cluster
                xrom_by_vec: Dict[str, List[dict[str, Any]]] = {}
                for row in corr_results:
                    for pair in row.get("pairs") or ():
                        src_a = pair.get("source_a") or {}
                        src_b = pair.get("source_b") or {}
                        vid = src_a.get("vector_id") or src_a.get("address_hex")
                        if not vid or pair.get("correspondence_class") in (None, "NO_MATCH_OR_UNAVAILABLE"):
                            continue
                        m_copy = {
                            "correspondence_class": pair.get("correspondence_class"),
                            "transform": pair.get("transform") or {},
                            "source_a": src_a,
                            "source_b": src_b,
                            "is_target_proof": False,
                            "semantic_equivalence_asserted": False,
                        }
                        for src in (src_a, src_b):
                            key = (
                                str(src.get("image_sha256") or "").lower(),
                                str(src.get("vector_id") or src.get("address_hex") or src.get("address") or ""),
                            )
                            cluster = cluster_by_pair.get(key)
                            if cluster:
                                m_copy["cluster_id"] = cluster["cluster_id"]
                                m_copy["cluster_identity_class"] = cluster.get("identity_class")
                                m_copy["cluster_conflicts"] = list(cluster.get("conflicts") or [])
                                break
                        xrom_by_vec.setdefault(str(vid), []).append(m_copy)
                if xrom_by_vec:
                    enriched_records = build_axis_isolation_records(
                        target_pattern_doc["vectors"],
                        associations=target_pattern_doc.get("associations"),
                        helper_axes=catalogue.get("axes") or [],
                        observations=catalogue.get("observations") or [],
                        cross_rom_matches=xrom_by_vec,
                        context_by_address=portable_context["context_by_address"],
                    )
                    enriched_decisions = adjudicate_table_dimensions(enriched_records)
                    enriched_decisions_artifact = _atomic_write_compact_json_local(
                        out_dir / "table_binding_decisions.json", enriched_decisions
                    )
                    target_pattern_doc["axis_isolation_records"] = enriched_records
                    target_pattern_doc["table_binding_decisions_summary"] = enriched_decisions["summary"]
                    target_pattern_doc["table_binding_decisions_sha256"] = enriched_decisions_artifact["sha256"]
                    target_pattern_doc["axis_isolation_summary"] = {
                        "total": len(enriched_records),
                        "selected": sum(1 for r in enriched_records if r["adjudication"]["status"] == "selected"),
                        "ambiguous": sum(1 for r in enriched_records if r["adjudication"]["status"] == "ambiguous"),
                        "abstained": sum(1 for r in enriched_records if r["adjudication"]["status"] == "abstained"),
                        "binding_dispositions": dict((enriched_decisions.get("summary") or {}).get("decisions_by_disposition") or {}),
                    }
                    with (out_dir / "axis_isolation.jsonl").open("w", encoding="utf-8") as fh:
                        for rec in enriched_records:
                            fh.write(json.dumps(rec, sort_keys=True, separators=(",", ":")) + "\n")
                    target_pattern_doc["axis_cluster_registry"] = {
                        "artifact": "axis_cluster_registry.json",
                        "artifact_sha256": cluster_art["sha256"],
                        "status": cluster_reg["status"],
                        "cluster_count": cluster_reg["cluster_count"],
                        "is_target_proof": False,
                    }
                pat_artifact = _atomic_write_compact_json_local(out_dir / "pattern_axis_discovery.json", target_pattern_doc)
                for i, art in enumerate(artifacts):
                    if art.get("path") == str(out_dir / "pattern_axis_discovery.json") or art.get("name") == "pattern_axis_discovery.json":
                        artifacts[i] = pat_artifact
                        break
            return {"profiles": profiles, "comparison": comparison, "sources": compare_sources}

        comparison_bundle = _stage(
            "cross_rom",
            _cross_compare,
            stages,
            logs,
            required=bool(args.address_map or args.compare_address_map),
            errors=errors,
            warnings=warnings,
        )
        if comparison_bundle is None and (args.address_map or args.compare_address_map):
            exit_status = 1
        if comparison_bundle is not None:
            cross_comparison = comparison_bundle["comparison"]
            stages["cross_rom"]["comparison_pair_count"] = len(cross_comparison.get("pairwise_comparisons") or [])
        else:
            cross_comparison = {
                "status": "unavailable",
                "reason": stages.get("cross_rom", {}).get("reason", "cross-ROM profiling failed"),
                "semantic_equivalence_asserted": False,
                "is_target_proof": False,
            }
    elif args.compare_rom:
        stages["cross_rom"] = {"status": "unavailable", "reason": "target ROM decode failed; comparison was not attempted"}
        cross_comparison = {
            "status": "unavailable",
            "reason": "target ROM decode failed; comparison was not attempted",
            "semantic_equivalence_asserted": False,
            "is_target_proof": False,
        }
    else:
        stages["cross_rom"] = {
            "status": "not_requested",
            "reason": "No explicit --compare-rom inputs supplied",
        }
        cross_comparison = {
            "status": "not_requested",
            "reason": "No explicit --compare-rom inputs supplied",
            "semantic_equivalence_asserted": False,
            "is_target_proof": False,
        }

    if not cluster_registry_written:
        fallback_registry = build_unavailable_axis_cluster_registry(
            status=str(cross_comparison.get("status") or "not_requested"),
            reason=str(cross_comparison.get("reason") or ""),
            target_rom_sha256=decoded_sha,
        )
        fallback_art = atomic_write_json(out_dir / "axis_cluster_registry.json", fallback_registry)
        artifacts.append(fallback_art)
        stages["axis_cluster_registry"] = {
            "status": fallback_registry["status"],
            "artifact": "axis_cluster_registry.json",
            "artifact_sha256": fallback_art["sha256"],
            "cluster_count": 0,
            "is_target_proof": False,
        }
        catalogue["axis_cluster_registry"] = {
            "artifact": "axis_cluster_registry.json",
            "artifact_sha256": fallback_art["sha256"],
            "status": fallback_registry["status"],
            "cluster_count": 0,
            "is_target_proof": False,
        }

    exemplar_matches = None
    exemplar_index_sha256 = None
    if args.exemplar_index:
        exemplar_path = _resolve(root, args.exemplar_index)
        exemplar_source = _add_source(
            sources,
            source_keys,
            "nissan-exemplar-index",
            exemplar_path,
            "donor",
            required=True,
            expected_sha256=args.expected_exemplar_index_sha256,
        )
        if exemplar_source.get("availability_state") != "available":
            reason = exemplar_source.get("reason") or "exemplar index unavailable"
            stages["exemplar_matching"] = {
                "status": "failed",
                "required": True,
                "reason": reason,
            }
            errors.append("exemplar_matching: " + reason)
        elif catalogue.get("candidates") or catalogue.get("observations"):
            exemplar_index_sha256 = exemplar_source.get("observed_sha256")
            exemplar_matches = _stage(
                "exemplar_matching",
                lambda: match_exemplars(catalogue, load_exemplar_index(exemplar_path)),
                stages,
                logs,
                required=True,
                errors=errors,
                warnings=warnings,
            )
            if exemplar_matches is not None:
                match_artifact = atomic_write_json(out_dir / "exemplar_matches.json", exemplar_matches)
                artifacts.append(match_artifact)
                stages["exemplar_matching"].update({
                    "index_sha256": exemplar_index_sha256,
                    "candidate_match_count": exemplar_matches["summary"]["matched_candidate_count"],
                    "exact_slot_geometry_count": exemplar_matches["summary"]["exact_slot_geometry_count"],
                    "name_consensus_count": exemplar_matches["summary"]["name_consensus_count"],
                })
        else:
            stages["exemplar_matching"] = {
                "status": "unavailable",
                "required": True,
                "reason": "target catalogue has no candidates or observations",
            }
            errors.append("exemplar_matching: target catalogue has no candidates or observations")


    if args.compare_run_dir:
        def _build_differential():
            baseline_dir = _resolve(root, args.compare_run_dir).resolve()
            current_dir = out_dir.resolve()
            if baseline_dir == current_dir or baseline_dir in current_dir.parents or current_dir in baseline_dir.parents:
                raise ValueError("--compare-run-dir and --out-dir must be separate, non-overlapping directories")
            baseline_catalogue_path = baseline_dir / "catalogue.json"
            baseline_manifest_path = baseline_dir / "run_manifest.json"
            baseline_scan_export_path = baseline_dir / "scan_export.json"
            baseline_catalogue_source = _add_source(
                sources, source_keys, "comparison-baseline-catalogue",
                baseline_catalogue_path, "comparison", required=True,
            )
            baseline_manifest_source = _add_source(
                sources, source_keys, "comparison-baseline-run-manifest",
                baseline_manifest_path, "comparison", required=True,
            )
            baseline_scan_export_source = _add_source(
                sources, source_keys, "comparison-baseline-scan-export",
                baseline_scan_export_path, "comparison", required=True,
            )
            if baseline_catalogue_source.get("availability_state") != "available":
                raise ValueError("baseline catalogue unavailable: " + str(baseline_catalogue_source.get("reason") or "missing"))
            if baseline_manifest_source.get("availability_state") != "available":
                raise ValueError("baseline run manifest unavailable: " + str(baseline_manifest_source.get("reason") or "missing"))
            if baseline_scan_export_source.get("availability_state") != "available":
                raise ValueError("baseline scan export unavailable: " + str(baseline_scan_export_source.get("reason") or "missing"))
            before_catalogue = _json_load(baseline_catalogue_path)
            before_manifest = _json_load(baseline_manifest_path)
            before_scan_export = _json_load(baseline_scan_export_path)
            if before_manifest.get("run_status") != "success":
                raise ValueError("baseline run manifest must report run_status='success'")
            baseline_artifact_rows = before_manifest.get("artifacts") or []
            catalogue_pin = next((
                row for row in baseline_artifact_rows
                if isinstance(row, dict) and Path(str(row.get("path") or "")).name == "catalogue.json"
            ), None)
            if not catalogue_pin or not catalogue_pin.get("sha256"):
                raise ValueError("baseline run manifest does not pin catalogue.json")
            if str(catalogue_pin["sha256"]).lower() != str(baseline_catalogue_source.get("observed_sha256") or "").lower():
                raise ValueError("baseline catalogue does not match the SHA-256 pinned by its run manifest")
            scan_export_pin = next((
                row for row in baseline_artifact_rows
                if isinstance(row, dict) and Path(str(row.get("path") or "")).name == "scan_export.json"
            ), None)
            if not scan_export_pin or not scan_export_pin.get("sha256"):
                raise ValueError("baseline run manifest does not pin scan_export.json")
            if str(scan_export_pin["sha256"]).lower() != str(baseline_scan_export_source.get("observed_sha256") or "").lower():
                raise ValueError("baseline scan export does not match the SHA-256 pinned by its run manifest")

            anchor_manifest = None
            if args.calibration_anchors:
                anchors_path = _resolve(root, args.calibration_anchors)
                anchor_source = _add_source(
                    sources, source_keys, "calibration-anchor-manifest",
                    anchors_path, "calibration_anchor", required=True,
                )
                if anchor_source.get("availability_state") != "available":
                    raise ValueError("calibration anchor manifest unavailable: " + str(anchor_source.get("reason") or "missing"))
                anchor_manifest = _json_load(anchors_path)

            after_context = {
                "target": dict(target),
                "tool_sources": [dict(row) for row in tool_sources],
                "sources": [dict(row) for row in sources],
                "stages": {str(k): dict(v) for k, v in stages.items()},
                "command_line": [TOOL_NAME] + list(command_line),
                "run_status": "success" if not errors else "failure",
                "exit_status": 1 if errors else 0,
            }
            differential = build_scan_diff(
                before_catalogue=before_catalogue,
                after_catalogue=catalogue,
                before_manifest=before_manifest,
                after_manifest=after_context,
                calibration_anchor_manifest=anchor_manifest,
                before_manifest_sha256=str(baseline_manifest_source.get("observed_sha256") or ""),
                before_catalogue_sha256=str(baseline_catalogue_source.get("observed_sha256") or ""),
                after_catalogue_sha256=sha256_file(out_dir / "catalogue.json"),
                before_scan_export=before_scan_export,
                after_scan_export=_json_load(out_dir / "scan_export.json"),
                before_scan_export_sha256=str(baseline_scan_export_source.get("observed_sha256") or ""),
                after_scan_export_sha256=sha256_file(out_dir / "scan_export.json"),
            )
            differential_artifact = atomic_write_json(out_dir / "scan_diff.json", differential)
            artifacts.append(differential_artifact)
            return differential

        differential = _stage(
            "differential_comparison", _build_differential, stages, logs,
            required=True, errors=errors, warnings=warnings,
        )
        if differential is not None:
            stages["differential_comparison"].update({
                "before_run_id": differential["comparison"]["before_run_id"],
                "after_scan_context_id": differential["comparison"]["after_scan_context_id"],
                "target_decoded_rom_sha256": differential["comparison"]["target_decoded_rom_sha256"],
                "candidate_roots_before": differential["summary"]["candidate_roots_before"],
                "candidate_roots_after": differential["summary"]["candidate_roots_after"],
                "candidate_roots_delta": differential["summary"]["candidate_roots_delta"],
                "axis_vectors_delta": differential["summary"]["axis_vectors_delta"],
                "helper_observations_delta": differential["summary"]["helper_observations_delta"],
                "alias_resolved_arguments_delta": differential["summary"]["alias_resolved_arguments_delta"],
                "helper_inventory_delta": differential["scanner_execution"]["helper_inventory"]["delta"],
                "scanner_call_inventory_delta": differential["scanner_execution"]["call_inventory"]["delta"],
                "cfg_function_count_after": differential["scanner_execution"]["after"]["cfg_coverage"].get("function_count"),
                "known_positive_anchor_recovered_count": differential["summary"]["known_positive_anchor_recovered_count"],
                "known_positive_anchor_still_missing_count": differential["summary"]["known_positive_anchor_still_missing_count"],
                "artifact": "scan_diff.json",
            })

    # Preserve log output as an artifact, then compose the whole-run dossier.
    log_artifact = atomic_write_json(out_dir / "run_logs.json", logs)
    artifacts.append(log_artifact)
    dossier = build_run_dossier(
        target=target,
        catalogue=catalogue,
        stages=stages,
        sources=sources,
        reference_matches=reference_matches,
        masterrom_resolution=masterrom_resolution,
        cross_rom_comparison=cross_comparison,
        provider_results=provider_results,
        direct_reader_audit=direct_reader_audit,
        artifacts=_portable_artifact_rows(artifacts, out_dir),
        warnings=warnings,
        errors=errors,
    )
    if exemplar_matches is not None:
        dossier["exemplar_matching"] = {
            "schema": exemplar_matches["schema"],
            "status": "completed",
            "index_sha256": exemplar_index_sha256,
            "summary": dict(exemplar_matches.get("summary") or {}),
            "artifact": "exemplar_matches.json",
            "target_proof": False,
            "semantic_equivalence_asserted": False,
        }
    if diagnostic_dtc_doc is not None:
        dossier["diagnostic_dtc"] = diagnostic_dtc_doc
    dossier_artifact = atomic_write_json(out_dir / "evidence_dossier.json", dossier)
    artifacts.append(dossier_artifact)

    if errors or any(stage.get("required") and stage.get("status") == "failed" for stage in stages.values()):
        exit_status = 1
    manifest = build_run_manifest(
        target=target,
        tool_sources=tool_sources,
        sources=sources,
        stages=stages,
        artifacts=_portable_artifact_rows(artifacts, out_dir),
        command_line=[TOOL_NAME] + command_line,
        working_directory=os.getcwd(),
        exit_status=exit_status,
        logs={"run_logs.json": log_artifact["sha256"]},
        warnings=warnings,
        errors=errors,
    )
    manifest_result = atomic_write_json(out_dir / "run_manifest.json", manifest)
    print(json.dumps({
        "run_status": manifest["run_status"],
        "exit_status": exit_status,
        "target_decoded_sha256": target.get("decoded_rom_sha256"),
        "candidate_count": dossier["summary"]["candidate_count"],
        "observation_count": dossier["summary"]["observation_count"],
        "dossier": dossier_artifact,
        "manifest": manifest_result,
    }, indent=2, sort_keys=True))
    return exit_status


if __name__ == "__main__":
    raise SystemExit(main())
