#!/usr/bin/env python3
"""Reconcile named donor-cohort aggregates against the published VERSA TSV."""
from __future__ import annotations
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

CATEGORIES = ("exact_table_and_axes", "exact_table_incomplete_axes", "geometry_or_representation_conflict", "no_match")

def read_tsv(path: Path):
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))

def truthy_count(rows, field):
    return sum(str(row.get(field, "")).strip().lower() in {"true", "1", "yes"} for row in rows)

def rebuild_cohorts(source, rows):
    ranks = {item["donor_decoded_sha256"]: item for item in source.get("donor_ranking", [])}
    identities = sorted(set(ranks) | {r.get("donor_decoded_sha256", "") for r in rows if r.get("donor_decoded_sha256")})
    result = []
    for cohort in source.get("cohort_evaluation", {}).get("cohorts", []):
        members, target_union = [], set()
        for original in cohort.get("members", []):
            prefix = str(original.get("decoded_sha256", "")).lower()
            matches = [sha for sha in identities if sha.lower().startswith(prefix)]
            if len(matches) != 1:
                raise ValueError(f"Donor prefix {prefix!r} resolves to {len(matches)} identities")
            sha = matches[0]
            rank = ranks.get(sha)
            if rank is None:
                raise ValueError(f"Donor identity {sha} is absent from the donor leaderboard")
            donor_rows = [r for r in rows if r.get("donor_decoded_sha256") == sha]
            counts = Counter(r.get("match_category", "") for r in donor_rows)
            targets = {r.get("target_address_hex", "") for r in donor_rows if r.get("target_address_hex")}
            target_union.update(targets)
            shapes = truthy_count(donor_rows, "code_shape_match")
            checks = (
                counts["exact_table_and_axes"] == int(rank.get("exact_table_and_axes_count", 0)),
                counts["exact_table_incomplete_axes"] == int(rank.get("exact_table_incomplete_axes_count", 0)),
                counts["geometry_or_representation_conflict"] == int(rank.get("geometry_or_representation_conflict_count", 0)),
                shapes == int(rank.get("code_shape_match_count", 0)),
                len(targets) == int(rank.get("distinct_unmapped_targets_covered", 0)),
            )
            if not all(checks):
                raise ValueError(f"Donor leaderboard mismatch for {sha}")
            members.append({
                "decoded_sha256": sha, "decoded_sha256_prefix": sha[:16],
                "fid": rank.get("donor_fid") or original.get("fid", ""),
                "cpu": rank.get("donor_cpu") or original.get("cpu", ""),
                "part_number": rank.get("donor_part_number") or original.get("part_number", ""),
                "application": rank.get("donor_application") or original.get("application", ""),
                "row_count": len(donor_rows),
                **{category: counts[category] for category in CATEGORIES},
                "code_shape_match_count": shapes,
                "distinct_unmapped_targets": len(targets),
                "source_donor_ranking_reconciled": True,
            })
        aggregate = {category: sum(member[category] for member in members) for category in CATEGORIES}
        aggregate.update({
            "row_count": sum(member["row_count"] for member in members),
            "code_shape_match_count": sum(member["code_shape_match_count"] for member in members),
            "distinct_unmapped_targets": len(target_union),
            "member_count": len(members),
        })
        result.append({
            "cohort": cohort.get("cohort", ""), "note": cohort.get("note", ""),
            "priority": cohort.get("priority", ""), "members": members,
            "aggregate": aggregate,
            "status": "RECONCILED_FROM_ROW_LEVEL_TSV" if members else "NO_MEMBER_IN_PROFILED_DONOR_SET",
        })
    return result

def build_corrected_json(source, rows, source_json_blob, source_tsv_blob):
    totals = Counter(row.get("match_category", "") for row in rows)
    for category in CATEGORIES:
        if totals[category] != int(source.get("match_category_counts", {}).get(category, -1)):
            raise ValueError(f"Global category mismatch for {category}")
    ranks = {item["donor_decoded_sha256"]: item for item in source.get("donor_ranking", [])}
    if len(rows) != int(source.get("target_rows_in_tsv", -1)):
        raise ValueError("TSV row denominator mismatch")
    if len(ranks) != int(source.get("profiled_donors", -1)):
        raise ValueError("Profiled donor identity denominator mismatch")
    result = dict(source)
    result["cohort_evaluation"] = {
        **source.get("cohort_evaluation", {}),
        "description": "Per-cohort aggregates recomputed from exact decoded donor SHA identities in the published row-level TSV and donor ranking. Multi-member distinct-target totals are set unions, not sums.",
        "cohorts": rebuild_cohorts(source, rows),
    }
    result["qa_reconciliation"] = {
        "schema": "profiled-donor-versa-qa-reconciliation-v1",
        "generated": "2026-12-03",
        "source_json_git_blob_sha1": source_json_blob,
        "source_tsv_git_blob_sha1": source_tsv_blob,
        "source_rows": len(rows),
        "profiled_donor_identities": len(ranks),
        "top_level_categories_reconciled": True,
        "donor_leaderboard_member_counts_reconciled": True,
        "named_cohort_aggregates_rebuilt": True,
        "shared_axes_only": {
            "row_level_records": "NOT_AVAILABLE_IN_PUBLISHED_INPUTS",
            "status": "PENDING_ORIGINAL_COMPARE_PROFILE_RECORDS",
            "reason": "Published source rows contain target-level shared_axis_count_for_target values but not donor-specific axis identities.",
            "expected_source_root": r"E:\Nissan Consult\_staging_profiles",
        },
        "overall_status": "PARTIAL_QA_CORRECTION",
    }
    return result

