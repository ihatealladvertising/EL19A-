#!/usr/bin/env python3
"""Work-order metadata parser, validator and read-only discovery utility.

Structured CONTROL/WO*.md records carry lifecycle and claim state. OPEN with an
empty owner is available; IN_PROGRESS with a concrete owner is the claim record.
RESERVED and CLAIMED remain accepted only for legacy work-order compatibility.
This module does not maintain a second queue or acquire a separate claim lock.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
import pathlib
import re
import sys
import urllib.request
from typing import Any, Dict, List, Optional, Sequence, Tuple

ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_CONTROL_DIR = ROOT_DIR / "CONTROL"
DEFAULT_PINS_PATH = DEFAULT_CONTROL_DIR / "registry_pins.json"

META_RE = re.compile(
    r"<!--\s*WO_META_START\s*-->\s*(.*?)\s*<!--\s*WO_META_END\s*-->",
    re.DOTALL,
)
AUTO_BLOCK_START = "<!-- WO_AUTO_DASHBOARD_START -->"
AUTO_BLOCK_END = "<!-- WO_AUTO_DASHBOARD_END -->"
QUEUE_BLOCK_START = "<!-- WO_QUEUE_DATA_START -->"
QUEUE_BLOCK_END = "<!-- WO_QUEUE_DATA_END -->"

WO_FILE_RE = re.compile(r"^WO(\d+)\.md$")
WO_ID_RE = re.compile(r"^WO(\d+)$")
TITLE_RE = re.compile(r"^#\s*WO(\d+)\s*[—–\-:]\s*(.+)$", re.M)
KV_LINE_RE = lambda key: re.compile(rf"^\*\*{re.escape(key)}:\*\*\s*(.+)$", re.M)

ALLOWED_STATUSES = {"OPEN", "RESERVED", "CLAIMED", "IN_PROGRESS", "BLOCKED", "CLOSED"}
NEW_WO_STATUSES = {"OPEN", "IN_PROGRESS", "BLOCKED", "CLOSED"}
ALLOWED_PRIORITIES = {"P0", "P1", "P2", "P3", "HIGH"}
# Preserve explicit legacy execution-slot labels only on completed historical WOs.
LEGACY_CLOSED_LANES = {"legacy", "worker1", "worker2", "worker3"}
# Dec 5 two-tier model: Tier-A local micro-traces remain OPEN/RECORD_ONLY while
# carrying the live local-agent identity; this exception must not leak into Tier B.
TIER_A_RECORD_ONLY_WO_RANGE = (90146, 90219)
NON_LOCKING_KEYS = {"docs-only", "non-locking", "meta-only"}

HEX_SINGLE_RE = re.compile(r"^(?:0x)?([0-9a-fA-F]{4,8})$")
HEX_RANGE_RE = re.compile(r"^(?:0x)?([0-9a-fA-F]{4,8})\s*[-–..]+\s*(?:0x)?([0-9a-fA-F]{4,8})$")


@dataclass
class ScopeToken:
    raw: str
    kind: str  # "range" | "key" | "exempt"
    lo: int = 0
    hi: int = 0
    key: str = ""

    @property
    def canonical(self) -> str:
        if self.kind == "range":
            if self.lo == self.hi:
                return f"0x{self.lo:08X}"
            return f"0x{self.lo:08X}-0x{self.hi:08X}"
        return self.key


@dataclass
class WorkOrderRecord:
    path: pathlib.Path
    wo_id: str
    num_id: int
    title: str
    status: str
    priority: str
    owner: str
    lane: str
    depends_on: List[str]
    branch: str
    has_meta: bool
    # Read-only legacy fields; never used for dispatch or execution control.
    claimed_at: Optional[str] = None
    lease_hours: int = 0
    target_scope: List[str] = field(default_factory=list)
    meta_raw: Dict[str, Any] = field(default_factory=dict)
    meta_error: Optional[str] = None
    raw_status_text: str = ""


def load_pins(pins_path: pathlib.Path = DEFAULT_PINS_PATH) -> Dict[str, Any]:
    if not pins_path.exists():
        raise FileNotFoundError(f"Missing pins file: {pins_path}")
    return json.loads(pins_path.read_text(encoding="utf-8"))


def parse_iso_utc(ts: str) -> Optional[datetime]:
    if not ts:
        return None
    s = ts.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def normalize_scope_token(raw: str) -> ScopeToken:
    s = raw.strip()
    low = s.lower()
    if low in NON_LOCKING_KEYS:
        return ScopeToken(raw=s, kind="exempt", key=low)

    m_range = HEX_RANGE_RE.match(s)
    if m_range:
        lo = int(m_range.group(1), 16)
        hi = int(m_range.group(2), 16)
        if lo > hi:
            lo, hi = hi, lo
        return ScopeToken(raw=s, kind="range", lo=lo, hi=hi)

    m_single = HEX_SINGLE_RE.match(s)
    if m_single:
        val = int(m_single.group(1), 16)
        return ScopeToken(raw=s, kind="range", lo=val, hi=val)

    return ScopeToken(raw=s, kind="key", key=low)


def scopes_overlap(a: ScopeToken, b: ScopeToken) -> bool:
    if a.kind == "exempt" or b.kind == "exempt":
        return False
    if a.kind == "range" and b.kind == "range":
        return a.lo <= b.hi and b.lo <= a.hi
    if a.kind == "key" and b.kind == "key":
        return a.key == b.key
    return False


def normalize_legacy_status(raw_status: str) -> str:
    up = raw_status.upper()
    if any(tok in up for tok in ("CLOSED", "COMPLETE", "MERGED", "VERIFIED", "SUPERSEDED", "EXHAUSTED")):
        return "CLOSED"
    if re.search(r"\bOPEN\b", up):
        return "OPEN"
    if "BLOCKED" in up:
        return "BLOCKED"
    if any(tok in up for tok in ("CLAIMED", "IN PROGRESS", "INVESTIGATING", "ACTIVE")):
        return "CLAIMED"
    if "RESERVED" in up or "UNCLAIMED" in up or "NOT STARTED" in up:
        return "RESERVED"
    return "CLOSED" if up else "UNKNOWN"


def extract_field(text: str, key: str) -> str:
    m = KV_LINE_RE(key).search(text)
    return m.group(1).strip() if m else ""


def infer_lane(num_id: int, pins: Dict[str, Any]) -> str:
    for lane_name, bounds in pins.get("lanes", {}).items():
        if int(bounds["min_id"]) <= num_id <= int(bounds["max_id"]):
            return lane_name
    return "legacy"


def parse_wo_file(path: pathlib.Path, pins: Dict[str, Any]) -> Optional[WorkOrderRecord]:
    m_fn = WO_FILE_RE.match(path.name)
    if not m_fn:
        return None
    num_id = int(m_fn.group(1))
    default_wo_id = f"WO{num_id}"
    text = path.read_text(encoding="utf-8", errors="replace")

    m_meta = META_RE.search(text)
    if m_meta:
        try:
            meta = json.loads(m_meta.group(1))
            if not isinstance(meta, dict):
                raise ValueError("WO_META block must be a JSON object")
        except Exception as exc:
            return WorkOrderRecord(
                path=path,
                wo_id=default_wo_id,
                num_id=num_id,
                title=default_wo_id,
                status="UNKNOWN",
                priority="P2",
                owner="",
                lane=infer_lane(num_id, pins),
                claimed_at=None,
                    target_scope=[],
                depends_on=[],
                branch="",
                has_meta=True,
                meta_raw={},
                meta_error=f"Invalid JSON in WO_META block: {exc}",
            )

        return WorkOrderRecord(
            path=path,
            wo_id=str(meta.get("wo_id", "")),
            num_id=num_id,
            title=str(meta.get("title", "")),
            status=str(meta.get("status", "")).upper(),
            priority=(str(meta.get("priority", "")).upper() if meta.get("priority") is not None else ""),
            owner=str(meta.get("owner", "")),
            lane=str(meta.get("lane", "")),
            claimed_at=meta.get("claimed_at") or None,
            lease_hours=int(meta.get("lease_hours", pins.get("default_lease_hours", 24)))
            if isinstance(meta.get("lease_hours", 24), int)
            else -1,
            target_scope=list(meta.get("target_scope", []))
            if isinstance(meta.get("target_scope"), list)
            else [],
            depends_on=list(meta.get("depends_on", []))
            if isinstance(meta.get("depends_on"), list)
            else [],
            branch=str(meta.get("branch", "")),
            has_meta=True,
            meta_raw=meta,
            raw_status_text=str(meta.get("status", "")),
        )

    # Legacy-tolerant parse
    m_title = TITLE_RE.search(text)
    title = m_title.group(2).strip() if m_title else default_wo_id
    raw_status = extract_field(text, "Status")
    raw_priority = extract_field(text, "Priority")
    prio_m = re.search(r"\b(P[0-3])\b", raw_priority.upper())
    priority = prio_m.group(1) if prio_m else ("P1" if "P1" in raw_priority else "P2")
    owner = extract_field(text, "Owner")
    branch = extract_field(text, "Branch").strip("`")
    issued = extract_field(text, "Issued") or extract_field(text, "Issued / Closed")
    return WorkOrderRecord(
        path=path,
        wo_id=default_wo_id,
        num_id=num_id,
        title=title,
        status=normalize_legacy_status(raw_status),
        priority=priority,
        owner=owner,
        lane=infer_lane(num_id, pins),
        claimed_at=issued if re.match(r"^\d{4}-\d{2}-\d{2}", issued) else None,
        lease_hours=int(pins.get("default_lease_hours", 24)),
        target_scope=[],
        depends_on=[],
        branch=branch,
        has_meta=False,
        raw_status_text=raw_status,
    )


def is_archived_wo(path: pathlib.Path, control_dir: pathlib.Path) -> bool:
    """Return whether a WO path is below CONTROL/ARCHIVE/."""
    try:
        relative = path.relative_to(control_dir)
    except ValueError:
        return False
    return bool(relative.parts and relative.parts[0] == "ARCHIVE")


def load_live_wos(control_dir: pathlib.Path, pins: Dict[str, Any]) -> List[WorkOrderRecord]:
    """Load only root-level WOs that belong to the live global work pool."""
    records: List[WorkOrderRecord] = []
    for path in sorted(control_dir.glob("WO*.md")):
        record = parse_wo_file(path, pins)
        if record is not None:
            records.append(record)
    records.sort(key=lambda record: record.num_id)
    return records


def load_all_wos(control_dir: pathlib.Path, pins: Dict[str, Any]) -> List[WorkOrderRecord]:
    """Load live WOs plus archived WO reports for IDs and dependency resolution.

    Only files named WO<digits>.md under CONTROL/ARCHIVE/ are treated as archived
    work orders. Generated drafts and other archive documents are not parsed as WOs.
    """
    paths = list(control_dir.glob("WO*.md"))
    archive_dir = control_dir / "ARCHIVE"
    if archive_dir.is_dir():
        paths.extend(archive_dir.rglob("WO*.md"))
    records: List[WorkOrderRecord] = []
    for path in sorted(set(paths)):
        record = parse_wo_file(path, pins)
        if record is not None:
            records.append(record)
    records.sort(key=lambda record: (record.num_id, record.path.as_posix()))
    return records



def discover_nonclosed_work_orders(
    control_dir: pathlib.Path,
    pins: Dict[str, Any],
) -> List[WorkOrderRecord]:
    """Return every current WO report not normalized to CLOSED.

    This is a read-only discovery aid, not a dispatch list or lifecycle authority.
    It intentionally includes unqueued coordinator work and records with missing or
    malformed metadata so a fresh session can inspect the source report.
    """
    return [rec for rec in load_all_wos(control_dir, pins) if rec.status != "CLOSED"]


def render_nonclosed_work_orders(
    control_dir: pathlib.Path,
    pins: Dict[str, Any],
) -> str:
    """Render a transient, deterministic navigation view; persist no second register."""
    records = discover_nonclosed_work_orders(control_dir, pins)
    lines = [
        "# Non-Closed Work-Order Discovery",
        "",
        "> Read-only navigation view generated from current CONTROL/WO*.md files. "
        "This is a read-only discovery view, not a second queue. OPEN and legacy "
        "RESERVED records are claimable; IN_PROGRESS records are owned by the "
        "named owner; inspect ambiguous or legacy records before claiming.",
        "",
        f"Candidates: {len(records)} "
        f"(structured: {sum(r.has_meta and not r.meta_error for r in records)}, "
        f"legacy/unstructured: {sum(not r.has_meta and not r.meta_error for r in records)}, "
        f"malformed: {sum(bool(r.meta_error) for r in records)})",
    ]

    def append_section(heading: str, subset: List[WorkOrderRecord], note: str = "") -> None:
        lines.extend(["", f"## {heading}", ""])
        if note:
            lines.extend([f"> {note}", ""])
        if not subset:
            lines.append("None.")
            return
        lines.extend([
            "| Work order | Status | Priority | Lane | Owner | Title |",
            "|---|---|---|---|---|---|",
        ])
        for rec in subset:
            title = rec.title.replace("|", "/").replace("\n", " ").strip()
            fields = [
                rec.wo_id,
                rec.status or "UNKNOWN",
                rec.priority or "UNSPECIFIED",
                rec.lane or "UNSPECIFIED",
                rec.owner or "UNSPECIFIED",
                title,
            ]
            lines.append("| " + " | ".join(value.replace("|", "/") for value in fields) + " |")
            if rec.meta_error:
                lines.append(f"<!-- {rec.wo_id} metadata error: {rec.meta_error.replace('--', '—')} -->")

    structured = [r for r in records if r.has_meta and not r.meta_error]
    malformed = [r for r in records if r.meta_error]
    legacy = [r for r in records if not r.has_meta and not r.meta_error]
    append_section(
        "Structured non-closed work orders",
        structured,
        "Current structured status/metadata. This is a discovery set, not dispatch permission; inspect the report and live assignment state.",
    )
    append_section(
        "Malformed metadata requiring repair",
        malformed,
        "These reports are included so broken metadata cannot silently disappear from recovery.",
    )
    append_section(
        "Legacy/unstructured non-closed records",
        legacy,
        "Historical text-derived states are not assumed to be live assignments. Reconcile individually before treating any as executable work.",
    )
    return "\n".join(lines) + "\n"



def load_live_queue_config(control_dir: pathlib.Path) -> Optional[Dict[str, Any]]:
    """Read the single authoritative FIFO block embedded in active_work_orders.md."""
    register_path = control_dir / "active_work_orders.md"
    if not register_path.exists():
        return None
    text = register_path.read_text(encoding="utf-8")
    has_start = QUEUE_BLOCK_START in text
    has_end = QUEUE_BLOCK_END in text
    if not has_start and not has_end:
        return None
    if has_start != has_end or text.count(QUEUE_BLOCK_START) != 1 or text.count(QUEUE_BLOCK_END) != 1:
        raise ValueError("queue-data markers must occur exactly once as a matched pair")
    match = re.search(re.escape(QUEUE_BLOCK_START) + r"\s*(.*?)\s*" + re.escape(QUEUE_BLOCK_END), text, re.DOTALL)
    if not match:
        raise ValueError("queue-data block could not be parsed")
    try:
        config = json.loads(match.group(1))
    except Exception as exc:
        raise ValueError(f"queue-data JSON is invalid: {exc}") from exc
    if not isinstance(config, dict) or config.get("schema") != "wo-queue-v1":
        raise ValueError("queue-data schema must be 'wo-queue-v1'")
    if not isinstance(config.get("queues"), list):
        raise ValueError("queue-data 'queues' must be a list")
    return config


def effective_queue_state(rec: WorkOrderRecord, by_id: Dict[str, WorkOrderRecord]) -> Tuple[str, List[str]]:
    """Resolve dispatch state; explicit BLOCKED status is never auto-cleared."""
    missing = [dep for dep in rec.depends_on if dep not in by_id]
    if missing:
        return "MISSING_DEPS", missing
    waiting = [dep for dep in rec.depends_on if by_id[dep].status != "CLOSED"]
    if rec.status == "BLOCKED":
        blockers = ["explicit BLOCKED status; worker review required"]
        blockers.extend(f"{dep} ({by_id[dep].status})" for dep in waiting)
        return "BLOCKED", blockers
    if waiting:
        return "WAITING_DEPS", [f"{dep} ({by_id[dep].status})" for dep in waiting]
    if rec.status in {"CLAIMED", "IN_PROGRESS"}:
        return "ACTIVE", []
    if rec.status == "RESERVED":
        return "READY", []
    return rec.status, []


def validate_live_queues(
    control_dir: pathlib.Path,
    pins: Dict[str, Any],
    records: Sequence[WorkOrderRecord],
) -> List[str]:
    """Return legacy FIFO diagnostics for forensic use only; not a dispatch authority."""
    register_path = control_dir / "active_work_orders.md"
    if not register_path.exists():
        return []
    try:
        config = load_live_queue_config(control_dir)
    except ValueError as exc:
        return [f"active_work_orders.md: {exc}"]
    if config is None:
        return ["active_work_orders.md: missing authoritative WO_QUEUE_DATA block"]
    errors: List[str] = []
    by_id = {rec.wo_id: rec for rec in records}
    seen_slots = set()
    seen_work_orders: Dict[str, str] = {}
    lanes = pins.get("lanes", {})
    for index, queue in enumerate(config["queues"]):
        prefix = f"active_work_orders.md queue[{index}]"
        if not isinstance(queue, dict):
            errors.append(f"{prefix}: must be an object")
            continue
        slot = str(queue.get("slot", "")).strip()
        owner = str(queue.get("owner", "")).strip()
        lane = str(queue.get("lane", "")).strip()
        work_orders = queue.get("work_orders")
        if not slot:
            errors.append(f"{prefix}: missing slot")
        elif slot.casefold() in seen_slots:
            errors.append(f"{prefix}: duplicate slot {slot!r}")
        else:
            seen_slots.add(slot.casefold())
        if not owner:
            errors.append(f"{prefix}: missing owner")
        if lane not in lanes:
            errors.append(f"{prefix}: unknown lane {lane!r}")
        if not isinstance(work_orders, list):
            errors.append(f"{prefix}: work_orders must be a list")
            continue
        local_seen = set()
        for position, wo_id in enumerate(work_orders, start=1):
            item_prefix = f"{prefix} {slot or '?'} position {position}"
            if not isinstance(wo_id, str) or not WO_ID_RE.match(wo_id):
                errors.append(f"{item_prefix}: invalid work-order ID {wo_id!r}")
                continue
            if wo_id in local_seen:
                errors.append(f"{item_prefix}: duplicate {wo_id} in the same FIFO")
                continue
            local_seen.add(wo_id)
            if wo_id in seen_work_orders:
                errors.append(f"{item_prefix}: {wo_id} is already assigned to {seen_work_orders[wo_id]}")
                continue
            seen_work_orders[wo_id] = slot or f"queue[{index}]"
            rec = by_id.get(wo_id)
            if rec is None:
                errors.append(f"{item_prefix}: work order {wo_id} has no CONTROL/{wo_id}.md record")
                continue
            if not rec.has_meta:
                errors.append(f"{item_prefix}: queued work order {wo_id} must have structured WO_META")
            if rec.owner != owner:
                errors.append(f"{item_prefix}: owner mismatch for {wo_id}: queue={owner!r}, metadata={rec.owner!r}")
            if rec.lane != lane:
                errors.append(f"{item_prefix}: lane mismatch for {wo_id}: queue={lane!r}, metadata={rec.lane!r}")
            if rec.status not in {"RESERVED", "CLAIMED", "IN_PROGRESS", "BLOCKED"}:
                errors.append(f"{item_prefix}: {wo_id} has non-runnable lifecycle {rec.status!r}")
            for dep in rec.depends_on:
                if dep not in by_id:
                    errors.append(f"{item_prefix}: {wo_id} has missing dependency {dep}")
    return errors


def is_strict_record(rec: WorkOrderRecord, pins: Dict[str, Any], forced_files: Sequence[str]) -> bool:
    if rec.has_meta:
        return True
    if rec.num_id > int(pins.get("legacy_cutoff_id", 65163)):
        return True
    norm_forced = {pathlib.Path(f).as_posix() for f in forced_files}
    try:
        rel = rec.path.relative_to(ROOT_DIR).as_posix()
    except ValueError:
        rel = rec.path.name
    return rel in norm_forced or rec.path.name in norm_forced


def validate_repo(
    control_dir: pathlib.Path,
    pins: Dict[str, Any],
    changed_files: Optional[Sequence[str]] = None,
    forbid_register_edit: bool = False,
    allow_pins_edit: bool = False,
    strict_all: bool = False,
) -> List[str]:
    errors: List[str] = []
    changed = [pathlib.Path(f).as_posix() for f in (changed_files or [])]

    if forbid_register_edit and changed:
        protected = {pathlib.Path(p).as_posix() for p in pins.get("protected_generated_files", [])}
        if not allow_pins_edit:
            protected.add("CONTROL/registry_pins.json")
        for f in changed:
            if f in protected:
                errors.append(
                    f"Worker branch/PR modified protected auto-generated file `{f}`. "
                    "Only GitHub Actions rebuilds protected registers on `main`."
                )

    records = load_all_wos(control_dir, pins)
    # The protected FIFO document is legacy compatibility material. Its slots,
    # order, owners and lifecycle snapshots do not assign work or block claims.
    known_wo_ids = {rec.wo_id for rec in records}
    seen_ids: Dict[str, pathlib.Path] = {}
    banned_owners = {t.strip().lower() for t in pins.get("banned_owner_tokens", [])}
    lanes = pins.get("lanes", {})

    for rec in records:
        if rec.wo_id in seen_ids:
            errors.append(
                f"Duplicate WO ID {rec.wo_id} in {rec.path.as_posix()} and "
                f"{seen_ids[rec.wo_id].as_posix()}"
            )
        seen_ids[rec.wo_id] = rec.path

        if is_archived_wo(rec.path, control_dir) and rec.status != "CLOSED":
            errors.append(
                f"{rec.path.as_posix()}: archived work-order reports must be CLOSED "
                f"(found {rec.status or 'UNKNOWN'})"
            )

        strict = strict_all or is_strict_record(rec, pins, changed)
        if not strict:
            continue

        if rec.meta_error:
            errors.append(f"{rec.path.name}: {rec.meta_error}")
            continue
        if not rec.has_meta:
            errors.append(
                f"{rec.path.name}: missing required <!-- WO_META_START --> JSON block for strict v4 validation"
            )
            continue

        required = (
            "wo_id",
            "title",
            "lane",
            "status",
            "priority",
            "owner",
            "depends_on",
            "branch",
        )
        for key in required:
            if key not in rec.meta_raw:
                errors.append(f"{rec.path.name}: missing required metadata field `{key}`")

        expected_id = f"WO{rec.num_id}"
        if rec.wo_id != expected_id:
            errors.append(f"{rec.path.name}: `wo_id` ({rec.wo_id!r}) must match filename ({expected_id})")

        if not rec.title.strip():
            errors.append(f"{rec.path.name}: `title` must be non-empty")

        if rec.status not in ALLOWED_STATUSES:
            errors.append(f"{rec.path.name}: invalid `status` {rec.status!r} (expected {sorted(ALLOWED_STATUSES)})")

        if rec.priority not in ALLOWED_PRIORITIES and not (rec.status == "CLOSED" and rec.priority == ""):
            errors.append(
                f"{rec.path.name}: invalid `priority` {rec.priority!r} "
                f"(expected {sorted(ALLOWED_PRIORITIES)}; null is allowed only for CLOSED records)"
            )

        if rec.lane not in lanes and not (rec.status == "CLOSED" and rec.lane in LEGACY_CLOSED_LANES):
            errors.append(f"{rec.path.name}: unknown `lane` {rec.lane!r} (valid: {sorted(lanes)}; legacy slot labels are accepted only for CLOSED records)")
        # Lane is an ID/allocation namespace, not an execution permission or claim.
        # The WO record itself carries the only live owner state.

        owner_clean = rec.owner.strip().lower()
        try:
            numeric_wo_id = int(rec.wo_id.removeprefix("WO"))
        except (TypeError, ValueError):
            numeric_wo_id = -1
        tier_a_record_only = TIER_A_RECORD_ONLY_WO_RANGE[0] <= numeric_wo_id <= TIER_A_RECORD_ONLY_WO_RANGE[1]
        if rec.status == "OPEN":
            if owner_clean and not tier_a_record_only:
                errors.append(f"{rec.path.name}: OPEN work orders must have an empty owner; claim by publishing IN_PROGRESS plus the executor ID")
            elif owner_clean and (
                owner_clean in banned_owners
                or "current session" in owner_clean
                or "this session" in owner_clean
                or owner_clean == "unclaimed"
            ):
                errors.append(f"{rec.path.name}: Tier-A RECORD_ONLY OPEN owner must be a concrete local executor ID")
        elif rec.status in {"CLAIMED", "IN_PROGRESS", "CLOSED"}:
            if not owner_clean or owner_clean in banned_owners or "current session" in owner_clean or "this session" in owner_clean or owner_clean == "unclaimed":
                errors.append(
                    f"{rec.path.name}: ambiguous or missing `owner` ({rec.owner!r}); "
                    "use a concrete session/worker ID (never `current session`)"
                )
        elif rec.status == "RESERVED":
            if owner_clean in banned_owners:
                errors.append(f"{rec.path.name}: banned placeholder `owner` ({rec.owner!r})")

        if not isinstance(rec.meta_raw.get("depends_on"), list):
            errors.append(f"{rec.path.name}: `depends_on` must be a list")
        else:
            for dep in rec.depends_on:
                if not isinstance(dep, str) or not WO_ID_RE.match(dep):
                    errors.append(f"{rec.path.name}: invalid `depends_on` entry {dep!r}")
                elif dep == rec.wo_id:
                    errors.append(f"{rec.path.name}: cannot depend on self ({dep})")
                elif rec.status != "CLOSED" and dep not in known_wo_ids:
                    errors.append(f"{rec.path.name}: missing dependency {dep}")

    return errors


def fetch_remote_wo_ids(repo: str, branch: str) -> Optional[List[int]]:
    url = f"https://api.github.com/repos/{repo}/contents/CONTROL?ref={branch}"
    req = urllib.request.Request(url, headers={"User-Agent": "el19a-wo-registry"})
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            items = json.loads(resp.read().decode("utf-8"))
        ids: List[int] = []
        for it in items:
            m = WO_FILE_RE.match(it.get("name", ""))
            if m:
                ids.append(int(m.group(1)))
        return ids
    except Exception:
        return None


def compute_next_id(
    control_dir: pathlib.Path,
    pins: Dict[str, Any],
    lane: str,
    use_remote: bool = False,
) -> int:
    lanes = pins.get("lanes", {})
    if lane not in lanes:
        raise ValueError(f"Unknown lane {lane!r}. Valid lanes: {sorted(lanes)}")
    lo = int(lanes[lane]["min_id"])
    hi = int(lanes[lane]["max_id"])

    records = load_all_wos(control_dir, pins)
    used_ids = {r.num_id for r in records if lo <= r.num_id <= hi}
    if use_remote:
        remote_ids = fetch_remote_wo_ids(
            pins.get("repository", "ihatealladvertising/EL19A-"),
            pins.get("authority_branch", "main"),
        )
        if remote_ids is not None:
            used_ids.update(i for i in remote_ids if lo <= i <= hi)

    candidate = (max(used_ids) + 1) if used_ids else lo
    if candidate > hi:
        raise RuntimeError(f"Lane `{lane}` exhausted ({lo}..{hi})")
    return candidate


def build_dashboard_markdown(
    control_dir: pathlib.Path,
    pins: Dict[str, Any],
    now_dt: Optional[datetime] = None,
) -> str:
    """Return a notice that the former readiness dashboard is retired."""
    return (
        "# Retired Work-Order Readiness Dashboard\n\n"
        "> This file is no longer an operational control. Do not use generated "
        "READY/WAITING states, lease health or target-scope locks to dispatch or "
        "block work.\n\n"
        "Use each CONTROL/WO<ID>.md record for lifecycle and claim state, "
        "CONTROL/WORKER_PROTOCOL.md for execution and "
        "CONTROL/INTEGRATION_PROCEDURE.md for publication.\n"
    )

def inject_dashboard_into_register(register_path: pathlib.Path, dashboard_md: str) -> str:
    """Do not reinsert the retired dashboard into the live assignment register."""
    return register_path.read_text(encoding="utf-8")

def render_init_wo(
    wo_id: str,
    title: str,
    lane: str,
    owner: str,
    priority: str,
    scope: Optional[List[str]] = None,
    depends_on: Optional[List[str]] = None,
    branch: str = "main",
    claimed_at: str = "",
    status: str = "OPEN",
    lease_hours: int = 24,
) -> str:
    """Render a simple WO. Legacy scope/claim arguments are accepted but ignored."""
    meta = {
        "wo_id": wo_id,
        "title": title,
        "lane": lane,
        "status": status,
        "priority": priority,
        "owner": owner,
        "depends_on": depends_on or [],
        "branch": "main",
    }
    meta_json = json.dumps(meta, indent=2)
    return (
        f"# {wo_id} — {title}\n\n"
        f"<!-- WO_META_START -->\n{meta_json}\n<!-- WO_META_END -->\n\n"
        f"**Status:** {status}  \n"
        f"**Priority:** {priority}  \n"
        f"**Owner:** `{owner}` (`{lane}` lane)  \n"
        "**Branch:** `main`  \n\n"
        "## Objective\n\n"
        "- State the bounded question, inputs, useful steps and stop condition.\n\n"
        "## Evidence and result\n\n"
        "- Record source references, observations, conclusion, uncertainty and limitations.\n\n"
        "## Findings disposition\n\n"
        "- PROMOTE, RECONCILE or RECORD_ONLY, with a short reason.\n"
    )
def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="EL19A Work-Order Claim Metadata Validator")
    parser.add_argument("--control-dir", type=pathlib.Path, default=DEFAULT_CONTROL_DIR)
    parser.add_argument("--pins", type=pathlib.Path, default=DEFAULT_PINS_PATH)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_discover = sub.add_parser(
        "discover-open",
        help="List all non-CLOSED WO report candidates in the global pool (read-only)",
    )

    p_val = sub.add_parser("validate", help="Validate WO metadata and dependency references; ignore legacy FIFO dispatch state")
    p_val.add_argument("--changed-files", nargs="*", default=[])
    p_val.add_argument("--forbid-register-edit", action="store_true")
    p_val.add_argument("--allow-pins-edit", action="store_true")
    p_val.add_argument("--strict-all", action="store_true")

    p_reb = sub.add_parser("rebuild", help="Write the retired dashboard notice; never changes live assignments")
    p_reb.add_argument("--out", type=pathlib.Path, default=DEFAULT_CONTROL_DIR / "WO_LIVE_INDEX.md")
    p_reb.add_argument("--inject-register", type=pathlib.Path, default=None)
    p_reb.add_argument("--now", type=str, default=None, help="Override UTC reference clock (ISO-8601)")

    p_next = sub.add_parser("next-id", help="Show the next free WO ID in a lane")
    p_next.add_argument("--lane", required=True)
    p_next.add_argument("--remote", action="store_true", help="Also query GitHub main branch over HTTPS")

    p_init = sub.add_parser("init", help="Create a simple structured WO file in an assigned lane")
    p_init.add_argument("--lane", required=True)
    p_init.add_argument("--owner", default="", help="Leave empty for an OPEN unclaimed work order; set only when claiming")
    p_init.add_argument("--title", required=True)
    p_init.add_argument("--priority", default="P1", choices=sorted(ALLOWED_PRIORITIES))
    p_init.add_argument("--depends-on", nargs="*", default=[])
    p_init.add_argument("--status", default="OPEN", choices=sorted(NEW_WO_STATUSES))
    p_init.add_argument("--wo-id", default=None, help="Explicit WOxxxxx ID (auto-allocated if omitted)")
    p_init.add_argument("--remote", action="store_true")

    args = parser.parse_args(argv)
    pins = load_pins(args.pins)

    if args.cmd == "discover-open":
        print(render_nonclosed_work_orders(args.control_dir, pins), end="")
        return 0

    if args.cmd == "validate":
        errs = validate_repo(
            args.control_dir,
            pins,
            changed_files=args.changed_files,
            forbid_register_edit=args.forbid_register_edit,
            allow_pins_edit=args.allow_pins_edit,
            strict_all=args.strict_all,
        )
        if errs:
            print(f"VALIDATION FAILED ({len(errs)} error(s)):", file=sys.stderr)
            for e in errs:
                print(f"  - {e}", file=sys.stderr)
            return 1
        print("VALIDATION PASS: checked WO metadata and dependency references; legacy FIFO state is non-authoritative.")
        return 0

    if args.cmd == "rebuild":
        now_dt = parse_iso_utc(args.now) if args.now else None
        dash = build_dashboard_markdown(args.control_dir, pins, now_dt=now_dt)
        args.out.write_text(dash, encoding="utf-8")
        print(f"Wrote {args.out} ({len(dash)} chars)")
        if args.inject_register is not None:
            updated = inject_dashboard_into_register(args.inject_register, dash)
            args.inject_register.write_text(updated, encoding="utf-8")
            print(f"Updated auto-dashboard block in {args.inject_register} ({len(updated)} chars)")
        return 0

    if args.cmd == "next-id":
        nxt = compute_next_id(args.control_dir, pins, args.lane, use_remote=args.remote)
        print(f"NEXT_ID=WO{nxt} (lane={args.lane})")
        return 0

    if args.cmd == "init":
        if args.wo_id:
            m = WO_ID_RE.match(args.wo_id)
            if not m:
                print(f"Invalid --wo-id {args.wo_id!r}", file=sys.stderr)
                return 2
            num_id = int(m.group(1))
        else:
            num_id = compute_next_id(args.control_dir, pins, args.lane, use_remote=args.remote)
        wo_id = f"WO{num_id}"
        target = args.control_dir / f"{wo_id}.md"
        if target.exists():
            print(f"Refusing to overwrite existing {target}", file=sys.stderr)
            return 2
        branch = "main"
        content = render_init_wo(
            wo_id=wo_id,
            title=args.title,
            lane=args.lane,
            owner=args.owner,
            priority=args.priority,
            depends_on=args.depends_on,
            branch=branch,
            status=args.status,
            lease_hours=int(pins.get("default_lease_hours", 24)),
        )
        target.write_text(content, encoding="utf-8")
        errs = validate_repo(args.control_dir, pins)
        if errs:
            target.unlink(missing_ok=True)
            print("Created WO failed validation:", file=sys.stderr)
            for e in errs:
                print(f"  - {e}", file=sys.stderr)
            return 1
        print(f"Created valid {target}")
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
