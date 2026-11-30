#!/usr/bin/env python3
"""Deterministic, non-destructive legacy work-order metadata sidecar (WO70063).

Reads the pinned `CONTROL/WO*.md` corpus and emits the versioned sidecar specified by
`CONTROL/LEGACY_WO_STRUCTURING_CONTRACT.md` (`spec:legacy-wo-metadata-sidecar-v1.0.0`):
one JSONL record per in-scope legacy work order, a derived TSV, and a manifest.

The tool is read-only by default. It never rewrites a work-order report, the live register,
`CONTROL/WO_LIVE_INDEX.md` or `CONTROL/registry_pins.json`. Output files are written only with
`--write`. Extraction records explicit source statements with provenance; ambiguous, missing,
conflicting, transferred and repeated statements are preserved as such and never guessed.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import wo_registry as registry  # noqa: E402

SCHEMA = "sh705x-legacy-wo-sidecar-v1.0.0"
SCHEMA_MANIFEST = "sh705x-legacy-wo-sidecar-manifest-v1.0.0"
CONTRACT_SPEC = "spec:legacy-wo-metadata-sidecar-v1.0.0"
CONTRACT_PINNED_TREE = "1a08c3181555b1d4c16d533cea7d53121f4cfc57"
CONTRACT_BASELINE = {"total_records": 836, "structured_v4": 41, "legacy_in_scope": 795}
RULE_VERSION = "legacy-wo-audit-v1.0.0"
FIELDS = ("title", "owner", "priority", "status", "timestamp", "dependency", "scope", "report_path")
CONFIDENCE = {
    "EXACT": "HIGH",
    "NORMALIZED_WITH_RULE": "RULE",
    "MISSING": "NONE",
    "AMBIGUOUS": "LOW",
    "CONFLICTING": "CONFLICT",
}
DEFAULT_BANNED_OWNERS = {
    "worker", "coordinator", "agent", "chatgpt", "aistudio", "unassigned", "unclaimed", "tbd",
}

H1_RE = re.compile(r"^#\s+(.+?)\s*$", re.M)
ISO_RE = re.compile(
    r"\b(\d{4}-\d{2}-\d{2}(?:T\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?Z?)?)\b"
)
WO_ID_RE = re.compile(r"\bWO(\d{4,5})\b")
P_TOKEN_RE = re.compile(r"\bP([0-3])\b")
WORKER_OWNER_RE = re.compile(r"^Worker\s*([123])\b")
TRANSFER_DEST_RE = re.compile(
    r"\b(?:transferred|transfer|reassigned|reassignment|handed off|handoff)\s+(?:to\s+)?"
    r"Worker\s*([123])\b",
    re.I,
)
TRANSFER_KEY_RE = re.compile(
    r"^\s*(?:[-*]\s*)?\*\*(?:Transfer[^*]*|Handoff[^*]*|Reassignment[^*]*)\*\*\s*(.*)$",
    re.I,
)
TRANSFER_MENTION_RE = re.compile(
    r"\b(?:transferred|transfer|reassigned|reassignment|handoff|handed off)\b", re.I,
)
ARCHIVE_RE = re.compile(r"\barchiv(?:e|ed|al)\b", re.I)
CORRECTION_KEY_RE = re.compile(
    r"^\s*(?:\*\*|#{1,3}\s*)[^\n]{0,40}?"
    r"(?:append[- ]only|correction|corrected|supersedes|superseded)",
    re.I,
)
APPEND_ONLY_RE = re.compile(r"\bappend-only\b", re.I)


def _sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _git_blob_sha1(data: bytes) -> str:
    """Git blob identity for already-read bytes; identical to `git hash-object`."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()  # noqa: S324 - identity, not security


def _kv_matches(lines: List[str], key: str) -> List[Tuple[int, str]]:
    """Lines of the form `**Key:** value` (optionally bulleted), 1-based, source order."""
    wanted = key.strip().lower()
    out: List[Tuple[int, str]] = []
    pattern = re.compile(r"^(?:[-*]\s+)?\*\*(.+?):\*\*\s*(.+?)\s*$")
    for idx, line in enumerate(lines, 1):
        m = pattern.match(line.strip())
        if m and m.group(1).strip().lower() == wanted:
            out.append((idx, m.group(2).strip()))
    return out

