#!/usr/bin/env python3
"""WO70107 — build the bounded trace cohort from the 112 findings-anchored +
reader-referenced structural candidates (WO70106).

Read-only: joins published sources only. No ROM scan, no promotion. Emits one row
per cohort candidate with the discriminator PC to start from and the source
evidence attached. Deterministic, byte-stable on repeated runs.
"""
from __future__ import annotations
import csv, json, hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEM = ROOT / "EVIDENCE/EL19A_CALIBRATION_COVERAGE/semantic_evidence_join_v1.tsv"
REG_ABSENT = ROOT / "EVIDENCE/EL19A_CALIBRATION_COVERAGE/register_absent_reconciliation_v1.tsv"
SCALAR = ROOT / "EVIDENCE/EL19A_SCALAR_ARRAY_COMPLETION/scalar_candidate_reconciliation_v1.tsv"
OUT_DIR = ROOT / "EVIDENCE/EL19A_TRACE_COHORT"
OUT_TSV = OUT_DIR / "trace_cohort_v1.tsv"
OUT_JSON = OUT_DIR / "trace_cohort_summary_v1.json"

COHORT_CLASSES = {"FINDINGS_ANCHORED", "READER_REFERENCED"}


def load_tsv(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def to_int(s):
    s = (s or "").strip()
    if not s:
        return None
    try:
        return int(s, 0) if s.lower().startswith("0x") else int(s)
    except ValueError:
        return None


def main():
    sem = load_tsv(SEM)
    absent = {r["object_key"]: r for r in load_tsv(REG_ABSENT)}
    # scalar keyed by normalized address
    scalar_by_addr = {}
    for r in load_tsv(SCALAR):
        a = to_int(r.get("address", ""))
        if a is not None:
            scalar_by_addr.setdefault(a, r)

    cohort = [r for r in sem if r["semantic_evidence_class"] in COHORT_CLASSES]
    cohort.sort(key=lambda r: to_int(r["address_hex"]) or 0)

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    header = [
        "address_hex", "byte_length", "semantic_evidence_class",
        "findings_records", "domain_class", "domain_definition_status",
        "domain_evidence_grade", "evidence_flags", "scalar_classification",
        "scalar_candidate_id",
        "scalar_provider_element_type", "scalar_provider_width_bytes",
        "scalar_domain_class", "scalar_prior_crosswalk_disposition",
        "scalar_a2l_alignment_rows", "scalar_finding_refs",
        "register_absent_disposition_class", "register_absent_reason_code",
        "ref_pcs", "deref_pcs", "load_form", "deref_hint",
        "donor_crosswalk_rows", "donor_rank_tiers", "a2l_alignment_rows",
        "variant_relationship_ids", "indirect_access_rows",
        "next_discriminator", "unresolved_boundary",
        "trace_status", "trace_evidence_ref",
    ]
    rows_out = []
    for r in cohort:
        addr = to_int(r["address_hex"]) or 0
        sc = scalar_by_addr.get(addr, {})
        ra = absent.get(r["object_key"], {})
        rows_out.append({
            "address_hex": r["address_hex"],
            "byte_length": r["byte_length"],
            "semantic_evidence_class": r["semantic_evidence_class"],
            "findings_records": r["findings_records"],
            "domain_class": r["domain_class"],
            "domain_definition_status": r["domain_definition_status"],
            "domain_evidence_grade": r["domain_evidence_grade"],
            "evidence_flags": r["evidence_flags"],
            "scalar_classification": r["scalar_classification"],
            "scalar_candidate_id": sc.get("candidate_id", ""),
            "scalar_provider_element_type": sc.get("provider_element_type", ""),
            "scalar_provider_width_bytes": sc.get("provider_width_bytes", ""),
            "scalar_domain_class": sc.get("domain_class", ""),
            "scalar_prior_crosswalk_disposition": sc.get("prior_crosswalk_disposition", ""),
            "scalar_a2l_alignment_rows": sc.get("A2L_alignment_rows", ""),
            "scalar_finding_refs": sc.get("finding_refs", ""),
            "register_absent_disposition_class": ra.get("disposition_class", ""),
            "register_absent_reason_code": ra.get("reason_code", ""),
            "ref_pcs": r["reader_ref_pcs"],
            "deref_pcs": r["reader_deref_pcs"],
            "load_form": r["load_form"],
            "deref_hint": r["deref_hint"],
            "donor_crosswalk_rows": r["donor_crosswalk_rows"],
            "donor_rank_tiers": r["donor_rank_tiers"],
            "a2l_alignment_rows": r["a2l_alignment_rows"],
            "variant_relationship_ids": r["variant_relationship_ids"],
            "indirect_access_rows": r["indirect_access_rows"],
            "next_discriminator": r["next_discriminator"],
            "unresolved_boundary": r["unresolved_boundary"],
            "trace_status": "NOT_STARTED",
            "trace_evidence_ref": "",
        })

    with OUT_TSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header, delimiter="\t")
        w.writeheader()
        for row in rows_out:
            w.writerow(row)

    from collections import Counter
    disc = Counter(r["next_discriminator"].split("@")[0] for r in rows_out)
    findings_count = sum(1 for r in rows_out if r["semantic_evidence_class"] == "FINDINGS_ANCHORED")
    reader_count = sum(1 for r in rows_out if r["semantic_evidence_class"] == "READER_REFERENCED")
    summary = {
        "cohort_size": len(rows_out),
        "findings_anchored": findings_count,
        "reader_referenced": reader_count,
        "discriminator_counts": dict(disc),
        "addresses_with_deref_pc": sum(1 for r in rows_out if r["deref_pcs"].strip()),
        "addresses_without_deref_pc": sum(1 for r in rows_out if not r["deref_pcs"].strip()),
        "findings_records_distinct": len(set(
            fr for r in rows_out for fr in (r["findings_records"] or "").split(";") if fr.strip()
        )),
        "trace_status_counts": {"NOT_STARTED": len(rows_out)},
        "sources": {
            "semantic_join": str(SEM.relative_to(ROOT)),
            "register_absent": str(REG_ABSENT.relative_to(ROOT)),
            "scalar_reconciliation": str(SCALAR.relative_to(ROOT)),
        },
        "rules": {
            "no_promotion": True,
            "target_evidence_required": True,
            "donor_never_target_proof": True,
        },
    }
    OUT_JSON.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {OUT_TSV} ({len(rows_out)} rows)")
    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
