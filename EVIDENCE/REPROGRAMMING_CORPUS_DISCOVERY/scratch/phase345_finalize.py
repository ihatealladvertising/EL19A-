#!/usr/bin/env python3
"""WO90288 Phase 3-5 finalize: append phase345 section to repro_manifest.json.

Preserves all existing (Phase 1/2) manifest content. Records input
verification, script versions/invocations/timestamps, and every output's
path, bytes, SHA-256, row count and schema (read from the file itself).
Idempotent: replaces the existing phase345 key if present.
"""
import csv
import gzip
import hashlib
import io
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(r"E:\Nissan Consult\ReproProgramming")
OUT = ROOT / "EVIDENCE" / "REPROGRAMMING_CORPUS_DISCOVERY"
SCRATCH = OUT / "scratch"
MANIFEST = OUT / "repro_manifest.json"

OUTPUT_FILES = [
    ("repro_cf48d_full_corpus_hits.tsv.gz", "hit_rows"),
    ("repro_cf48d_identifier_relationships.tsv", "rows"),
    ("repro_dat_candidate_register.tsv", "rows"),
    ("repro_dat_candidate_provenance.tsv", "rows"),
    ("repro_dat_candidate_decode_results.tsv", "rows"),
    ("repro_existing_rom_matches.tsv", "rows"),
    ("repro_existing_evidence_binary_inventory.tsv", "rows"),
    ("repro_sh7058_donor_candidates.tsv", "rows"),
    ("repro_cf48d_candidates.tsv", "rows"),
    ("repro_unresolved_references.tsv", "rows"),
    ("repro_investigation_report.md", "report"),
]


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def schema_and_rows(p: Path, kind: str):
    if kind == "report":
        text = p.read_text(encoding="utf-8", errors="replace")
        return [], text.count("\n") + 1
    if p.suffix == ".gz":
        with gzip.open(p, "rt", encoding="utf-8", newline="") as f:
            header = f.readline().rstrip("\r\n")
            rows = sum(1 for _ in f)
        return header.split("\t"), rows
    with open(p, encoding="utf-8", errors="replace", newline="") as f:
        r = csv.reader(f, delimiter="\t")
        header = next(r)
        rows = sum(1 for _ in r)
    return header, rows