def _field(raw: List[str], prov: List[dict], candidate: Any, disposition: str, reason: List[str]) -> dict:
    return {
        "raw": raw,
        "provenance": prov,
        "candidate": candidate,
        "disposition": disposition,
        "confidence": CONFIDENCE[disposition],
        "reason": reason,
    }


def _prov(rel_path: str, line: int, quote: str, blob: str) -> dict:
    return {"path": rel_path, "line": line, "quote": quote, "blob": blob}


def _extract_title(lines: List[str], rel_path: str, blob: str) -> dict:
    for idx, line in enumerate(lines, 1):
        raw_line = line.replace("\ufeff", "") if idx == 1 else line
        m = H1_RE.match(raw_line)
        if not m:
            continue
        heading = m.group(1).strip()
        if "\u2014" in heading:
            candidate = heading.split("\u2014", 1)[1].strip()
            if candidate:
                return _field([heading], [_prov(rel_path, idx, line.strip(), blob)], candidate,
                              "EXACT", ["canonical 'WO<n> - title' H1 separator"])
        # Non-canonical separator (mojibake, en/em dash mis-decoded) or none: keep raw H1.
        dashed = heading
        for mojibake in (chr(0xE2) + chr(0x20AC) + chr(0x201D), chr(0xE2) + chr(0x20AC) + chr(0x201C)):
            dashed = dashed.replace(mojibake, chr(0x2014))
        parts = re.split(r"\s+[\-\u2013\u2014]+\s+", dashed, maxsplit=1)
        candidate = heading if len(parts) == 1 else (parts[1].strip() or heading)
        return _field([heading], [_prov(rel_path, idx, line.strip(), blob)], candidate,
                      "NORMALIZED_WITH_RULE", ["non-canonical H1 separator; raw heading retained"])
    return _field([], [], None, "MISSING", ["no H1 line"])

def _extract_owner(lines: List[str], text: str, rel_path: str, blob: str,
                   banned: set) -> Tuple[dict, bool]:
    raw: List[str] = []
    prov: List[dict] = []
    candidates: List[str] = []
    ambiguous = False
    for key in ("Owner", "Agent"):
        for idx, value in _kv_matches(lines, key):
            raw.append(f"**{key}:** {value}")
            prov.append(_prov(rel_path, idx, f"**{key}:** {value}", blob))
            if key == "Agent":
                ambiguous = True
                continue
            worker = WORKER_OWNER_RE.match(value)
            if worker:
                candidates.append(f"Worker {worker.group(1)}")
            elif value.strip().lower() in banned or "session" in value.strip().lower():
                ambiguous = True
            else:
                candidates.append(value.strip())
    transferred = False
    for idx, line in enumerate(lines, 1):
        m = TRANSFER_KEY_RE.match(line)
        if not m:
            continue
        transferred = True
        raw.append(line.strip())
        prov.append(_prov(rel_path, idx, line.strip(), blob))
        workers = re.findall("Worker +([123])", m.group(1))
        if workers:
            candidates.append(f"Worker {workers[-1]}")
    if not raw:
        return _field([], [], None, "MISSING", ["no explicit Owner/Agent/transfer line"]), False
    unique = sorted(set(candidates))
    if not unique:
        return _field(raw, prov, None, "AMBIGUOUS",
                      ["only generic or session-placeholder owner tokens"]), transferred
    if len(unique) > 1:
        return _field(raw, prov, None, "CONFLICTING",
                      ["multiple explicit distinct owner statements retained"]), transferred
    if ambiguous:
        return _field(raw, prov, unique[0], "AMBIGUOUS",
                      ["Agent line is not owner proof; explicit Owner value retained"]), transferred
    if transferred:
        return _field(raw, prov, unique[0], "NORMALIZED_WITH_RULE",
                      ["transfer destination retained separately; current ownership not resolved"]), True
    return _field(raw, prov, unique[0], "EXACT", ["explicit Owner value"]), False

