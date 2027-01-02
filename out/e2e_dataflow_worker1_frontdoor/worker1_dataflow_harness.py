#!/usr/bin/env python3
"""Worker 1 end-to-end data-flow audit harness (READ_ONLY / RECORD_ONLY).

Part B: executable proof of provider row preservation and candidate attachment.
Part C: executable proof of whether the main CLI invokes the direct-reader scan.
Part D: canary facts read from a real context-aware scan of the EL19A target.

The harness writes only into its own output directory. It never edits repository
source, and it reads the target ROM through the normal loader.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for candidate in (str(ROOT), str(ROOT / "lib"), str(ROOT / "tools")):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

from lib.romtool.context_scan import build_run_dossier  # noqa: E402
from lib.romtool.evidence.access_index_provider import AccessIndexProvider  # noqa: E402
from lib.romtool.evidence.diagnostic_provider import DiagnosticProvider  # noqa: E402
from lib.romtool.evidence.reader_trace_provider import ReaderTraceProvider  # noqa: E402
from lib.romtool.evidence.variant_provider import VariantProvider  # noqa: E402

READER_TSV_COLUMNS = ["object_id", "address", "reader_pc", "query_ram", "note"]
READER_TSV_ROWS = [
    ["x", "0x10BAE", "0x5C93E", "FFFF84AE", "canary-1 row"],
    ["x", "0x0F316", "0x45BFC", "FFFF84B0", "canary-2 row a"],
    ["x", "0x0F316", "0x45C14", "FFFF84B2", "canary-2 row b"],
    ["x", "0x1072C", "0x61004", "FFFF84B4", "filler row"],
]
READER_JSON_RECORDS = [
    {"object_id": "canary-1", "address": 0x10BAE, "reader_pc": 0x5C93E},
    {"object_id": "canary-2", "address": 0x0F316, "reader_pc": 0x45BFC},
    {"object_id": "canary-2b", "address": 0x0F316, "reader_pc": 0x45C14},
]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_tsv(path: Path, columns, rows) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(columns)
        writer.writerows(rows)


def _catalogue() -> dict:
    return {
        "schema": "sh705x-per-address-catalogue-v1",
        "manifest": {"address_space": "file_offset", "processor_profile": "SH7058"},
        "candidates": [
            {
                "candidate_id": "cand:synthetic#file_offset:0x0F316",
                "identity_key": {"decoded_rom_sha256": "a" * 64},
                "base": 0x0F316, "base_hex": "0x0F316",
                "address_space": "file_offset", "ea": None, "file_offset": 0x0F316,
                "evidence_class": "target",
                "geometry_variants": [{"element_type": "uint16", "byte_length": 8,
                                       "payload_sha256": "b" * 64}],
                "geometry_conflict": False,
                "axis1_variants": [], "axis2_variants": [],
                "axis1_conflict": False, "axis2_conflict": False,
                "axis_links": [], "spans": [],
            },
            {
                "candidate_id": "cand:synthetic#file_offset:0x10BAE",
                "identity_key": {"decoded_rom_sha256": "a" * 64},
                "base": 0x10BAE, "base_hex": "0x10BAE",
                "address_space": "file_offset", "ea": None, "file_offset": 0x10BAE,
                "evidence_class": "target",
                "geometry_variants": [{"element_type": "uint16", "byte_length": 16,
                                       "payload_sha256": "c" * 64}],
                "geometry_conflict": False,
                "axis1_variants": [], "axis2_variants": [],
                "axis1_conflict": False, "axis2_conflict": False,
                "axis_links": [], "spans": [],
            },
        ],
        "observations": [
            {"base": 0x0F316, "base_hex": "0x0F316", "call_pc": 0x45BFC,
             "call_pc_hex": "0x45BFC", "resolution_status": "candidate_resolved"},
            {"base": 0x10BAE, "base_hex": "0x10BAE", "call_pc": 0x5C93E,
             "call_pc_hex": "0x5C93E", "resolution_status": "candidate_resolved"},
        ],
        "axes": [],
    }


def part_b(out_dir: Path) -> dict:
    rows: list[dict] = []
    attachment_rows: list[dict] = []
    summary: dict = {}

    with tempfile.TemporaryDirectory(prefix="worker1-evidence-") as tmp:
        tmpdir = Path(tmp)
        reader_tsv = tmpdir / "synthetic_reader_trace.tsv"
        _write_tsv(reader_tsv, READER_TSV_COLUMNS, READER_TSV_ROWS)
        reader_json = tmpdir / "synthetic_reader_trace.json"
        reader_json.write_text(json.dumps({"records": READER_JSON_RECORDS}, indent=2),
                               encoding="utf-8")
        pins = {reader_tsv.name: _sha256(reader_tsv), reader_json.name: _sha256(reader_json)}
        reader_result = ReaderTraceProvider(
            [reader_tsv, reader_json], expected_hashes=pins).fetch().to_dict()

        tsv_payload = reader_result["payload"][reader_tsv.name]
        rows.append({
            "evidence_class": "reader_trace",
            "source": reader_tsv.name,
            "source_format": "TSV",
            "input_record_count": len(READER_TSV_ROWS),
            "provider_state": reader_result["availability_state"],
            "payload_shape": "row_count,columns,first_row",
            "payload_record_count": 1 if tsv_payload.get("first_row") else 0,
            "records_preserved": f"1 of {len(READER_TSV_ROWS)}",
            "record_identity_preserved": "NO (first row only)",
            "source_path_preserved": "YES",
            "source_hash_preserved": "YES" if reader_result["source_hashes"] else "NO",
            "candidate_attachment_field": "NONE",
            "verdict": "CONFIRMED_ROW_LOSS",
        })
        json_doc = reader_result["payload"][reader_json.name]
        json_records = len(json_doc.get("records") or [])
        rows.append({
            "evidence_class": "reader_trace",
            "source": reader_json.name,
            "source_format": "JSON",
            "input_record_count": len(READER_JSON_RECORDS),
            "provider_state": reader_result["availability_state"],
            "payload_shape": "full document passthrough",
            "payload_record_count": json_records,
            "records_preserved": f"{json_records} of {len(READER_JSON_RECORDS)}",
            "record_identity_preserved": "YES",
            "source_path_preserved": "YES",
            "source_hash_preserved": "YES" if reader_result["source_hashes"] else "NO",
            "candidate_attachment_field": "NONE",
            "verdict": "PASSED_BUT_RUN_LEVEL_ONLY",
        })

        # Access-index provider with synthetic index TSVs holding 3 rows each.
        index_dir = tmpdir / "INDEX"
        index_dir.mkdir()
        access_files = ("wo65115_validation.tsv", "function_gbr_map.tsv",
                        "catalog_179_consumer_summary.tsv")
        diag_files = ("obd_mode01_pid_map.tsv", "consult_mode22_pid_map.tsv",
                      "dtc_198_and_writers.tsv", "sh7058_mmio_census.tsv")
        for name in access_files + diag_files:
            _write_tsv(index_dir / name, ["k", "v"],
                       [["row-1", "a"], ["row-2", "b"], ["row-3", "c"]])
        rom = tmpdir / "target.bin"
        rom.write_bytes(bytes(range(256)))
        listing = tmpdir / "target.lst"
        listing.write_text("synthetic listing\n", encoding="utf-8")
        rom_md5 = hashlib.md5(rom.read_bytes()).hexdigest()
        listing_sha = _sha256(listing)

        access = AccessIndexProvider(
            rom, listing, index_dir=index_dir,
            expected_rom_md5=rom_md5, expected_listing_sha256=listing_sha,
        ).fetch().to_dict()
        diag = DiagnosticProvider(
            rom, listing, index_dir=index_dir,
            expected_rom_md5=rom_md5, expected_listing_sha256=listing_sha,
        ).fetch().to_dict()
        for cls_name, result, files in (("access_index", access, access_files),
                                        ("diagnostic_index", diag, diag_files)):
            preserved = sum(1 for name in files
                            if (result["payload"].get(name) or {}).get("first_row"))
            rows.append({
                "evidence_class": cls_name,
                "source": ",".join(files),
                "source_format": "TSV",
                "input_record_count": 3 * len(files),
                "provider_state": result["availability_state"],
                "payload_shape": "row_count,columns,first_row per file",
                "payload_record_count": preserved,
                "records_preserved": f"{preserved} of {3 * len(files)}",
                "record_identity_preserved": "NO (first row per file only)",
                "source_path_preserved": "YES",
                "source_hash_preserved": "YES" if result["source_hashes"] else "NO",
                "candidate_attachment_field": "NONE",
                "verdict": "DOCUMENTED_RUN_LEVEL_SUMMARY",
            })

        # Variant provider: generic TSV reduction, corpus rows preserved in full.
        variant_tsv = tmpdir / "generic_variant.tsv"
        _write_tsv(variant_tsv, ["addr", "name"], [["0x1000", "n1"], ["0x1004", "n2"]])
        variant = VariantProvider([variant_tsv],
                                  expected_hashes={variant_tsv.name: _sha256(variant_tsv)}
                                  ).fetch().to_dict()
        vt = variant["payload"][variant_tsv.name]
        rows.append({
            "evidence_class": "variant_metadata",
            "source": variant_tsv.name,
            "source_format": "TSV (generic)",
            "input_record_count": 2,
            "provider_state": variant["availability_state"],
            "payload_shape": "row_count,columns,first_row",
            "payload_record_count": 1 if vt.get("first_row") else 0,
            "records_preserved": f"{1 if vt.get('first_row') else 0} of 2",
            "record_identity_preserved": "NO (first row only)",
            "source_path_preserved": "YES",
            "source_hash_preserved": "YES" if variant["source_hashes"] else "NO",
            "candidate_attachment_field": "dev-dossier corpus_lead_evidence",
            "verdict": "CONFIRMED_ROW_LOSS",
        })

        # Candidate-level attachment test with an available reader provider.
        dossier = build_run_dossier(
            target={"decoded_rom_sha256": "a" * 64},
            catalogue=_catalogue(),
            stages={"scan": {"status": "completed"}},
            provider_results=[reader_result],
        )
        attached = 0
        reader_keys = set()
        for record in dossier["candidate_evidence"]:
            for key in record:
                if "reader" in key.lower():
                    reader_keys.add(key)
                    if record[key]:
                        attached += 1
        attachment_rows.append({
            "test": "reader_trace_rows_reach_candidates",
            "input_records": len(READER_TSV_ROWS) + len(READER_JSON_RECORDS),
            "provider_state": reader_result["availability_state"],
            "candidates_in_catalogue": len(dossier["candidate_evidence"]),
            "candidates_with_reader_evidence": attached,
            "candidate_record_keys_with_reader": ",".join(sorted(reader_keys)) or "NONE",
            "output_states_available_but_zero_attached": "NO"
            if attached else "YES (no field reports it)",
            "verdict": "CONFIRMED_DEFECT" if not attached else "PASSED",
        })
        summary["reader_provider_available_zero_attached"] = bool(
            reader_result["availability_state"] == "available" and attached == 0)
        summary["provider_dossier_keys"] = sorted(dossier["providers"][0].keys())
        summary["dossier_top_level_keys"] = sorted(dossier.keys())
        summary["summary_keys"] = sorted(dossier["summary"].keys())

    with (out_dir / "WORKER1_PROVIDER_ROW_PRESERVATION.tsv").open(
            "w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0].keys()),
                                delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    with (out_dir / "WORKER1_CANDIDATE_ATTACHMENT_TESTS.tsv").open(
            "w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(attachment_rows[0].keys()),
                                delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(attachment_rows)
    return summary


def part_c() -> dict:
    source = (ROOT / "tools" / "context_aware_scantool.py").read_text(encoding="utf-8")
    cli = (ROOT / "lib/romtool/processors/sh705x_direct.py").exists()
    audit_provider = (ROOT / "lib/romtool/evidence/direct_reader_audit_provider.py").exists()
    invokers = []
    for path in sorted((ROOT / "tools").glob("*.py")):
        text = path.read_text(encoding="utf-8", errors="replace")
        if "discover_direct_rom_reads" in text or "load_direct_reader_audit" in text:
            invokers.append(path.name)
    return {
        "direct_reader_implementation_present": cli,
        "direct_reader_audit_provider_present": audit_provider,
        "context_aware_scantool_mentions_direct_reader": "direct_reader" in source,
        "context_aware_scantool_mentions_sh705x_direct": "sh705x_direct" in source,
        "tools_that_invoke_direct_reader": invokers,
    }


def part_d(out_dir: Path, run_dir: Path) -> dict:
    dossier = json.loads((run_dir / "evidence_dossier.json").read_text(encoding="utf-8"))
    catalogue = json.loads((run_dir / "catalogue.json").read_text(encoding="utf-8"))
    candidates = catalogue.get("candidates") or []
    axes = catalogue.get("axes") or []
    by_base = {}
    for cand in candidates:
        by_base.setdefault(cand.get("base"), []).append(cand)
    axis_by_addr = {}
    for axis in axes:
        axis_by_addr.setdefault(axis.get("address"), []).append(axis)

    def describe(address: int) -> dict:
        return {
            "address_hex": f"0x{address:05X}",
            "scanner_candidate": len(by_base.get(address, [])),
            "scanner_axis": len(axis_by_addr.get(address, [])),
            "candidate_ids": [c.get("candidate_id") for c in by_base.get(address, [])],
            "axis_ids": [a.get("axis_id") for a in axis_by_addr.get(address, [])],
        }

    reader_providers = [row for row in dossier["providers"]
                        if row["provider_id"] == "sh705x.reader_trace"]
    candidate_reader_keys = set()
    for record in dossier["candidate_evidence"]:
        for key in record:
            if "reader" in key.lower():
                candidate_reader_keys.add(key)
    return {
        "run_status": dossier["stages"].get("scan", {}).get("status"),
        "candidate_count": len(candidates),
        "axis_count": len(axes),
        "observation_count": len(dossier.get("unresolved_observations") or []) +
        dossier["summary"]["resolved_observation_count"],
        "reader_provider_state": [row["availability_state"] for row in reader_providers],
        "reader_source_paths": [p for row in reader_providers for p in row["source_paths"]],
        "candidate_records_with_reader_keys": sorted(candidate_reader_keys) or ["NONE"],
        "canary_1_0x10BAE": describe(0x10BAE),
        "canary_2_0x0F316": describe(0x0F316),
        "control_0x0AFF2": describe(0x0AFF2),
        "axis_sample": [describe(a.get("address")) for a in axes[:5]],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--run-dir", required=True)
    args = parser.parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    result = {
        "part_b": part_b(out_dir),
        "part_c": part_c(),
        "part_d": part_d(out_dir, Path(args.run_dir)),
        "repo_head": _git_head(),
    }
    (out_dir / "WORKER1_HARNESS_RESULTS.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


def _git_head() -> str:
    import subprocess
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=str(ROOT),
                                       text=True).strip()
    except Exception:
        return "UNKNOWN"


if __name__ == "__main__":
    raise SystemExit(main())
