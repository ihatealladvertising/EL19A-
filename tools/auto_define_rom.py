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
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

ROOT_DIR = Path(__file__).resolve().parent.parent
TOOLS_DIR = ROOT_DIR / "tools"
for candidate in (str(ROOT_DIR), str(TOOLS_DIR)):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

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
    include_scalars: bool = True,
    skip_trivial: bool = False,
    exemplar_index_path: Optional[Path | str] = None,
    aspiration: str = "auto",
    strict: bool = True,
) -> dict:
    """
    Run full end-to-end auto-definition on a Nissan SH705x ROM image and write a
    validated RomRaider XML + provenance/validation/unresolved bundle.
    """
    if mode not in ("conservative", "consensus", "full", "blue-sky"):
        raise ValueError(f"Unsupported auto-define mode: {mode!r}")
    if flow_mode not in ("bounded", "cfg"):
        raise ValueError(f"Unsupported flow_mode: {flow_mode!r}")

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
    target_out = Path(out_dir) if out_dir is not None else (root_p / "out" / "auto_def" / effective_stem)
    _assert_safe_output_dir(target_out)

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

    # Scan ROM helpers, call sites, implicit grids, and scalars
    helpers = discover_helpers(rom_bytes)
    cfg_cov: List[dict] = []
    calls = extract_calls(rom_bytes, helpers, flow_mode=flow_mode, cfg_coverage_out=cfg_cov if flow_mode == "cfg" else None)
    scan_doc = build_scan_export(str(rom_path), rom_bytes, helpers, calls, cfg_coverage=cfg_cov or None)
    catalogue = to_per_address_catalogue(scan_doc)
    catalogue["implicit_grids"] = {f"0x{k:05X}": v for k, v in extract_implicit_grids(rom_bytes, helpers).items()}
    catalogue.setdefault("manifest", {}).setdefault("input", {}).setdefault("decoded_rom_sha256", rom_sha)
    catalogue["manifest"]["input"].setdefault("decoded_rom_size_bytes", len(rom_bytes))
    catalogue["manifest"]["input"].setdefault("rom_path", str(rom_path))
    target_identity = dict(catalogue.get("target_identity") or {})
    target_identity.setdefault("fid", meta.get("fid"))
    target_identity.setdefault("fid_cpu", meta.get("fid_cpu"))
    catalogue["target_identity"] = target_identity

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

    # Blue-sky uses full-mode evidence providers as inputs, but keeps its own
    # multi-hypothesis export policy separate from the single-answer full exporter.
    match_mode = "full" if mode == "blue-sky" else mode
    kb_matches = match_catalogue_against_kb(
        catalogue,
        kb,
        rom_bytes=rom_bytes,
        mode=match_mode,
        scalar_candidates=scalar_candidates,
        exemplar_matches=ext_exemplar_matches,
        target_aspiration=aspiration,
    )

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
    )

    if mode == "blue-sky":
        from lib.romtool.blue_sky import write_blue_sky_bundle

        blue_bundle = write_blue_sky_bundle(
            target_out,
            effective_stem,
            catalogue,
            kb,
            rom_bytes,
            meta,
            kb_matches,
            exemplar_matches=ext_exemplar_matches,
            scalar_candidates=scalar_candidates,
            include_scalars=include_scalars,
            strict=strict,
        )
        blue_validation = blue_bundle["validation"]
        blue_summary = blue_bundle["summary"]
        return {
            "schema": "nissan-sh705x-auto-define-v1",
            "elapsed_seconds": round(time.monotonic() - t0, 3),
            "mode": "blue-sky",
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
                "helper_count": len(helpers),
                "call_count": len(calls),
                "table_candidate_count": len(catalogue.get("candidates") or []),
                "explicit_axis_count": len(catalogue.get("axes") or []),
                "implicit_grid_count": len(catalogue.get("implicit_grids") or {}),
                "scalar_candidate_count": len(scalar_candidates),
            },
            "match_summary": kb_matches.get("summary"),
            "exemplar_selection": kb_matches.get("exemplar_selection"),
            "blue_sky_summary": blue_summary,
            "export_summary": blue_validation.get("summary") or {},
            "validation": {
                "valid": blue_validation.get("valid"),
                "error_count": len(blue_validation.get("errors") or []),
                "warning_count": len(blue_validation.get("warnings") or []),
            },
            "outputs": {
                "xml_path": blue_bundle["xml_path"],
                "hypotheses_path": blue_bundle["hypotheses_path"],
                "validation_path": blue_bundle["validation_path"],
                "feedback_template_path": blue_bundle["feedback_template_path"],
                "manifest_path": blue_bundle["manifest_path"],
            },
        }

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
        "mode": mode,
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
            "helper_count": len(helpers),
            "call_count": len(calls),
            "table_candidate_count": len(catalogue.get("candidates") or []),
            "explicit_axis_count": len(catalogue.get("axes") or []),
            "implicit_grid_count": len(catalogue.get("implicit_grids") or {}),
            "scalar_candidate_count": len(scalar_candidates),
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
            "provenance_path": bundle["provenance_path"],
            "validation_path": bundle["validation_path"],
            "unresolved_path": bundle["unresolved_path"],
        },
    }
    library_report = kb_matches.get("template_library_match_report")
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
        help="Output policy: conservative, consensus, full, or isolated blue-sky experimental hypotheses",
    )
    ap.add_argument(
        "--flow-mode",
        choices=["bounded", "cfg"],
        default="cfg",
        help="Call extraction flow mode (default: cfg)",
    )
    ap.add_argument("--no-scalars", action="store_true", help="Omit classified 1D scalar tables")
    ap.add_argument("--skip-trivial", action="store_true", help="Route <=2-distinct-byte surfaces to unresolved report")
    ap.add_argument("--exemplar-index", help="Optional external exemplar index (.json or .json.gz)")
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
        flow_mode=args.flow_mode,
        include_scalars=not args.no_scalars,
        skip_trivial=args.skip_trivial,
        exemplar_index_path=args.exemplar_index,
        aspiration=args.aspiration,
        strict=not args.no_strict,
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
            f"-> {es.get('table_count', es.get('xml_table_count', 0))} tables ({es.get('axis_count', 0)} axes), "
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