def _extract_priority(lines: List[str], rel_path: str, blob: str) -> dict:
    matches = _kv_matches(lines, "Priority")
    if not matches:
        return _field([], [], None, "MISSING", ["no explicit Priority line"])
    raw = [f"**Priority:** {value}" for _, value in matches]
    prov = [_prov(rel_path, idx, f"**Priority:** {value}", blob) for idx, value in matches]
    standalone = {value.strip().upper() for _, value in matches}
    if len(standalone) == 1 and next(iter(standalone)) in registry.ALLOWED_PRIORITIES:
        return _field(raw, prov, next(iter(standalone)), "EXACT", ["standalone P0-P3 value"])
    tokens = sorted({f"P{m}" for _, value in matches for m in P_TOKEN_RE.findall(value)})
    if len(tokens) == 1:
        return _field(raw, prov, tokens[0], "NORMALIZED_WITH_RULE",
                      ["single P-token inside descriptive Priority text"])
    if len(tokens) > 1:
        return _field(raw, prov, None, "CONFLICTING",
                      ["multiple distinct P-tokens in Priority lines"])
    return _field(raw, prov, None, "AMBIGUOUS", ["Priority line without a P0-P3 token"])


def _extract_status(lines: List[str], rel_path: str, blob: str) -> dict:
    matches = _kv_matches(lines, "Status")
    if not matches:
        return _field([], [], None, "MISSING", ["no explicit Status line"])
    raw = [f"**Status:** {value}" for _, value in matches]
    prov = [_prov(rel_path, idx, f"**Status:** {value}", blob) for idx, value in matches]
    normalized = sorted({registry.normalize_legacy_status(value) for _, value in matches})
    if len(normalized) > 1:
        return _field(raw, prov, None, "CONFLICTING",
                      [f"Status lines normalize to {', '.join(normalized)}"])
    return _field(raw, prov, normalized[0], "NORMALIZED_WITH_RULE",
                  ["registry legacy status normalization of explicit Status lines"])


def _extract_timestamp(lines: List[str], rel_path: str, blob: str) -> dict:
    keys = ("Issued", "Created", "Closed", "Date", "Issued/closed", "Opened")
    raw: List[str] = []
    prov: List[dict] = []
    ordered: List[str] = []
    key_conflict = False
    for key in keys:
        for idx, value in _kv_matches(lines, key):
            raw.append(f"**{key}:** {value}")
            prov.append(_prov(rel_path, idx, f"**{key}:** {value}", blob))
            dates = ISO_RE.findall(value)
            if len(set(dates)) > 1:
                key_conflict = True
            if dates and not ordered:
                ordered.append(dates[0])
    if not raw:
        return _field([], [], None, "MISSING", ["no Issued/Created/Closed/Date/Opened line"])
    if key_conflict:
        return _field(raw, prov, None, "CONFLICTING",
                      ["one date key carries multiple distinct ISO dates; all retained"])
    if not ordered:
        return _field(raw, prov, None, "AMBIGUOUS",
                      ["date key present without an ISO date value"])
    return _field(raw, prov, ordered[0], "EXACT",
                  ["ISO date from the first explicit date key in document order"])


def _extract_dependency(lines: List[str], rel_path: str, blob: str) -> dict:
    keys = ("Dependencies", "Depends on", "Dependency")
    matches: List[Tuple[int, str, str]] = []
    for key in keys:
        matches.extend((idx, key, value) for idx, value in _kv_matches(lines, key))
    if not matches:
        return _field([], [], None, "MISSING", ["no Dependencies/Depends on/Dependency line"])
    matches.sort()
    raw = [f"**{key}:** {value}" for _, key, value in matches]
    prov = [_prov(rel_path, idx, f"**{key}:** {value}", blob) for idx, key, value in matches]
    joined = " ".join(value for _, _, value in matches)
    ids = sorted({f"WO{num}" for num in WO_ID_RE.findall(joined)})
    lowered = joined.lower()
    if ids:
        return _field(raw, prov, ",".join(ids), "NORMALIZED_WITH_RULE",
                      ["explicit WO identifiers extracted from dependency lines"])
    if re.search(r"reus(?:ed|es)", lowered):
        return _field(raw, prov, None, "AMBIGUOUS",
                      ["reused evidence named as the dependency; not a blocking dependency"])
    if re.fullmatch(r"(?i)\s*none\.?\s*", joined):
        return _field(raw, prov, "NONE", "EXACT", ["explicit NONE dependency statement"])
    if "reused" in lowered:
        return _field(raw, prov, None, "AMBIGUOUS",
                      ["'dependencies reused' names shared evidence, not a blocking dependency"])
    return _field(raw, prov, None, "AMBIGUOUS", ["dependency line without identifiers or NONE"])