def render_markdown(corrected):
    qa = corrected["qa_reconciliation"]
    cohorts = corrected["cohort_evaluation"]["cohorts"]
    lines = [
        "# Profiled donor vs VERSA — named-cohort QA correction v1", "",
        "**Generated:** 2026-12-03  ",
        "**Disposition:** named-cohort aggregation PASS; shared_axes_only row-level reconstruction remains pending original compare/profile records.", "",
        "## Inputs and reconciliation", "",
        "- Source JSON Git blob: " + qa["source_json_git_blob_sha1"] + ".",
        "- Source TSV Git blob: " + qa["source_tsv_git_blob_sha1"] + ".",
        "- TSV rows: " + str(qa["source_rows"]) + "; profiled donor identities in donor ranking: " + str(qa["profiled_donor_identities"]) + ".",
        "- Global category totals and donor leaderboard member counts reconcile.", "",
        "## Corrected named-cohort aggregates", "",
        "| Cohort | Donors | Rows | Exact + axes | Incomplete axes | Geometry conflict | Code-shape rows | Distinct targets |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for c in cohorts:
        a = c["aggregate"]
        lines.append("| " + c["cohort"] + " | " + str(a["member_count"]) + " | " + str(a["row_count"]) + " | " +
                     str(a["exact_table_and_axes"]) + " | " + str(a["exact_table_incomplete_axes"]) + " | " +
                     str(a["geometry_or_representation_conflict"]) + " | " + str(a["code_shape_match_count"]) + " | " +
                     str(a["distinct_unmapped_targets"]) + " |")
    lines += ["", "## Remaining shared_axes_only defect", "",
        "The published shared_axis_count_for_target is a target-level aggregate. It does not identify which donor ROM, donor axis or target axis formed each axis-only relationship.", "",
        "No donor-specific axis-only rows have been fabricated. Reconstruction requires the original per-donor compare/profile outputs under E:\\Nissan Consult\\_staging_profiles.", "",
        "## Scope boundary", "", "No ROM scan, donor profiling, A2L parsing, calibration-semantic promotion or XML change was performed.", ""]
    return "\n".join(lines)

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input-json", type=Path, default=Path("EVIDENCE/NISSAN_ROM_FAMILY_INDEX/PROFILED_DONOR_VERSA_MATCHES_2026-12-02.json"))
    ap.add_argument("--input-tsv", type=Path, default=Path("EVIDENCE/NISSAN_ROM_FAMILY_INDEX/PROFILED_DONOR_VERSA_MATCHES_2026-12-02.tsv"))
    ap.add_argument("--source-json-blob", required=True)
    ap.add_argument("--source-tsv-blob", required=True)
    ap.add_argument("--output-json", type=Path, default=Path("EVIDENCE/NISSAN_ROM_FAMILY_INDEX/PROFILED_DONOR_VERSA_MATCHES_2026-12-03_QA_V1.json"))
    ap.add_argument("--output-md", type=Path, default=Path("EVIDENCE/NISSAN_ROM_FAMILY_INDEX/PROFILED_DONOR_VERSA_MATCHES_2026-12-03_QA_V1.md"))
    args = ap.parse_args()
    source = json.loads(args.input_json.read_text(encoding="utf-8"))
    rows = read_tsv(args.input_tsv)
    corrected = build_corrected_json(source, rows, args.source_json_blob, args.source_tsv_blob)
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(corrected, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    args.output_md.parent.mkdir(parents=True, exist_ok=True)
    args.output_md.write_text(render_markdown(corrected), encoding="utf-8")
    print(json.dumps({"status": corrected["qa_reconciliation"]["overall_status"], "rows": len(rows)}, indent=2))

if __name__ == "__main__":
    main()
