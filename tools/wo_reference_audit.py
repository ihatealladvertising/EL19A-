#!/usr/bin/env python3
"""Audit inbound references to work-order reports before nondestructive archival.

Scans tracked-workspace text files without modifying the repository. It includes
live and archived WO reports as targets, records each external mention with path
and line number, and classifies root-level CLOSED WOs by reference burden.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
from typing import Any, Dict, Iterable, List, Optional


WO_RE = re.compile(r"(?<![A-Za-z0-9_])WO\d+(?!\d)", re.IGNORECASE)
WO_FILENAME_RE = re.compile(r"^WO\d+\.md$", re.IGNORECASE)
META_RE = re.compile(
    r"<!--\s*WO_META_START\s*-->\s*(.*?)\s*<!--\s*WO_META_END\s*-->",
    re.DOTALL,
)
TITLE_RE = re.compile(r"^#\s*(WO\d+)\s*[—–\-:]\s*(.+)$", re.MULTILINE)
STATUS_RE = re.compile(r"^\*\*Status:\*\*\s*([A-Z_]+)", re.MULTILINE)
SKIP_DIRS = {".git", ".venv", "venv", "__pycache__", "node_modules", ".pytest_cache"}
MAX_TEXT_BYTES = 32 * 1024 * 1024


def _is_archived(path: pathlib.Path, control_dir: pathlib.Path) -> bool:
    try:
        rel = path.relative_to(control_dir)
    except ValueError:
        return False
    return bool(rel.parts and rel.parts[0] == "ARCHIVE")


def _metadata(path: pathlib.Path) -> Dict[str, str]:
    try:
        content = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return {"wo_id": path.stem, "title": path.stem, "status": "UNKNOWN"}
    meta_match = META_RE.search(content)
    if meta_match:
        try:
            raw = json.loads(meta_match.group(1))
            if isinstance(raw, dict):
                return {
                    "wo_id": str(raw.get("wo_id") or path.stem),
                    "title": str(raw.get("title") or path.stem),
                    "status": str(raw.get("status") or "UNKNOWN").upper(),
                }
        except (TypeError, ValueError):
            pass
    title_match = TITLE_RE.search(content)
    status_match = STATUS_RE.search(content)
    return {
        "wo_id": title_match.group(1) if title_match else path.stem,
        "title": title_match.group(2).strip() if title_match else path.stem,
        "status": status_match.group(1).upper() if status_match else "UNKNOWN",
    }


def _iter_text_files(root: pathlib.Path, counters: Optional[Dict[str, int]] = None) -> Iterable[tuple[pathlib.Path, str]]:
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        try:
            rel = path.relative_to(root)
        except ValueError:
            continue
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        try:
            size = path.stat().st_size
            if size > MAX_TEXT_BYTES:
                continue
            data = path.read_bytes()
        except OSError:
            continue
        if b"\x00" in data:
            if counters is not None:
                counters["skipped_binary_files"] = counters.get("skipped_binary_files", 0) + 1
            continue
        try:
            yield path, data.decode("utf-8")
        except UnicodeDecodeError:
            continue


def _reference_kind(line: str) -> str:
    low = line.lower()
    if "depends_on" in low or "depends on" in low or "dependency" in low:
        return "dependency"
    if ".md" in low or "]( " in low or "](" in low or "control/wo" in low:
        return "path_or_link"
    return "text"


def build_audit(repo_root: pathlib.Path) -> Dict[str, Any]:
    root = repo_root.resolve()
    control = root / "CONTROL"
    targets: Dict[str, Dict[str, Any]] = {}
    duplicate_ids: Dict[str, List[str]] = {}
    if control.is_dir():
        wo_paths = [
            path for path in control.glob("WO*.md")
            if WO_FILENAME_RE.fullmatch(path.name)
        ]
        archive = control / "ARCHIVE"
        if archive.is_dir():
            wo_paths.extend(
                path for path in archive.rglob("WO*.md")
                if WO_FILENAME_RE.fullmatch(path.name)
            )
        for path in sorted(set(wo_paths)):
            meta = _metadata(path)
            wo_id = meta["wo_id"]
            duplicate_ids.setdefault(wo_id, []).append(path.relative_to(root).as_posix())
            targets.setdefault(wo_id, {
                "wo_id": wo_id,
                "title": meta["title"],
                "status": meta["status"],
                "path": path.relative_to(root).as_posix(),
                "archived": _is_archived(path, control),
                "mentions": [],
            })

    scanned_files = 0
    scan_counters: Dict[str, int] = {"skipped_binary_files": 0}
    unknown_mentions: Dict[str, List[Dict[str, Any]]] = {}
    for path, content in _iter_text_files(root, scan_counters):
        scanned_files += 1
        relpath = path.relative_to(root).as_posix()
        for line_no, line in enumerate(content.splitlines(), start=1):
            for match in WO_RE.finditer(line):
                wo_id = match.group(0).upper()
                mention = {
                    "source_path": relpath,
                    "line": line_no,
                    "kind": _reference_kind(line),
                    "context": line.strip()[:320],
                }
                target = targets.get(wo_id)
                if target is None:
                    unknown_mentions.setdefault(wo_id, []).append(mention)
                elif relpath != target["path"]:
                    target["mentions"].append(mention)

    duplicates = {
        wo_id: paths for wo_id, paths in duplicate_ids.items() if len(paths) > 1
    }
    work_orders: List[Dict[str, Any]] = []
    root_migration_candidates: List[str] = []
    nonclosed_archived: List[str] = []
    for wo_id, target in sorted(targets.items(), key=lambda item: (item[1]["path"], item[0])):
        mentions = target["mentions"]
        inbound_paths = sorted({m["source_path"] for m in mentions})
        target["inbound_reference_count"] = len(mentions)
        target["inbound_file_count"] = len(inbound_paths)
        target["inbound_paths"] = inbound_paths
        if wo_id in duplicates:
            target["migration_class"] = "DUPLICATE_ID"
        elif target["archived"] and target["status"] != "CLOSED":
            target["migration_class"] = "ARCHIVED_NON_CLOSED"
            nonclosed_archived.append(wo_id)
        elif target["archived"]:
            target["migration_class"] = "ALREADY_ARCHIVED"
        elif target["status"] != "CLOSED":
            target["migration_class"] = "LIVE_NON_CLOSED"
        elif mentions:
            target["migration_class"] = "CLOSED_WITH_REFERENCES"
        else:
            target["migration_class"] = "CLOSED_NO_INBOUND_REFERENCES"
            root_migration_candidates.append(wo_id)
        work_orders.append(target)

    summary = {
        "root_work_orders": sum(not item["archived"] for item in work_orders),
        "archived_work_orders": sum(item["archived"] for item in work_orders),
        "root_closed_work_orders": sum(
            not item["archived"] and item["status"] == "CLOSED" for item in work_orders
        ),
        "root_closed_no_inbound_references": len(root_migration_candidates),
        "root_closed_with_inbound_references": sum(
            not item["archived"] and item["status"] == "CLOSED" and item["inbound_reference_count"] > 0
            for item in work_orders
        ),
        "nonclosed_archived_work_orders": len(nonclosed_archived),
        "scanned_text_files": scanned_files,
        "skipped_binary_files": scan_counters["skipped_binary_files"],
        "unknown_wo_ids_mentioned": len(unknown_mentions),
        "duplicate_wo_ids": len(duplicates),
    }
    return {
        "schema": "wo-inbound-reference-audit-v1",
        "summary": summary,
        "work_orders": work_orders,
        "root_migration_candidates": root_migration_candidates,
        "nonclosed_archived_work_orders": nonclosed_archived,
        "duplicate_wo_ids": duplicates,
        "unknown_mentions": unknown_mentions,
    }


def render_markdown(result: Dict[str, Any]) -> str:
    summary = result["summary"]
    lines = [
        "# Work-order inbound-reference audit",
        "",
        "Read-only inventory. A CLOSED root-level WO with no inbound mentions is a candidate for a first migration batch; candidates still require source-path/blob checks before any move.",
        "",
        "## Summary",
        "",
        "| Measure | Count |",
        "|---|---:|",
    ]
    for key, value in summary.items():
        lines.append(f"| {key.replace('_', ' ')} | {value} |")
    lines.extend(["", "## Root-level CLOSED WOs with no inbound references", ""])
    if result["root_migration_candidates"]:
        lines.extend(f"- {wo_id}" for wo_id in result["root_migration_candidates"])
    else:
        lines.append("None.")
    lines.extend(["", "## Archived but non-closed reports", ""])
    if result["nonclosed_archived_work_orders"]:
        lines.extend(f"- {wo_id}" for wo_id in result["nonclosed_archived_work_orders"])
    else:
        lines.append("None.")
    lines.extend(["", "## Duplicate work-order IDs", ""])
    if result["duplicate_wo_ids"]:
        for wo_id, paths in sorted(result["duplicate_wo_ids"].items()):
            lines.append(f"- {wo_id}: {', '.join(paths)}")
    else:
        lines.append("None.")
    return "\n".join(lines) + "\n"


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=pathlib.Path, default=pathlib.Path.cwd())
    parser.add_argument("--json-out", type=pathlib.Path)
    parser.add_argument("--markdown-out", type=pathlib.Path)
    args = parser.parse_args(argv)
    result = build_audit(args.repo_root)
    json_text = json.dumps(result, indent=2, sort_keys=True) + "\n"
    markdown_text = render_markdown(result)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json_text, encoding="utf-8")
    if args.markdown_out:
        args.markdown_out.parent.mkdir(parents=True, exist_ok=True)
        args.markdown_out.write_text(markdown_text, encoding="utf-8")
    print(json.dumps(result["summary"], sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