def _extract_scope(lines: List[str], rel_path: str, blob: str) -> dict:
    for keys, reason in (
        (("Scope", "Scope note"), "explicit scope statement"),
        (("Authorized output", "Authorized paths", "Approved paths"),
         "authorized output/path declaration"),
    ):
        matches: List[Tuple[int, str, str]] = []
        for key in keys:
            matches.extend((idx, key, value) for idx, value in _kv_matches(lines, key))
        if not matches:
            continue
        matches.sort()
        raw = [f"**{key}:** {value}" for _, key, value in matches]
        prov = [_prov(rel_path, idx, f"**{key}:** {value}", blob) for idx, key, value in matches]
        candidate = "; ".join(value for _, _, value in matches)
        return _field(raw, prov, candidate, "NORMALIZED_WITH_RULE", [reason])
    # Fall back to bounded Objective/Scope section prose, never to report-body headings alone.
    in_section = False
    for idx, line in enumerate(lines, 1):
        stripped = line.strip()
        if re.match(r"^##\s+(?:Scope|Objective)\b", stripped):
            in_section = True
            continue
        if in_section and stripped.startswith("## "):
            break
        if in_section and stripped:
            return _field([stripped], [_prov(rel_path, idx, stripped, blob)], None, "AMBIGUOUS",
                          ["objective/scope prose only; no bounded scope declaration"])
    return _field([], [], None, "MISSING", ["no scope declaration"])


def _resolve_commit(repo_root: Path, explicit: Optional[str]) -> Tuple[str, str]:
    if explicit:
        return explicit, "argument"
    try:
        out = subprocess.run(
            ["git", "-C", str(repo_root), "rev-parse", "HEAD"],
            capture_output=True, text=True, check=False,
        )
        if out.returncode == 0 and re.fullmatch(r"[0-9a-f]{40}", out.stdout.strip()):
            return out.stdout.strip(), "git rev-parse HEAD"
    except OSError:
        pass
    return "UNRESOLVED", "unavailable"


def build_record(rec, source_commit: str, banned: set, repo_root: Path) -> dict:
    path = Path(rec.path)
    try:
        rel_path = path.resolve().relative_to(Path(repo_root).resolve()).as_posix()
    except ValueError:
        rel_path = path.as_posix()
    data = path.read_bytes()
    blob = _git_blob_sha1(data)
    text = data.decode("utf-8", errors="replace")
    lines = text.splitlines()

    owner_field, transferred = _extract_owner(lines, text, rel_path, blob, banned)
    fields = {
        "title": _extract_title(lines, rel_path, blob),
        "owner": owner_field,
        "priority": _extract_priority(lines, rel_path, blob),
        "status": _extract_status(lines, rel_path, blob),
        "timestamp": _extract_timestamp(lines, rel_path, blob),
        "dependency": _extract_dependency(lines, rel_path, blob),
        "scope": _extract_scope(lines, rel_path, blob),
        "report_path": _field(
            [rel_path], [_prov(rel_path, 1, lines[0].strip() if lines else "", blob)],
            rel_path, "EXACT", ["pinned report path"],
        ),
    }
    family_flags: List[str] = []
    if transferred:
        family_flags.append("explicit_transfer")
    if APPEND_ONLY_RE.search(text) or any(CORRECTION_KEY_RE.match(line) for line in lines):
        family_flags.append("append_only_or_correction")
    if ARCHIVE_RE.search(text):
        family_flags.append("archive_reference")
    repeated = 0
    for keys in (
        ("Owner",), ("Agent",), ("Priority",), ("Status",),
        ("Issued", "Created", "Closed", "Date", "Issued/closed", "Opened"),
        ("Dependencies", "Depends on", "Dependency"),
        ("Scope", "Scope note"),
        ("Authorized output", "Authorized paths", "Approved paths"),
    ):
        if any(len(_kv_matches(lines, key)) > 1 for key in keys):
            repeated += 1
    if repeated:
        family_flags.append("repeated_field_mentions")
    unresolved = [
        f"{name}:{fields[name]['disposition']}"
        for name in FIELDS
        if fields[name]["disposition"] in ("AMBIGUOUS", "MISSING", "CONFLICTING")
    ]
    return {
        "schema": SCHEMA,
        "source_commit": source_commit,
        "record_id": rec.wo_id,
        "report_path": rel_path,
        "report_blob": blob,
        "report_raw_sha256": _sha256_hex(data),
        "extraction_rule_version": RULE_VERSION,
        "fields": {name: fields[name] for name in FIELDS},
        "family_flags": sorted(set(family_flags)),
        "duplicate_group": None,
        "duplicate_occurrence": 1,
        "unresolved": unresolved,
    }


