#!/usr/bin/env python3
"""Safe nondestructive archival sweep to keep CONTROL/ and EVIDENCE/ well below GitHub's 1,000-entry limit.

Default mode is --dry-run. Pass --apply to move ONLY verified unreferenced historical files:
  - CONTROL/: moves ONLY wo_registry-verified CLOSED WO*.md (< WO90200) with zero inbound
    references from CI workflows, tools, tests, lib, CALIBRATIONS, FINDINGS, or kept CONTROL files
    into CONTROL/ARCHIVE/<date>/batch_XX/ (never >700 files per folder).
  - EVIDENCE/: moves ONLY loose root .md/.tsv/.json/.txt/.csv files with zero references in
    CI/code/tests/CALIBRATIONS/FINDINGS/INDEX/WORKBOOK/kept-CONTROL, not matching workflow globs,
    and not in active sprint prefixes or ROM/binary/XML/A2L/LST extensions into
    EVIDENCE/ARCHIVE/<date>/batch_XX/.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import re
import shutil
import sys
from pathlib import Path
from typing import Dict, List, Set, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import wo_registry  # noqa: E402


PROTECTED_EVIDENCE_EXTS = {
    ".bin", ".zip", ".gz", ".b64", ".a2l", ".xml", ".s19", ".hex",
    ".dat", ".ols", ".lst", ".py", ".png", ".pdf",
}

ACTIVE_EVIDENCE_PREFIXES = (
    "EL19A_MR18_MR20_",
    "EL19A_CFG_",
    "MR18_MR20_",
    "EL19A_WO90271_",
    "EL19A_WO90278_",
    "EL19A_GEMINI_",
    "EL19A_CORPUS_",
    "EL19A_V22_",
    "EL19A_0x65XXX_",
    "EM43A_",
    "NISSAN_RENAULT_",
    "JUKE_1TV1B_",
    "MR_CORPUS_",
    "RENAULT_",
    "SH7058_EXTENDED_",
    "SH7058_CONTEXT_GRAPH_STAGE4",
)

WORKFLOW_GLOB_PINS = (
    "EL19A_V15_*.md",
    "EL19A_V18_*.md",
    "EL19A_V19_*.md",
    "EL19A_WO90*_TRACE_V1.md",
    "EL19A_WO90228_*.md",
)

SCAN_TEXT_EXTS = {".py", ".yml", ".yaml", ".json", ".xml", ".md", ".txt", ".tsv", ".csv", ".sh", ".ts", ".tsx"}


def collect_workflow_globs(repo_root: Path) -> List[str]:
    globs = list(WORKFLOW_GLOB_PINS)
    wf_dir = repo_root / ".github" / "workflows"
    if wf_dir.is_dir():
        for wf in wf_dir.glob("*.yml"):
            txt = wf.read_text(encoding="utf-8", errors="replace")
            for m in re.findall(r"EVIDENCE/([^\s\"'`]+)", txt):
                tok = m.rstrip(",:;")
                if "/" not in tok and ("*" in tok or "?" in tok or "[" in tok):
                    globs.append(tok)
    return sorted(set(globs))


def read_reference_corpus(repo_root: Path, exclude_paths: Set[Path]) -> str:
    chunks: List[str] = []
    for base in (".github", "tools", "tests", "lib", "src", "CALIBRATIONS", "FINDINGS", "INDEX", "WORKBOOK"):
        bp = repo_root / base
        if not bp.exists():
            continue
        for p in bp.rglob("*"):
            if p.is_file() and p.suffix.lower() in SCAN_TEXT_EXTS and p.resolve() not in exclude_paths:
                if p.stat().st_size <= 8 * 1024 * 1024:
                    chunks.append(p.read_text(encoding="utf-8", errors="replace"))
    for p in repo_root.iterdir():
        if p.is_file() and p.suffix.lower() in SCAN_TEXT_EXTS and p.resolve() not in exclude_paths:
            chunks.append(p.read_text(encoding="utf-8", errors="replace"))
    return "\n".join(chunks)


def plan_reorg(repo_root: Path, date_tag: str = "2026-12-13", min_keep_wo_num: int = 90270) -> dict:
    control_dir = repo_root / "CONTROL"
    evidence_dir = repo_root / "EVIDENCE"
    pins = wo_registry.load_pins(control_dir / "registry_pins.json")
    recs = wo_registry.load_all_wos(control_dir, pins)
    root_recs = [r for r in recs if r.path.parent.resolve() == control_dir.resolve()]

    # Operational reference corpus: code, CI, calibrations, findings, root docs, and ACTIVE WOs only
    active_control_files: Set[Path] = set()
    candidate_wo_recs = []
    for r in root_recs:
        if r.status != "CLOSED" or r.num_id >= min_keep_wo_num:
            active_control_files.add(r.path.resolve())
        else:
            candidate_wo_recs.append(r)

    # Also keep non-historical non-WO CONTROL files in active ref check (exclude giant historical logs)
    historical_ctrl_logs = {
        "INTEGRATION_STATUS.md",
        "active_work_orders_archive_2026-11-20.md",
        "active_work_orders_history_2026-11-30.md",
        "WO_LIVE_INDEX.md",
        "PROJECT_KNOWLEDGE_PROCESS_REVIEW.md",
    }
    for p in control_dir.iterdir():
        if p.is_file() and not wo_registry.WO_FILE_RE.fullmatch(p.name) and p.name not in historical_ctrl_logs:
            active_control_files.add(p.resolve())

    exclude = {r.path.resolve() for r in candidate_wo_recs}
    base_corpus = read_reference_corpus(repo_root, exclude_paths=exclude)
    active_ctrl_corpus = "\n".join(
        p.read_text(encoding="utf-8", errors="replace")
        for p in sorted(active_control_files)
        if p.exists()
    )
    full_ref_corpus = base_corpus + "\n" + active_ctrl_corpus

    # Transitive check: extract all mentioned WO IDs & filenames in one O(N) pass
    mentioned_wos = {
        m.upper()
        for m in re.findall(r"(?<![A-Za-z0-9_])WO\d+(?!\d)", full_ref_corpus, re.IGNORECASE)
    }
    mentioned_names = set(re.findall(r"[A-Za-z0-9_().+-]+\.[A-Za-z0-9]+", full_ref_corpus))

    wo_moves: List[Tuple[Path, Path]] = []
    for r in sorted(candidate_wo_recs, key=lambda x: x.num_id):
        if r.wo_id.upper() in mentioned_wos or r.path.name in mentioned_names:
            active_control_files.add(r.path.resolve())
        else:
            wo_moves.append((r.path, control_dir / "ARCHIVE" / date_tag))

    # Recompute EVIDENCE reference tokens including ALL kept operational CONTROL files
    kept_ctrl_full = "\n".join(
        p.read_text(encoding="utf-8", errors="replace")
        for p in sorted(active_control_files)
        if p.exists()
    )
    ev_ref_corpus = base_corpus + "\n" + kept_ctrl_full
    ev_mentioned_names = set(re.findall(r"[A-Za-z0-9_().+-]+\.[A-Za-z0-9]+", ev_ref_corpus))
    wf_globs = collect_workflow_globs(repo_root)

    ev_loose = [p for p in sorted(evidence_dir.iterdir()) if p.is_file()]
    ev_moves: List[Tuple[Path, Path]] = []

    for p in ev_loose:
        name = p.name
        if p.suffix.lower() in PROTECTED_EVIDENCE_EXTS:
            continue
        if any(name.startswith(pref) for pref in ACTIVE_EVIDENCE_PREFIXES):
            continue
        if any(fnmatch.fnmatch(name, pat) for pat in wf_globs):
            continue
        if name in ev_mentioned_names or (len(name) > 4 and " " in name and name in ev_ref_corpus):
            continue
        ev_moves.append((p, evidence_dir / "ARCHIVE" / date_tag))

    # Split destinations into <=700-file batches so archive folders also stay <1000 entries
    def batch_destinations(pairs: List[Tuple[Path, Path]], max_per_batch: int = 650) -> List[Tuple[str, str]]:
        out: List[Tuple[str, str]] = []
        if len(pairs) <= max_per_batch:
            for src, base_dst in pairs:
                out.append((src.relative_to(repo_root).as_posix(), (base_dst / src.name).relative_to(repo_root).as_posix()))
            return out
        for idx, (src, base_dst) in enumerate(pairs):
            bdir = base_dst / f"batch_{(idx // max_per_batch) + 1:02d}"
            out.append((src.relative_to(repo_root).as_posix(), (bdir / src.name).relative_to(repo_root).as_posix()))
        return out

    ctrl_before = len(list(control_dir.iterdir()))
    ev_before = len(list(evidence_dir.iterdir()))
    batched_wo = batch_destinations(wo_moves)
    batched_ev = batch_destinations(ev_moves)

    return {
        "date_tag": date_tag,
        "control_direct_before": ctrl_before,
        "control_archived_count": len(batched_wo),
        "control_direct_after": ctrl_before - len(batched_wo),
        "evidence_direct_before": ev_before,
        "evidence_archived_count": len(batched_ev),
        "evidence_direct_after": ev_before - len(batched_ev),
        "control_moves": batched_wo,
        "evidence_moves": batched_ev,
    }


def apply_reorg(repo_root: Path, plan: dict) -> dict:
    moved_ctrl = 0
    for src_rel, dst_rel in plan["control_moves"]:
        src = repo_root / src_rel
        dst = repo_root / dst_rel
        if src.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src), str(dst))
            moved_ctrl += 1

    moved_ev = 0
    for src_rel, dst_rel in plan["evidence_moves"]:
        src = repo_root / src_rel
        dst = repo_root / dst_rel
        if src.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src), str(dst))
            moved_ev += 1

    date_tag = plan["date_tag"]
    ctrl_manifest = repo_root / "CONTROL" / "ARCHIVE" / date_tag / "REORG_MANIFEST_V1.json"
    ctrl_manifest.parent.mkdir(parents=True, exist_ok=True)
    ctrl_manifest.write_text(json.dumps({
        "date_tag": date_tag,
        "moved_count": moved_ctrl,
        "moves": plan["control_moves"],
    }, indent=2) + "\n", encoding="utf-8")

    ev_manifest = repo_root / "EVIDENCE" / "ARCHIVE" / date_tag / "REORG_MANIFEST_V1.json"
    ev_manifest.parent.mkdir(parents=True, exist_ok=True)
    ev_manifest.write_text(json.dumps({
        "date_tag": date_tag,
        "moved_count": moved_ev,
        "moves": plan["evidence_moves"],
    }, indent=2) + "\n", encoding="utf-8")

    return {
        "moved_control": moved_ctrl,
        "moved_evidence": moved_ev,
        "control_direct_after": len(list((repo_root / "CONTROL").iterdir())),
        "evidence_direct_after": len(list((repo_root / "EVIDENCE").iterdir())),
    }


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Archive unreferenced historical CONTROL/ and EVIDENCE/ files")
    ap.add_argument("--repo-root", type=Path, default=ROOT)
    ap.add_argument("--date-tag", default="2026-12-13")
    ap.add_argument("--apply", action="store_true", help="Execute moves (default: dry-run)")
    args = ap.parse_args(argv)

    plan = plan_reorg(args.repo_root.resolve(), date_tag=args.date_tag)
    summary = {
        k: plan[k]
        for k in (
            "date_tag",
            "control_direct_before",
            "control_archived_count",
            "control_direct_after",
            "evidence_direct_before",
            "evidence_archived_count",
            "evidence_direct_after",
        )
    }
    if args.apply:
        summary["applied"] = apply_reorg(args.repo_root.resolve(), plan)
    else:
        summary["dry_run"] = True
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
