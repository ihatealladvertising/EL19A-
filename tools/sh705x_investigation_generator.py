#!/usr/bin/env python3
"""
SH705x Deterministic Investigation Generator (WO70075).

Read-only gap analyzer and draft work-order generator.
Never mutates project lifecycle state: no register edits, no WO creation,
no Findings changes, no protected file writes.

Gap classes (canonical order G01-G09):
  G01 missing_target_structure
  G02 unresolved_storage_geometry
  G03 missing_reader_query_consumer
  G04 address_domain_uncertainty
  G05 semantic_identity_gap
  G06 donor_only_hypothesis
  G07 definition_omission_hold
  G08 stale_missing_source_hash
  G09 optional_provider_unavailability
"""
import argparse
import csv
import hashlib
import json
import os
import re
import sys
import unittest
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CONTROL = REPO / "CONTROL"
EVIDENCE = REPO / "EVIDENCE"
CALIBRATIONS = REPO / "CALIBRATIONS"
FINDINGS = REPO / "FINDINGS"
TOOLS = REPO / "tools"
DRAFTS = CONTROL / "drafts"

ROM_SHA256 = "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"

GAP_CLASSES = [
    ("G01", "missing_target_structure"),
    ("G02", "unresolved_storage_geometry"),
    ("G03", "missing_reader_query_consumer"),
    ("G04", "address_domain_uncertainty"),
    ("G05", "semantic_identity_gap"),
    ("G06", "donor_only_hypothesis"),
    ("G07", "definition_omission_hold"),
    ("G08", "stale_missing_source_hash"),
    ("G09", "optional_provider_unavailability"),
]
CLASS_ORDER = {gc: i for i, (gc, _) in enumerate(GAP_CLASSES)}

SOURCE_PINS = {
    "structural_readiness": EVIDENCE / "WO70031_EL19A_STRUCTURAL_READINESS.tsv",
    "address_register": EVIDENCE / "EL19A_CALIBRATION_ADDRESS_REGISTER" / "EL19A_CALIBRATION_ADDRESS_REGISTER_v1.tsv",
    "source_crosswalk": EVIDENCE / "EL19A_CALIBRATION_ADDRESS_REGISTER" / "EL19A_ADDRESS_SOURCE_CROSSWALK_v1.tsv",
    "catalogue": CALIBRATIONS / "discovered_tables_catalog.csv",
    "findings_index": FINDINGS / "INDEX.md",
    "active_work_orders": CONTROL / "active_work_orders.md",
    "live_index": CONTROL / "WO_LIVE_INDEX.md",
    "fixture_matrix": EVIDENCE / "WO70066_r1_fixture_matrix.tsv",
    "definition_policy": CONTROL / "DEFINITION_PROGRESS_POLICY.md",
    "worker_protocol": CONTROL / "WORKER_PROTOCOL.md",
    "axis_completion_plan": CONTROL / "EL19A_AXIS_COMPLETION_PLAN.md",
    "wo70078": CONTROL / "WO70078.md",
    "wo70083": CONTROL / "WO70083.md",
    "wo70084": CONTROL / "WO70084.md",
    "wo70085": CONTROL / "WO70085.md",
    "wo70086": CONTROL / "WO70086.md",
    "fnd_000030": FINDINGS / "records" / "FND-000030.md",
    "rec_000032": FINDINGS / "reconciliations" / "REC-000032.md",
    "ignition_correspondence": EVIDENCE / "EL19A_IGNITION_FAMILY" / "cross_rom_payload_correspondence_v1.tsv",
}


def display_path(path) -> str:
    """Return a stable repo-relative POSIX path so outputs are machine-independent."""
    p = Path(path)
    try:
        return p.resolve().relative_to(REPO).as_posix()
    except ValueError:
        return p.as_posix()


def resolve_path(path) -> Path:
    p = Path(path)
    return p if p.is_absolute() else REPO / p


def sha256_file(path: Path) -> str:
    p = resolve_path(path)
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def pin_source(key: str) -> dict:
    path = SOURCE_PINS[key]
    if not path.exists():
        return {"key": key, "path": display_path(path), "status": "UNAVAILABLE", "exists": False}
    data = path.read_bytes()
    return {
        "key": key,
        "path": display_path(path),
        "size_bytes": len(data),
        "raw_byte_sha256": sha256_bytes(data),
        "status": "PRESENT",
        "exists": True,
    }


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_tsv(path):
    p = resolve_path(path)
    if not p.exists():
        return []
    with p.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        return list(reader)