def build_sidecar(control_dir: Path, repo_root: Path, source_commit: Optional[str] = None,
                  pins: Optional[dict] = None) -> Tuple[List[dict], dict]:
    pins = pins if pins is not None else registry.load_pins()
    banned = {str(t).strip().lower() for t in pins.get("banned_owner_tokens", [])} or set()
    banned |= DEFAULT_BANNED_OWNERS
    commit, commit_source = _resolve_commit(repo_root, source_commit)
    all_records = registry.load_all_wos(Path(control_dir), pins)
    structured = [r for r in all_records if r.has_meta]
    legacy = sorted((r for r in all_records if not r.has_meta),
                    key=lambda r: (r.num_id, Path(r.path).name))
    id_counts = Counter(r.wo_id for r in legacy)
    duplicate_groups: Dict[str, str] = {}
    for index, wo_id in enumerate(sorted(wo for wo, count in id_counts.items() if count > 1), 1):
        duplicate_groups[wo_id] = f"dup-{index:04d}"

    records: List[dict] = []
    occurrence: Counter = Counter()
    for rec in legacy:
        occurrence[rec.wo_id] += 1
        record = build_record(rec, commit, banned, repo_root)
        record["duplicate_group"] = duplicate_groups.get(rec.wo_id)
        record["duplicate_occurrence"] = occurrence[rec.wo_id]
        records.append(record)

    manifest = _build_manifest(records, all_records, structured, legacy,
                              duplicate_groups, commit, commit_source, control_dir)
    return records, manifest


TSV_COLUMNS = (
    ["record_id", "report_path", "report_blob", "report_raw_sha256", "family_flags", "unresolved"]
    + [f"{name}_{suffix}" for name in FIELDS for suffix in ("disposition", "candidate")]
)


def _tsv_cell(value: Any) -> str:
    if value is None:
        return ""
    return str(value).replace("\t", " ").replace("\r", " ").replace("\n", " ")


def render_jsonl(records: List[dict]) -> str:
    return "".join(
        json.dumps(record, sort_keys=True, ensure_ascii=False, separators=(", ", ": ")) + "\n"
        for record in records
    )


def render_tsv(records: List[dict]) -> str:
    lines = ["\t".join(TSV_COLUMNS)]
    for record in records:
        row = [
            record["record_id"],
            record["report_path"],
            record["report_blob"],
            record["report_raw_sha256"],
            ",".join(record["family_flags"]),
            ",".join(record["unresolved"]),
        ]
        for name in FIELDS:
            row.append(record["fields"][name]["disposition"])
            row.append(record["fields"][name]["candidate"])
        lines.append("\t".join(_tsv_cell(cell) for cell in row))
    return "\n".join(lines) + "\n"


