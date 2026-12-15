#!/usr/bin/env python3
"""Run pinned historical SH705x direct-reader providers against the current EL19A ROM.

Exploratory count provenance only: historical candidate rows are not promoted
or substituted for the current pinned scan.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "lib"))
from tools.sh7058_cross_rom_scanner import discover_helpers, infer_layout
from romtool.processors.sh705x_direct import discover_direct_rom_reads as current_discover_direct_rom_reads

VERSIONS = [
    ("initial_direct_reader", "25c0db71f512d26c983519d9e6118427df5a7d20"),
    ("semantic_proof_boundary", "c256967b77f19f781efc3c2deb8ffd5d843e44ee"),
    ("candidate_window_provenance", "461dfa79929d7728901590bb26da06ec583ccfa5"),
    ("non_rom_event_separation", "67e5094d1af04bfb3a52f6d289312650f6b3a30b"),
    ("scanner_evidence_handoff", "6c253b6920aef74a866c6f286d5f3f0d1af3b90f"),
]
SOURCE_PATH = "lib/romtool/processors/sh705x_direct.py"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_module_named(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module {name}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def load_module(path: Path, ref: str):
    name = f"romtool.processors.sh705x_direct_hist_{ref[:8]}"
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load historical provider {ref}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rom", type=Path, required=True)
    ap.add_argument("--current-json", type=Path, required=True)
    ap.add_argument("--out-json", type=Path, required=True)
    args = ap.parse_args(argv)

    rom = args.rom.read_bytes()
    helpers = discover_helpers(rom)
    code_start, data_low, data_high = infer_layout(rom, helpers)
    current = json.loads(args.current_json.read_text(encoding="utf-8"))
    current_candidates = current.get("candidates", [])
    current_bases = [c.get("object_base") for c in current_candidates if isinstance(c.get("object_base"), int)]

    results = []
    with tempfile.TemporaryDirectory(prefix="el19a-direct-reader-history-") as td:
        temp_root = Path(td)
        for label, ref in VERSIONS:
            row = {"label": label, "commit": ref}
            try:
                source = subprocess.check_output(["git", "show", f"{ref}:{SOURCE_PATH}"])
                sh705x_source = subprocess.check_output(["git", "show", f"{ref}:lib/romtool/processors/sh705x.py"])
                source_path = temp_root / f"sh705x_direct_{ref[:8]}.py"
                sh705x_path = temp_root / f"sh705x_{ref[:8]}.py"
                source_path.write_bytes(source)
                sh705x_path.write_bytes(sh705x_source)
                original_sh705x = sys.modules.get("romtool.processors.sh705x")
                historical_sh705x = load_module_named("romtool.processors.sh705x", sh705x_path)
                try:
                    module = load_module(source_path, ref)
                    result = module.discover_direct_rom_reads(
                        rom,
                        code_start=code_start,
                        data_low=data_low,
                        data_high=data_high,
                        helper_addresses=helpers.keys(),
                    )
                finally:
                    if original_sh705x is not None:
                        sys.modules["romtool.processors.sh705x"] = original_sh705x
                    else:
                        sys.modules.pop("romtool.processors.sh705x", None)
                candidates = result.get("candidates", [])
                bases = [c.get("object_base") for c in candidates if isinstance(c.get("object_base"), int)]
                candidate_ids = [
                    str(candidate.get("candidate_id") or (
                        f"{candidate.get('object_base')}:{candidate.get('element_width_bytes')}:{candidate.get('discovery_class')}"
                    ))
                    for candidate in candidates
                ]
                row.update({
                    "source_sha256": sha256(source),
                    "sh705x_dependency_sha256": sha256(sh705x_source),
                    "candidate_rows": len(candidates),
                    "unique_object_bases": len(set(bases)),
                    "duplicate_base_rows": len(bases) - len(set(bases)),
                    "class_counts": dict(sorted(collections.Counter(c.get("discovery_class", "") for c in candidates).items())),
                    "candidate_ids": sorted(candidate_ids),
                    "candidate_details": [
                        {
                            "candidate_id": str(candidate.get("candidate_id") or ""),
                            "object_base": candidate.get("object_base"),
                            "element_width_bytes": candidate.get("element_width_bytes"),
                            "discovery_class": candidate.get("discovery_class"),
                            "reader_sites": candidate.get("reader_sites"),
                            "observed_offsets": candidate.get("observed_offsets"),
                        }
                        for candidate in candidates
                    ],
                    "coverage": result.get("coverage", {}),
                    "error": None,
                })
            except Exception as exc:
                row.update({"error": f"{type(exc).__name__}: {exc}"})
            results.append(row)

    current_ids = sorted(
        str(candidate.get("candidate_id") or (
            f"{candidate.get('object_base')}:{candidate.get('element_width_bytes')}:{candidate.get('discovery_class')}"
        ))
        for candidate in current_candidates
    )
    current_id_set = set(current_ids)
    for historical in results:
        if historical.get("error"):
            continue
        historical_ids = set(historical.get("candidate_ids", []))
        historical["candidate_id_overlap_with_current"] = len(current_id_set & historical_ids)
        historical["current_only_candidate_ids"] = sorted(current_id_set - historical_ids)
        historical["historical_only_candidate_ids"] = sorted(historical_ids - current_id_set)
    budget_profiles = [
        ("legacy_48x48_no_retry_r2048", 48, 48, 48, 2048),
        ("legacy_48x48_retry384_r2048", 48, 384, 48, 2048),
        ("legacy_48x48_retry384_r4096", 48, 384, 48, 4096),
        ("legacy_48x64_retry384_r2048", 48, 384, 64, 2048),
        ("legacy_48x64_retry384_r4096", 48, 384, 64, 4096),
        ("mid_64x48_retry384_r2048", 64, 384, 48, 2048),
        ("mid_64x64_retry384_r2048", 64, 384, 64, 2048),
        ("mid_64x48_retry384_r4096", 64, 384, 48, 4096),
        ("mid_64x64_retry384_r4096", 64, 384, 64, 4096),
        ("default_96x64_no_retry_r4096", 96, 96, 64, 4096),
        ("current_96x64_retry384_r4096", 96, 384, 64, 4096),
    ]
    budget_results = []
    for label, initial_blocks, block_cap, instructions, routine_budget in budget_profiles:
        try:
            result = current_discover_direct_rom_reads(
                rom,
                code_start=code_start,
                data_low=data_low,
                data_high=data_high,
                helper_addresses=helpers.keys(),
                max_routines=routine_budget,
                max_blocks_per_routine=initial_blocks,
                max_blocks_per_routine_cap=block_cap,
                max_instructions_per_block=instructions,
            )
            candidates = result.get("candidates", [])
            bases = [c.get("object_base") for c in candidates if isinstance(c.get("object_base"), int)]
            ids = sorted(
                str(candidate.get("candidate_id") or (
                    f"{candidate.get('object_base')}:{candidate.get('element_width_bytes')}:{candidate.get('discovery_class')}"
                ))
                for candidate in candidates
            )
            budget_results.append({
                "label": label,
                "max_blocks_per_routine": initial_blocks,
                "max_blocks_per_routine_cap": block_cap,
                "max_instructions_per_block": instructions,
                "max_routines": routine_budget,
                "candidate_rows": len(candidates),
                "unique_object_bases": len(set(bases)),
                "duplicate_base_rows": len(bases) - len(set(bases)),
                "candidate_id_overlap_with_current": len(current_id_set & set(ids)),
                "current_only_candidate_count": len(current_id_set - set(ids)),
                "profile_only_candidate_count": len(set(ids) - current_id_set),
                "candidate_ids": ids,
                "coverage": result.get("coverage", {}),
                "error": None,
            })
        except Exception as exc:
            budget_results.append({
                "label": label,
                "max_blocks_per_routine": initial_blocks,
                "max_blocks_per_routine_cap": block_cap,
                "max_instructions_per_block": instructions,
                "max_routines": routine_budget,
                "error": f"{type(exc).__name__}: {exc}",
            })

    report = {
        "schema": "el19a-historical-direct-reader-count-comparison-v1",
        "target_rom": {"path": str(args.rom), "size_bytes": len(rom), "sha256": sha256(rom)},
        "scan_layout": {"code_start": code_start, "data_low": data_low, "data_high": data_high},
        "current_provider": {
            "candidate_rows": len(current_candidates),
            "unique_object_bases": len(set(current_bases)),
            "duplicate_base_rows": len(current_bases) - len(set(current_bases)),
            "candidate_ids": current_ids,
            "coverage": current.get("coverage", {}),
        },
        "historical_wo90296_objective_count": 2066,
        "historical_versions": results,
        "budget_profiles": budget_results,
        "interpretation": "A matching historical count is a count-level reproduction only; row identity and provider dependency hashes must still be compared. Budget profiles use the current provider and decoder; historical source snapshots use same-commit direct-reader and SH705x decoder modules. No candidate semantics or extents are promoted.",
    }
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "current_candidate_rows": report["current_provider"]["candidate_rows"],
        "historical": [
            {"label": x["label"], "commit": x["commit"], "candidate_rows": x.get("candidate_rows"), "unique_object_bases": x.get("unique_object_bases"), "error": x.get("error")}
            for x in results
        ],
        "budget_profiles": [
            {"label": x["label"], "candidate_rows": x.get("candidate_rows"), "unique_object_bases": x.get("unique_object_bases"), "candidate_id_overlap_with_current": x.get("candidate_id_overlap_with_current"), "error": x.get("error")}
            for x in budget_results
        ],
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