def main() -> int:
    s1 = json.load(open(SCRATCH / "phase345_token_counts.json", encoding="utf-8"))
    s2 = json.load(open(SCRATCH / "phase345_summary.json", encoding="utf-8"))
    manifest = json.load(open(MANIFEST, encoding="utf-8"))
    base_commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    base_short = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()

    def script_entry(rel, version, invocation, started, finished):
        p = ROOT / rel
        return {"path": rel, "version": version, "sha256": sha256_file(p) if p.exists() else "",
                "invocation": invocation, "started_utc": started, "finished_utc": finished}

    now = datetime.now(timezone.utc).isoformat()
    scripts = [
        script_entry("EVIDENCE/REPROGRAMMING_CORPUS_DISCOVERY/scratch/phase345_fullcorpus_search.py",
                     s1.get("script_version", ""), s1.get("invocation", ""), s1.get("started_utc", ""), s1.get("finished_utc", "")),
        script_entry("EVIDENCE/REPROGRAMMING_CORPUS_DISCOVERY/scratch/phase345_resolve.py",
                     s2.get("script_version", ""), s2.get("invocation", ""), s2.get("started_utc", ""), s2.get("finished_utc", "")),
        script_entry("EVIDENCE/REPROGRAMMING_CORPUS_DISCOVERY/scratch/phase345_finalize.py", "1.0.0",
                     "python EVIDENCE/REPROGRAMMING_CORPUS_DISCOVERY/scratch/phase345_finalize.py", now, now),
        script_entry("EVIDENCE/REPROGRAMMING_CORPUS_DISCOVERY/scratch/phase345_verify.py", "1.0.1",
                     "python EVIDENCE/REPROGRAMMING_CORPUS_DISCOVERY/scratch/phase345_verify.py", now, now),
    ]

    def input_entry(rel):
        p = ROOT / rel
        return {"path": rel, "exists": p.exists(),
                "bytes": p.stat().st_size if p.exists() else None,
                "sha256": sha256_file(p) if p.exists() and p.is_file() else ""}

    inputs = [
        input_entry("EVIDENCE/REPROGRAMMING_CORPUS_DISCOVERY/repro_metadata_records.tsv.gz"),
        input_entry("EVIDENCE/REPROGRAMMING_CORPUS_DISCOVERY/repro_readable_source_register.tsv"),
        input_entry("EVIDENCE/REPROGRAMMING_CORPUS_DISCOVERY/repro_file_inventory.tsv"),
        input_entry("CF48D_SEARCH_ANCHORS.tsv"),
        input_entry("EVIDENCE/CF48D.bin"),
        input_entry("EVIDENCE/CF48D.xml"),
        input_entry("tools/sh705x_rom_loader.py"),
        input_entry("tools/nissan_sh705x_workbench.py"),
        input_entry("EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_scan_sources.tsv"),
        input_entry("EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_image_index.tsv"),
        input_entry("EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_master_rom_code_index.tsv"),
        input_entry("EVIDENCE/NISSAN_ROM_FAMILY_INDEX/SH7058_BIN_ROM_INVENTORY_2026-12-02.tsv"),
        input_entry("EVIDENCE/NISSAN_ROM_FAMILY_INDEX/SH7058_DAT_ARCHIVE_INVENTORY_2026-12-02.tsv"),
        input_entry("EVIDENCE/NISSAN_ROM_FAMILY_INDEX/DAT_COPY_BUNDLE_REPROCESSING_2026-12-14.tsv"),
        input_entry("EVIDENCE/NISSAN_ROM_FAMILY_INDEX/SH7058_ECU_IDENTIFIER_CANDIDATES_2026-12-02.tsv"),
        input_entry("EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_identifier_links.tsv"),
    ]

    outputs = []
    for fname, kind in OUTPUT_FILES:
        p = OUT / fname
        fields, rows = schema_and_rows(p, kind)
        outputs.append({
            "path": "EVIDENCE/REPROGRAMMING_CORPUS_DISCOVERY/" + fname,
            "bytes": p.stat().st_size,
            "sha256": sha256_file(p),
            "records_or_rows_excluding_header_or_lines_for_report": rows,
            "schema_fields": fields,
        })

    tc = s1.get("token_counts", {})
    def tok(d, name):
        c = d.get(name.upper(), {})
        return {"hit_rows": c.get("hit_rows", 0), "records": c.get("records", 0),
                "sources": c.get("sources", 0), "exact_value_rows": c.get("exact_value_rows", 0),
                "token_boundary_rows": c.get("token_boundary_rows", 0), "substring_rows": c.get("substring_rows", 0)}

    phase345 = {
        "wo_id": "WO90288",
        "phase": "3-5",
        "status": "OPEN",
        "started_utc": s1.get("started_utc", ""),
        "finished_utc": now,
        "base_commit_before_phase345_publication": base_commit,
        "base_commit_short": base_short,
        "phase1_phase2_repeated": False,
        "corpus_verification": {
            "path": "EVIDENCE/REPROGRAMMING_CORPUS_DISCOVERY/repro_metadata_records.tsv.gz",
            "sha256_expected_from_phase2_manifest": s1.get("corpus_sha256_expected"),
            "sha256_actual": s1.get("corpus_sha256"),
            "sha256_match": s1.get("corpus_sha256_match"),
            "compressed_bytes": s1.get("corpus_compressed_bytes"),
            "uncompressed_bytes_including_header": s1.get("corpus_uncompressed_bytes_incl_header"),
            "records_searched": s1.get("total_records_searched"),
            "records_expected": s1.get("expected_records"),
            "records_match": s1.get("records_match"),
            "header": s1.get("corpus_header"),
        },
        "inputs": inputs,
        "scripts": scripts,
        "reference_identity": s2.get("reference", {}),
        "search_results": {
            "total_records_searched": s1.get("total_records_searched"),
            "total_hit_rows": s1.get("total_hit_rows"),
            "records_with_any_specific_token": s1.get("records_with_any_specific_token"),
            "records_with_identity_or_derived_token": s1.get("records_with_identity_or_derived_token"),
            "identity_sources": s1.get("identity_sources"),
            "records_with_generic_exact_token": s1.get("records_with_generic_exact_token"),
            "parse_fallback_records": s1.get("parse_failures_on_prefiltered_lines"),
            "primary_tokens": {t: tok(tc, t) for t in ["CF48D", "1CF48D", "6GIZ7N4", "CF40A"]},
            "derived_fid_token": {"6ZV5UN11": tok(tc, "6ZV5UN11")},
            "all_tokens": {k: {"display": v.get("token_display"), "search_tier": v.get("search_tier"),
                               "hit_rows": v.get("hit_rows"), "records": v.get("records"),
                               "sources": v.get("sources"), "exact_value_rows": v.get("exact_value_rows"),
                               "token_boundary_rows": v.get("token_boundary_rows"), "substring_rows": v.get("substring_rows")}
                           for k, v in tc.items()},
        },
        "dat_results": {
            "dat_candidates_identified": s2.get("dat_candidates_total"),
            "dat_candidates_resolved_on_filesystem": s2.get("dat_candidates_resolved_on_filesystem"),
            "dat_candidates_decode_justified": s2.get("dat_candidates_decode_justified"),
            "dat_decoded": s2.get("dat_decoded"),
            "exact_cf48d_binary_matches_via_dat": s2.get("dat_exact_matches"),
            "dispositions": s2.get("dat_dispositions"),
            "justification_flags": s2.get("dat_flags"),
            "note": "Resolver v1.0.0 loose co-occurrence decodes (11 donor DATs, all non-CF48D) were superseded by v1.0.1/v1.0.2 strict justification; see report section 4.",
        },
        "existing_evidence_results": {
            "existing_rom_match_rows": s2.get("existing_rom_match_rows"),
            "match_classes": s2.get("existing_rom_match_classes"),
            "evidence_binary_inventory_rows": s2.get("evidence_binary_inventory_rows"),
            "evidence_binary_classes": s2.get("evidence_binary_classes"),
            "evidence_bin_files_scanned": s2.get("evidence_bin_files_scanned"),
            "bin_scan_matches_non_reference": s2.get("bin_scan_matches_non_reference"),
            "sh7058_donor_decoded_images_including_reference": s2.get("sh7058_donor_decoded_images"),
            "sh7058_donor_decoded_images_excluding_reference": s2.get("sh7058_donor_excluding_reference"),
            "strong_firmware_relationships_non_reference": 0,
            "application_only_or_structural_leads": "IDXIMG-001/002 (6GIZ7N4 case-id token collision) + 129 SH7058 donor images (cpu/size only)",
            "m4r_ems3110_quarantine": "M4R/EMS3110 artifacts inventoried in repro_existing_evidence_binary_inventory.tsv and excluded from SH7058 donors; no equivalence claimed",
        },
        "candidate_results": {
            "cf48d_candidate_rows": s2.get("cf48d_candidate_rows"),
            "xmldef_groups": s2.get("xmldef_groups"),
            "most_promising_candidate": "REF-001 EVIDENCE/CF48D.bin (pinned reference; no non-reference CF48D firmware candidate found)",
        },
        "unresolved_results": {
            "unresolved_rows": s2.get("unresolved_rows"),
            "types": s2.get("unresolved_types"),
        },
        "outputs": outputs,
        "publication": {
            "commit_message": "WO90288: add full-corpus CF48D metadata and DAT provenance results",
            "commit_sha": "recorded in final response (manifest cannot contain its own commit SHA)",
            "files_committed": [o["path"] for o in outputs] + [
                "EVIDENCE/REPROGRAMMING_CORPUS_DISCOVERY/repro_manifest.json",
                "EVIDENCE/REPROGRAMMING_CORPUS_DISCOVERY/scratch/phase345_fullcorpus_search.py",
                "EVIDENCE/REPROGRAMMING_CORPUS_DISCOVERY/scratch/phase345_resolve.py",
                "EVIDENCE/REPROGRAMMING_CORPUS_DISCOVERY/scratch/phase345_finalize.py",
                "EVIDENCE/REPROGRAMMING_CORPUS_DISCOVERY/scratch/phase345_verify.py",
            ],
            "full_corpus_committed": False,
            "dat_collection_committed": False,
            "wo90288_status_after_publication": "OPEN",
        },
    }
    manifest["phase345"] = phase345
    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, indent=1, ensure_ascii=False)
        f.write("\n")
    print("manifest updated:", MANIFEST)
    print("manifest sha256:", sha256_file(MANIFEST), "bytes:", MANIFEST.stat().st_size)
    print("phase345 keys:", list(phase345.keys()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