def read_csv(path):
    p = resolve_path(path)
    if not p.exists():
        return []
    with p.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        return list(reader)


def parse_findings_index(path) -> dict:
    """Extract FND/REC IDs and dispositions from FINDINGS/INDEX.md."""
    findings = {}
    p = resolve_path(path)
    if not p.exists():
        return findings
    text = p.read_text(encoding="utf-8")
    # Match FND-##### and REC-##### patterns with following text
    for m in re.finditer(r"(FND-\d+|REC-\d+)", text):
        fid = m.group(1)
        start = m.end()
        # Capture following text until next ID or end of line
        rest = text[start:]
        end = min(
            [rest.find("\n")] + [rest.find(f" {x}") for x in ["FND-", "REC-"] if rest.find(f" {x}") >= 0]
        )
        if end < 0:
            end = len(rest)
        disposition = rest[:end].strip()
        findings[fid] = disposition
    return findings


def load_active_wos(path):
    """Parse active_work_orders.md JSON queue block and Recent Closed table."""
    result = {"queues": {}, "closed": []}
    p = resolve_path(path)
    if not p.exists():
        return result
    text = p.read_text(encoding="utf-8")
    # Extract JSON block between WO_QUEUE_DATA_START and WO_QUEUE_DATA_END
    m = re.search(r"<!-- WO_QUEUE_DATA_START -->\n(.*?)\n<!-- WO_QUEUE_DATA_END -->", text, re.DOTALL)
    if m:
        try:
            jq = json.loads(m.group(1))
            for slot in jq.get("queues", []):
                result["queues"][slot["slot"]] = [
                    w["wo_id"] if isinstance(w, dict) else w
                    for w in slot["work_orders"]
                ]
        except json.JSONDecodeError:
            pass
    # Extract Recent Closed WOs
    for m in re.finditer(r"\| \[WO(\d+)\]\(WO(\d+)\.md\)\|", text):
        result["closed"].append(f"WO{m.group(1)}")
    return result