def _build_manifest(records: List[dict], all_records: List[Any], structured: List[Any],
                    legacy: List[Any], duplicate_groups: Dict[str, str], commit: str,
                    commit_source: str, control_dir: Path) -> dict:
    dispositions = {name: {kind: 0 for kind in CONFIDENCE} for name in FIELDS}
    flags: Counter = Counter()
    for record in records:
        for name in FIELDS:
            dispositions[name][record["fields"][name]["disposition"]] += 1
        flags.update(record["family_flags"])
    corpus = {
        "control_dir": Path(control_dir).name,
        "total_records": len(all_records),
        "structured_v4": len(structured),
        "legacy_in_scope": len(legacy),
        "legacy_id_min": f"WO{min(r.num_id for r in legacy)}" if legacy else None,
        "legacy_id_max": f"WO{max(r.num_id for r in legacy)}" if legacy else None,
        "contract_baseline": dict(CONTRACT_BASELINE),
        "contract_pinned_tree": CONTRACT_PINNED_TREE,
        "matches_contract_baseline": (
            len(all_records) == CONTRACT_BASELINE["total_records"]
            and len(structured) == CONTRACT_BASELINE["structured_v4"]
            and len(legacy) == CONTRACT_BASELINE["legacy_in_scope"]
        ),
        "duplicate_wo_id_groups": len(duplicate_groups),
    }
    return {
        "schema": SCHEMA_MANIFEST,
        "spec": CONTRACT_SPEC,
        "extraction_rule_version": RULE_VERSION,
        "tool": "tools/wo_legacy_metadata_backfill.py",
        "work_order": "WO70063",
        "read_only": True,
        "source_commit": commit,
        "source_commit_resolved_by": commit_source,
        "corpus": corpus,
        "record_count": len(records),
        "field_dispositions": dispositions,
        "family_flag_counts": dict(sorted(flags.items())),
        "duplicate_groups": dict(sorted(duplicate_groups.items())),
        "records_sha256": _sha256_hex(render_jsonl(records).encode("utf-8")),
    }


def _atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


DEFAULT_JSONL = "EVIDENCE/WO70063_legacy_wo_metadata_candidates.jsonl"
DEFAULT_TSV = "EVIDENCE/WO70063_legacy_wo_metadata_candidates.tsv"
DEFAULT_MANIFEST = "CONTROL/WO70063_backfill_manifest.json"


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        description="Deterministic read-only legacy work-order metadata sidecar (sidecar v1.0.0)",
    )
    ap.add_argument("--root", default=".", help="Repository root (default: current directory)")
    ap.add_argument("--control-dir", default="CONTROL", help="Directory holding WO*.md reports")
    ap.add_argument("--out-jsonl", default=DEFAULT_JSONL)
    ap.add_argument("--out-tsv", default=DEFAULT_TSV)
    ap.add_argument("--out-manifest", default=DEFAULT_MANIFEST)
    ap.add_argument("--source-commit", help="Override the pinned source commit normally read from git")
    ap.add_argument("--write", action="store_true",
                    help="Write the JSONL/TSV/manifest; without it the run is a read-only dry run")
    args = ap.parse_args(argv)

    root = Path(args.root).resolve()
    control_dir = Path(args.control_dir)
    if not control_dir.is_absolute():
        control_dir = root / control_dir
    records, manifest = build_sidecar(control_dir, root, args.source_commit)

    jsonl = render_jsonl(records)
    tsv = render_tsv(records)
    manifest = dict(manifest)
    manifest["outputs"] = {
        "jsonl": Path(args.out_jsonl).as_posix(),
        "tsv": Path(args.out_tsv).as_posix(),
        "manifest": Path(args.out_manifest).as_posix(),
        "jsonl_sha256": _sha256_hex(jsonl.encode("utf-8")),
        "tsv_sha256": _sha256_hex(tsv.encode("utf-8")),
    }

    if args.write:
        _atomic_write(root / args.out_jsonl, jsonl)
        _atomic_write(root / args.out_tsv, tsv)
        _atomic_write(root / args.out_manifest,
                      json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n")
        mode = "written"
    else:
        mode = "dry-run (no files written)"

    summary = {
        "mode": mode,
        "records": manifest["record_count"],
        "corpus": manifest["corpus"],
        "family_flag_counts": manifest["family_flag_counts"],
        "field_dispositions": manifest["field_dispositions"],
        "outputs": manifest["outputs"],
    }
    sys.stdout.write(json.dumps(summary, indent=2, sort_keys=True, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