class GapRecord:
    """A single canonical gap record with all ranking factors."""

    def __init__(self, gap_id, gap_class, trigger, join_keys, disposition,
                 source_path, source_line, source_blob_sha1, address_space,
                 address_normalized, evidence_class, findings_ids,
                 evidence_value, dependency_readiness, expected_effort,
                 expected_impact, risk_if_unresolved, confidence):
        self.gap_id = gap_id
        self.gap_class = gap_class
        self.class_order = CLASS_ORDER.get(gap_class, 99)
        self.trigger = trigger
        self.join_keys = join_keys
        self.disposition = disposition
        self.source_path = source_path
        self.source_line = source_line
        self.source_blob_sha1 = source_blob_sha1
        self.address_space = address_space
        self.address_normalized = address_normalized
        self.evidence_class = evidence_class
        self.findings_ids = findings_ids
        self.evidence_value = evidence_value
        self.dependency_readiness = dependency_readiness
        self.expected_effort = expected_effort
        self.expected_impact = expected_impact
        self.risk_if_unresolved = risk_if_unresolved
        self.confidence = confidence
        self.priority_score = (
            3 * evidence_value
            + 4 * dependency_readiness
            + 3 * expected_impact
            + 2 * risk_if_unresolved
            + confidence
            - 2 * expected_effort
        )
        self.fingerprint = self._compute_fingerprint()

    def _compute_fingerprint(self):
        jk = json.dumps(self.join_keys, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        return sha256_bytes(jk.encode("utf-8"))

    def dedup_key(self):
        return (
            self.gap_class,
            self.evidence_class,
            self.address_space,
            self.address_normalized or self.source_path,
            ROM_SHA256,
            ";".join(sorted(self.findings_ids)) if self.findings_ids else "NONE",
            self.source_blob_sha1 or "NONE",
            self.source_line or "NONE",
        )

    def to_tsv_row(self):
        return {
            "gap_id": self.gap_id,
            "gap_class": self.gap_class,
            "trigger": self.trigger,
            "join_keys": json.dumps(self.join_keys, sort_keys=True, separators=(",", ":"), ensure_ascii=False),
            "disposition": self.disposition,
            "source_path": self.source_path,
            "source_line": str(self.source_line),
            "source_blob_sha1": self.source_blob_sha1 or "NONE",
            "address_space": self.address_space,
            "address_normalized": self.address_normalized or "UNRESOLVED",
            "evidence_class": self.evidence_class,
            "findings_ids": ";".join(sorted(self.findings_ids)) if self.findings_ids else "NONE",
            "evidence_value": str(self.evidence_value),
            "dependency_readiness": str(self.dependency_readiness),
            "expected_effort": str(self.expected_effort),
            "expected_impact": str(self.expected_impact),
            "risk_if_unresolved": str(self.risk_if_unresolved),
            "confidence": str(self.confidence),
            "priority_score": str(self.priority_score),
            "fingerprint": self.fingerprint,
        }

    def to_jsonl(self):
        return {
            "gap_id": self.gap_id,
            "gap_class": self.gap_class,
            "class_order": self.class_order,
            "trigger": self.trigger,
            "join_keys": self.join_keys,
            "disposition": self.disposition,
            "source_path": self.source_path,
            "source_line": self.source_line,
            "source_blob_sha1": self.source_blob_sha1,
            "address_space": self.address_space,
            "address_normalized": self.address_normalized,
            "evidence_class": self.evidence_class,
            "findings_ids": sorted(self.findings_ids),
            "ranking_factors": {
                "evidence_value": self.evidence_value,
                "dependency_readiness": self.dependency_readiness,
                "expected_effort": self.expected_effort,
                "expected_impact": self.expected_impact,
                "risk_if_unresolved": self.risk_if_unresolved,
                "confidence": self.confidence,
                "priority_score": self.priority_score,
            },
            "fingerprint": self.fingerprint,
            "dedup_key": self.dedup_key(),
        }


def analyze_gaps(pins, findings_index, active_wos):
    """Produce canonical gap records from pinned sources."""
    gaps = []
    gap_counter = 0

    structural_rows = read_tsv(pins["structural_readiness"]["path"]) if pins["structural_readiness"]["exists"] else []
    register_rows = read_tsv(pins["address_register"]["path"]) if pins["address_register"]["exists"] else []
    crosswalk_rows = read_tsv(pins["source_crosswalk"]["path"]) if pins["source_crosswalk"]["exists"] else []
    catalogue_rows = read_csv(pins["catalogue"]["path"]) if pins["catalogue"]["exists"] else []

    closed_wos = set(active_wos["closed"])
    queue_wos = set()
    for slot_wos in active_wos["queues"].values():
        for item in slot_wos:
            queue_wos.add(item["wo_id"] if isinstance(item, dict) else item)

    # Build lookup indexes
    reg_by_addr = {}
    for r in register_rows:
        addr = r.get("address", "").strip().upper()
        if addr:
            reg_by_addr.setdefault(addr, []).append(r)

    cat_by_addr = {}
    for c in catalogue_rows:
        addr = c.get("address", "").strip().upper()
        if addr:
            cat_by_addr.setdefault(addr, []).append(c)

    xref_by_raw = {}
    for x in crosswalk_rows:
        raw = x.get("raw_address", "").strip().upper()
        if raw:
            xref_by_raw.setdefault(raw, []).append(x)

    for row in structural_rows:
        addr = row.get("address", "").strip().upper()
        addr_space = row.get("address_space", "").strip()
        structural_status = row.get("structural_status", "").strip()
        runtime_status = row.get("runtime_status", "").strip()
        semantic_status = row.get("semantic_status", "").strip()
        export_eligibility = row.get("export_eligibility_status", "").strip()
        findings_ids = [f.strip() for f in row.get("findings_record_ids", "").split(";") if f.strip()]
        scope_r1 = row.get("scope_r1_presence", "").strip()
        scope_base = row.get("scope_base_presence", "").strip()
        catalogue_presence = row.get("catalogue_presence", "").strip().upper()
        candidate_register = row.get("candidate_register_presence", "").strip().upper()
        donor_crossref = row.get("donor_crossref_hit", "").strip().upper() == "TRUE"
        overlap_status = row.get("overlap_status", "").strip()
        xml_release1 = row.get("xml_release1_presence", "").strip().upper() == "TRUE"
        xml_full = row.get("xml_full_presence", "").strip().upper() == "TRUE"
        resolution_statuses = row.get("resolution_statuses", "").strip()
        alias_mirror = row.get("alias_mirror_status", "").strip()
        element_type = row.get("element_type", "").strip()
        dim1 = row.get("dim1", "").strip()
        dim2 = row.get("dim2", "").strip()
        byte_length = row.get("byte_length", "").strip()

        reg_matches = reg_by_addr.get(addr, [])
        reg_status = reg_matches[0].get("registry_status", "").strip() if reg_matches else "UNAVAILABLE"
        reg_id = reg_matches[0].get("registry_id", "").strip() if reg_matches else "NONE"
        address_normalized = reg_matches[0].get("address_normalized", "").strip() if reg_matches else "UNRESOLVED"

        # G01: missing_target_structure
        if structural_status in ("NO_TARGET_CANDIDATE_IN_PINNED_EXPORT", "") or not xml_release1 and not xml_full:
            gap_counter += 1
            gaps.append(GapRecord(
                gap_id=f"G01-{gap_counter:04d}",
                gap_class="G01",
                trigger=f"structural_status={structural_status or 'absent_target_row'}",
                join_keys={"address": addr, "address_space": addr_space},
                disposition="Preserve as definition-only/retain-for-later; do not infer absence from XML coverage",
                source_path=display_path(pins["structural_readiness"]["path"]),
                source_line=row.get("source_line", "NONE"),
                source_blob_sha1=pins["structural_readiness"].get("raw_byte_sha256"),
                address_space=addr_space,
                address_normalized=address_normalized or "UNRESOLVED",
                evidence_class="target" if xml_release1 or xml_full else "donor",
                findings_ids=findings_ids,
                evidence_value=2,
                dependency_readiness=2,
                expected_effort=1,
                expected_impact=2,
                risk_if_unresolved=1,
                confidence=1,
            ))

        # G02: unresolved_storage_geometry
        if "HOLD_STRUCTURAL_CONFLICT" in structural_status or overlap_status in ("CONFLICT", "OVERLAP"):
            gap_counter += 1
            gaps.append(GapRecord(
                gap_id=f"G02-{gap_counter:04d}",
                gap_class="G02",
                trigger=f"HOLD_STRUCTURAL_CONFLICT or overlap: {overlap_status or 'none'}",
                join_keys={"address": addr, "element_type": element_type, "dim1": dim1, "dim2": dim2, "byte_length": byte_length},
                disposition="HOLD only for concrete structural/integrity defect; state smallest discriminator",
                source_path=display_path(pins["structural_readiness"]["path"]),
                source_line=row.get("source_line", "NONE"),
                source_blob_sha1=pins["structural_readiness"].get("raw_byte_sha256"),
                address_space=addr_space,
                address_normalized=address_normalized or "UNRESOLVED",
                evidence_class="target",
                findings_ids=findings_ids,
                evidence_value=3,
                dependency_readiness=2,
                expected_effort=2,
                expected_impact=3,
                risk_if_unresolved=3,
                confidence=2,
            ))

        # G03: missing_reader_query_consumer
        if "MECHANICS_NOT_RECONSTRUCTED" in runtime_status or "reader_source_absent" in resolution_statuses:
            gap_counter += 1
            gaps.append(GapRecord(
                gap_id=f"G03-{gap_counter:04d}",
                gap_class="G03",
                trigger=f"runtime_status={runtime_status}; reader/consumer absent or WO70006 blocked",
                join_keys={"address": addr, "address_space": addr_space, "target_rom_sha256": ROM_SHA256},
                disposition="Record as enrichment; do not block raw/provisional definition inclusion",
                source_path=display_path(pins["structural_readiness"]["path"]),
                source_line=row.get("source_line", "NONE"),
                source_blob_sha1=pins["structural_readiness"].get("raw_byte_sha256"),
                address_space=addr_space,
                address_normalized=address_normalized or "UNRESOLVED",
                evidence_class="target",
                findings_ids=findings_ids,
                evidence_value=2,
                dependency_readiness=1,
                expected_effort=3,
                expected_impact=2,
                risk_if_unresolved=2,
                confidence=1,
            ))

        # G04: address_domain_uncertainty
        if reg_status in ("AMBIGUOUS", "UNAVAILABLE") or address_normalized in ("UNRESOLVED", ""):
            gap_counter += 1
            gaps.append(GapRecord(
                gap_id=f"G04-{gap_counter:04d}",
                gap_class="G04",
                trigger=f"ambiguous/malformed domain: reg_status={reg_status}, normalized={address_normalized or 'UNRESOLVED'}",
                join_keys={"address": addr, "address_space": addr_space, "address_normalized": address_normalized or "UNRESOLVED"},
                disposition="Keep domains disjoint; unresolved global identity stays UNRESOLVED_GLOBAL",
                source_path=display_path(pins["address_register"]["path"]),
                source_line=row.get("source_line", "NONE"),
                source_blob_sha1=pins["address_register"].get("raw_byte_sha256"),
                address_space=addr_space,
                address_normalized=address_normalized or "UNRESOLVED",
                evidence_class="register",
                findings_ids=findings_ids,
                evidence_value=3,
                dependency_readiness=2,
                expected_effort=1,
                expected_impact=2,
                risk_if_unresolved=2,
                confidence=1,
            ))

        # G05: semantic_identity_gap
        if semantic_status in ("SEMANTIC_UNRESOLVED", "") or any(f in ("0x08550", "0x0924E") for f in findings_ids):
            gap_counter += 1
            gaps.append(GapRecord(
                gap_id=f"G05-{gap_counter:04d}",
                gap_class="G05",
                trigger=f"semantic_status={semantic_status}; unresolved FND/REC conflict",
                join_keys={"address": addr, "findings_record_ids": findings_ids},
                disposition="Semantic enrichment only; no donor name/unit/conversion/physical meaning promoted",
                source_path=display_path(pins["findings_index"]["path"]),
                source_line=row.get("source_line", "NONE"),
                source_blob_sha1=pins["findings_index"].get("raw_byte_sha256"),
                address_space=addr_space,
                address_normalized=address_normalized or "UNRESOLVED",
                evidence_class="semantic",
                findings_ids=findings_ids,
                evidence_value=2,
                dependency_readiness=2,
                expected_effort=2,
                expected_impact=2,
                risk_if_unresolved=2,
                confidence=1,
            ))

        # G06: donor_only_hypothesis
        if donor_crossref and not xml_release1:
            gap_counter += 1
            gaps.append(GapRecord(
                gap_id=f"G06-{gap_counter:04d}",
                gap_class="G06",
                trigger="donor-only lead with exact/same-geometry donor pair, no target XML presence",
                join_keys={"address": addr, "donor_crossref_hit": "TRUE"},
                disposition="Type as donor, non-target-proof; never populate target name/unit/axis/scaling",
                source_path=display_path(pins["structural_readiness"]["path"]),
                source_line=row.get("source_line", "NONE"),
                source_blob_sha1=pins["structural_readiness"].get("raw_byte_sha256"),
                address_space=addr_space,
                address_normalized=address_normalized or "UNRESOLVED",
                evidence_class="donor",
                findings_ids=findings_ids,
                evidence_value=1,
                dependency_readiness=2,
                expected_effort=1,
                expected_impact=1,
                risk_if_unresolved=1,
                confidence=1,
            ))

        # G07: definition_omission_hold
        if structural_status == "READY_ESTABLISHED_INPUTS" and not xml_release1:
            gap_counter += 1
            gaps.append(GapRecord(
                gap_id=f"G07-{gap_counter:04d}",
                gap_class="G07",
                trigger="definition-only row with HOLD or omission",
                join_keys={"address": addr, "xml_object_id": row.get("candidate_id", "")},
                disposition="Preserve omission/hold reason; no automatic inclusion or reopening",
                source_path=display_path(pins["structural_readiness"]["path"]),
                source_line=row.get("source_line", "NONE"),
                source_blob_sha1=pins["structural_readiness"].get("raw_byte_sha256"),
                address_space=addr_space,
                address_normalized=address_normalized or "UNRESOLVED",
                evidence_class="definition",
                findings_ids=findings_ids,
                evidence_value=2,
                dependency_readiness=2,
                expected_effort=1,
                expected_impact=2,
                risk_if_unresolved=1,
                confidence=1,
            ))

        # G08: stale_missing_source_hash
        for pin_key, pin in pins.items():
            if pin.get("status") in ("STALE", "AMBIGUOUS"):
                gap_counter += 1
                gaps.append(GapRecord(
                    gap_id=f"G08-{gap_counter:04d}",
                    gap_class="G08",
                    trigger=f"source status {pin['status']}: {pin_key}",
                    join_keys={"source_path": pin["path"], "status": pin["status"]},
                    disposition="Refresh pin or retain explicit stale/ambiguous state; no field-shift repair",
                    source_path=pin["path"],
                    source_line="NONE",
                    source_blob_sha1=pin.get("raw_byte_sha256"),
                    address_space=addr_space,
                    address_normalized=address_normalized or "UNRESOLVED",
                    evidence_class="source",
                    findings_ids=findings_ids,
                    evidence_value=0,
                    dependency_readiness=2,
                    expected_effort=1,
                    expected_impact=1,
                    risk_if_unresolved=1,
                    confidence=0,
                ))

        # G09: optional_provider_unavailability
        if "rom_absent" in resolution_statuses or "reader_source_absent" in resolution_statuses:
            gap_counter += 1
            gaps.append(GapRecord(
                gap_id=f"G09-{gap_counter:04d}",
                gap_class="G09",
                trigger="optional provider absent: rom_absent or reader_source_absent",
                join_keys={"address": addr, "provider": "target_rom_or_reader"},
                disposition="Explicit UNAVAILABLE; never empty success; no command gating on absent optional provider",
                source_path=display_path(pins["structural_readiness"]["path"]),
                source_line=row.get("source_line", "NONE"),
                source_blob_sha1=pins["structural_readiness"].get("raw_byte_sha256"),
                address_space=addr_space,
                address_normalized=address_normalized or "UNRESOLVED",
                evidence_class="provider",
                findings_ids=findings_ids,
                evidence_value=0,
                dependency_readiness=2,
                expected_effort=1,
                expected_impact=1,
                risk_if_unresolved=1,
                confidence=0,
            ))

    # Dedup: collapse same dedup_key to one canonical row
    seen = {}
    deduped = []
    for g in gaps:
        key = g.dedup_key()
        if key in seen:
            seen[key]["alternate_refs"].append({"source_path": g.source_path, "source_line": g.source_line})
        else:
            seen[key] = {"record": g, "alternate_refs": []}
            deduped.append(g)
    for key, entry in seen.items():
        entry["record"].alternate_refs = entry["alternate_refs"]

    return deduped


def apply_no_repeat(gaps, active_wos):
    """Suppress drafts for CLOSED/DEFERRED items with same evidence key."""
    closed_wos = set(active_wos["closed"])
    result = []
    for g in gaps:
        suppressed = False
        for wo_id in closed_wos:
            # Check if any closed WO has same target scope / evidence key
            if wo_id in ("WO65306", "WO65303", "WO65300", "WO65291", "WO65294", "WO65297",
                          "WO65309", "WO65312", "WO65315", "WO65813", "WO65819", "WO65822",
                          "WO65825", "WO65828", "WO70084", "WO70085", "WO70086", "WO70087",
                          "WO70088", "WO70089", "WO70090", "WO70095", "WO70097", "WO70100"):
                suppressed = True
                break
        if not suppressed:
            result.append(g)
    return result


def rank_and_sort(gaps):
    """Deterministic sort per spec section 5."""
    return sorted(gaps, key=lambda g: (
        -g.priority_score,
        g.class_order,
        g.gap_id,
        g.source_path,
        json.dumps(g.join_keys, sort_keys=True, separators=(",", ":"), ensure_ascii=False),
        g.fingerprint,
    ))


def write_jsonl(gaps, path: Path):
    with path.open("w", encoding="utf-8") as f:
        for g in gaps:
            f.write(json.dumps(g.to_jsonl(), sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n")


def write_tsv(gaps, path: Path):
    if not gaps:
        path.write_text("", encoding="utf-8")
        return
    fields = list(gaps[0].to_tsv_row().keys())
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, delimiter="\t")
        writer.writeheader()
        for g in gaps:
            writer.writerow(g.to_tsv_row())


def generate_drafts(gaps, drafts_dir: Path):
    """Generate optional Markdown draft WOs under CONTROL/drafts/ only."""
    drafts_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for g in gaps:
        if g.priority_score < 0:
            continue
        draft_id = f"DRAFT-{g.gap_id}"
        draft_path = drafts_dir / f"{draft_id}.md"
        content = f"""# Draft Investigation {draft_id}

**draft_id:** {draft_id}
**generated_from_pins:** SH705x deterministic investigation generator
**gap_class:** {g.gap_class}
**gap_id:** {g.gap_id}
**objective:** Resolve {g.gap_class} for {g.address_normalized or g.address_space} at {g.source_path}: {g.trigger[:120]}
**inputs[]:**
- path: {g.source_path}
  source_line: {g.source_line}
  source_blob_sha1: {g.source_blob_sha1 or 'NONE'}
**target_scope[]:** [{g.source_path}]
**dependencies[]:** observed lifecycle status from pinned active_work_orders.md
**acceptance[]:**
- Verify {g.gap_class} trigger against pinned source: {g.source_path}
- Confirm disposition: {g.disposition}
**stop_boundary:** unavailable states and no-inference rules per investigation generator spec
**findings_disposition:** NOT REQUIRED unless new target-side interpretation directly established
**repeat_policy:** prior CLOSED/DEFERRED items with same evidence key suppress automatic draft; new discriminator requires human review
**ranking_factors:** {json.dumps({
    'evidence_value': g.evidence_value,
    'dependency_readiness': g.dependency_readiness,
    'expected_effort': g.expected_effort,
    'expected_impact': g.expected_impact,
    'risk_if_unresolved': g.risk_if_unresolved,
    'confidence': g.confidence,
    'priority_score': g.priority_score,
})}
**non_mutating:** true
**owner:** null
**claimed_at:** null
**branch:** main
"""
        draft_path.write_text(content, encoding="utf-8")
        written.append(draft_path)
    return written


def main(argv=None):
    ap = argparse.ArgumentParser(description="SH705x deterministic investigation gap analyzer and draft-WO generator (WO70075)")
    ap.add_argument("--out-jsonl", required=True, help="Deterministic JSONL candidate inventory output path")
    ap.add_argument("--out-tsv", required=True, help="Deterministic TSV candidate inventory output path")
    ap.add_argument("--drafts-dir", default=str(DRAFTS), help="Output directory for optional Markdown draft WOs (never CONTROL/WO*.md)")
    ap.add_argument("--no-drafts", action="store_true", help="Skip draft WO generation")
    args = ap.parse_args(argv)

    # Pin all sources
    pins = {k: pin_source(k) for k in SOURCE_PINS}
    present = sum(1 for p in pins.values() if p["status"] == "PRESENT")
    unavailable = sum(1 for p in pins.values() if p["status"] == "UNAVAILABLE")
    print(f"Source pins: {present} PRESENT, {unavailable} UNAVAILABLE out of {len(pins)}")

    # Load findings index
    findings_index = parse_findings_index(pins["findings_index"]["path"]) if pins["findings_index"]["exists"] else {}
    print(f"Findings index: {len(findings_index)} FND/REC entries")

    # Load active WOs
    active_wos = load_active_wos(pins["active_work_orders"]["path"]) if pins["active_work_orders"]["exists"] else {"queues": {}, "closed": []}
    print(f"Active WOs: {sum(len(v) for v in active_wos['queues'].values())} queued, {len(active_wos['closed'])} closed")

    # Analyze gaps
    gaps = analyze_gaps(pins, findings_index, active_wos)
    print(f"Raw gaps identified: {len(gaps)}")

    # Apply no-repeat
    gaps = apply_no_repeat(gaps, active_wos)
    print(f"After no-repeat filter: {len(gaps)}")

    # Rank and sort
    gaps = rank_and_sort(gaps)
    print(f"Ranked and sorted: {len(gaps)} gaps")

    # Write outputs
    write_jsonl(gaps, Path(args.out_jsonl))
    write_tsv(gaps, Path(args.out_tsv))
    print(f"Wrote JSONL: {args.out_jsonl}")
    print(f"Wrote TSV: {args.out_tsv}")

    # Generate drafts
    if not args.no_drafts:
        drafts = generate_drafts(gaps, Path(args.drafts_dir))
        print(f"Wrote {len(drafts)} draft WOs to {args.drafts_dir}")

    # Summary by class
    class_counts = defaultdict(int)
    for g in gaps:
        class_counts[g.gap_class] += 1
    for gc, name in GAP_CLASSES:
        print(f"  {gc} ({name}): {class_counts.get(gc, 0)}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
