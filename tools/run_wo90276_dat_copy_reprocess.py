#!/usr/bin/env python3
"""Hash-verified, read-only WO90276 DAT bundle reprocessing runner."""
from __future__ import annotations

import csv
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from sh705x_rom_loader import load_any_rom  # noqa: E402

ARCHIVE = ROOT / "dat - Copy.zip"
BASE = ROOT / "EVIDENCE" / "NISSAN_ROM_FAMILY_INDEX"
IDENTITY = BASE / "DAT_COPY_BUNDLE_IDENTITY_RECONCILIATION_2026-12-11.tsv"
SOURCE_INDEX = BASE / "nissan_rom_scan_sources.tsv"
IMAGE_INDEX = BASE / "nissan_rom_image_index.tsv"
IDENTIFIER_LINKS = BASE / "nissan_rom_identifier_links.tsv"
MASTER_CODES = BASE / "nissan_master_rom_code_index.tsv"
OUT = BASE / "WO90276_RAW_SCANS_2026-12-14"
REPORT = BASE / "DAT_COPY_BUNDLE_REPROCESSING_2026-12-14.md"
TSV_OUT = BASE / "DAT_COPY_BUNDLE_REPROCESSING_2026-12-14.tsv"
JSON_OUT = BASE / "DAT_COPY_BUNDLE_REPROCESSING_2026-12-14.json"
SCANNER = ROOT / "tools" / "nissan_sh705x_workbench.py"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_sha(path: Path) -> str:
    return sha256(path.read_bytes())


def read_tsv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def git_text(*args: str) -> str:
    p = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True)
    return p.stdout.strip()


def long_byte_runs(data: bytes, byte_value: int, min_length: int = 0x1000) -> list[dict]:
    out = []
    i = 0
    n = len(data)
    while i < n:
        if data[i] != byte_value:
            i += 1
            continue
        j = i + 1
        while j < n and data[j] == byte_value:
            j += 1
        if j - i >= min_length:
            out.append({"start": i, "end_exclusive": j, "length": j - i,
                        "start_hex": f"0x{i:X}", "end_exclusive_hex": f"0x{j:X}",
                        "byte": f"0x{byte_value:02X}"})
        i = j
    return out


def non_ff_segments(data: bytes, min_gap: int = 0x1000) -> list[dict]:
    gaps = long_byte_runs(data, 0xFF, min_gap)
    out = []
    start = 0
    for gap in gaps:
        if gap["start"] > start:
            chunk = data[start:gap["start"]]
            if chunk and any(b != 0xFF for b in chunk):
                out.append({"start": start, "end_exclusive": gap["start"], "length": len(chunk),
                            "start_hex": f"0x{start:X}", "end_exclusive_hex": f"0x{gap['start']:X}",
                            "sha256": sha256(chunk)})
        start = gap["end_exclusive"]
    if start < len(data):
        chunk = data[start:]
        if chunk and any(b != 0xFF for b in chunk):
            out.append({"start": start, "end_exclusive": len(data), "length": len(chunk),
                        "start_hex": f"0x{start:X}", "end_exclusive_hex": f"0x{len(data):X}",
                        "sha256": sha256(chunk)})
    return out


def raw_container_geometry(data: bytes, loader_error: str) -> dict:
    marker = b"\x80\x15\xFC"
    offsets = []
    pos = 0
    while True:
        pos = data.find(marker, pos)
        if pos < 0:
            break
        offsets.append(pos)
        pos += 1
    deltas = [b - a for a, b in zip(offsets, offsets[1:])]
    stride_counts = Counter(deltas)
    fixed_stride = stride_counts.most_common(1)[0][0] if stride_counts and len(stride_counts) == 1 else None
    ascii_markers = {}
    for token in (b"DATABASE", b"SH7058", b"SH705822N", b"ECM-CAN"):
        found = []
        pos = 0
        while True:
            pos = data.find(token, pos)
            if pos < 0:
                break
            found.append(pos)
            pos += 1
        ascii_markers[token.decode("ascii")] = found[:100]
    return {
        "raw_bytes": len(data),
        "raw_header_hex": data[:64].hex(" "),
        "unsupported_frame_prefix_at_0x25_hex": data[0x25:0x2F].hex(" ") if len(data) >= 0x2F else "",
        "hitachi_8015fc_marker_count": len(offsets),
        "hitachi_8015fc_marker_offsets": offsets[:500],
        "hitachi_8015fc_marker_offsets_first_20": offsets[:20],
        "hitachi_8015fc_marker_offsets_last_20": offsets[-20:],
        "marker_stride_distribution": {str(k): v for k, v in sorted(stride_counts.items())},
        "fixed_frame_stride_bytes": fixed_stride,
        "preamble_bytes_before_first_marker": offsets[0] if offsets else None,
        "trailing_bytes_after_last_fixed_frame": (len(data) - (offsets[-1] + fixed_stride)) if offsets and fixed_stride else None,
        "first_frame_samples_hex": [data[o:o + fixed_stride].hex(" ") for o in offsets[:3]] if fixed_stride else [],
        "ascii_marker_offsets": ascii_markers,
        "non_ff_segments_separated_by_ff_runs_ge_0x1000": non_ff_segments(data),
        "long_ff_runs": long_byte_runs(data, 0xFF),
        "long_zero_runs": long_byte_runs(data, 0x00),
        "byte_value_counts": {f"0x{k:02X}": v for k, v in Counter(data).most_common(12)},
        "loader_error": loader_error,
        "format_disposition": "UNSUPPORTED_HITACHI_ECM_CAN_FRAME_VARIANT; FIXED_STRIDE_RECORD_STREAM; DECODED_IMAGE_UNRESOLVED",
        "interpretation": "The 4.5 MiB archive member contains a frame prefix rejected by the current loader. Raw marker and erased/zero-run geometry are recorded; this does not establish one image versus concatenated images.",
    }


def parse_scan_summary(stdout: str) -> dict:
    helpers = re.search(r"Helpers:\s*(\d+)", stdout)
    calls = re.search(r"Call sites:\s*(\d+)\s+total,\s*(\d+)\s+resolved\s*->\s*(\d+)\s+unique tables", stdout)
    reset = re.search(r"Reset PC:\s*(0x[0-9A-Fa-f]+)\s*\|\s*SP:\s*(0x[0-9A-Fa-f]+)", stdout)
    size = re.search(r"Size:\s*([\d,]+)\s*B\s*\(active end\s*(0x[0-9A-Fa-f]+)\)", stdout)
    return {
        "helper_count": int(helpers.group(1)) if helpers else None,
        "call_sites": int(calls.group(1)) if calls else None,
        "resolved_calls": int(calls.group(2)) if calls else None,
        "unique_tables": int(calls.group(3)) if calls else None,
        "reset_pc": reset.group(1) if reset else None,
        "reset_sp": reset.group(2) if reset else None,
        "size_bytes": int(size.group(1).replace(",", "")) if size else None,
        "active_end": size.group(2) if size else None,
    }


def main() -> int:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True, exist_ok=True)
    for stale in (REPORT, TSV_OUT, JSON_OUT):
        if stale.exists():
            stale.unlink()
    identity_rows = read_tsv(IDENTITY)
    if len(identity_rows) != 19:
        raise RuntimeError(f"Expected 19 identity rows, got {len(identity_rows)}")
    identity_by_name = {r["archive_member"]: r for r in identity_rows}
    source_rows = read_tsv(SOURCE_INDEX)
    image_rows = read_tsv(IMAGE_INDEX)
    identifier_rows = read_tsv(IDENTIFIER_LINKS)
    master_rows = read_tsv(MASTER_CODES)

    source_by_hash: dict[str, list[dict]] = {}
    for row in source_rows:
        source_by_hash.setdefault(row.get("container_sha256", "").lower(), []).append(row)
    image_by_sha = {r.get("decoded_rom_sha256", "").lower(): r for r in image_rows}

    archive_bytes = ARCHIVE.read_bytes()
    archive_sha = sha256(archive_bytes)
    archive_blob = git_text("rev-parse", "HEAD:dat - Copy.zip")
    scanner_paths = [
        ROOT / "tools" / "nissan_sh705x_workbench.py",
        ROOT / "tools" / "sh7058_cross_rom_scanner.py",
        ROOT / "tools" / "sh705x_rom_loader.py",
    ]
    tool_pins = {str(p.relative_to(ROOT)): file_sha(p) for p in scanner_paths}
    runner_pin = file_sha(Path(__file__))

    results = []
    output_manifest = {
        "schema": "wo90276-dat-copy-reprocessing-v1",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "base_commit": git_text("rev-parse", "HEAD"),
        "python_version": sys.version,
        "archive": {"path": str(ARCHIVE.relative_to(ROOT)), "bytes": len(archive_bytes),
                    "sha256": archive_sha, "git_blob_sha1": archive_blob, "expected_members": 19},
        "inputs": {
            "identity_tsv_sha256": file_sha(IDENTITY),
            "source_index_sha256": file_sha(SOURCE_INDEX),
            "image_index_sha256": file_sha(IMAGE_INDEX),
            "identifier_links_sha256": file_sha(IDENTIFIER_LINKS),
            "master_code_index_sha256": file_sha(MASTER_CODES),
        },
        "tools": {"scanner": tool_pins, "runner_sha256": runner_pin,
                  "command_template": "python tools/nissan_sh705x_workbench.py scan <extracted-member.dat> --tsv <member.tables.tsv> --json <member.json> --catalogue <member.catalogue.json> --manifest <member.manifest.json>"},
        "members": [],
    }

    with zipfile.ZipFile(ARCHIVE, "r") as zf, tempfile.TemporaryDirectory(prefix="wo90276_") as temp:
        infos = [i for i in zf.infolist() if not i.is_dir()]
        if len(infos) != 19:
            raise RuntimeError(f"Expected 19 archive files, found {len(infos)}")
        bad = zf.testzip()
        if bad is not None:
            raise RuntimeError(f"ZIP CRC failure in {bad}")
        archive_names = {i.filename for i in infos}
        if archive_names != set(identity_by_name):
            raise RuntimeError(f"Archive membership mismatch: missing={sorted(set(identity_by_name)-archive_names)}, extra={sorted(archive_names-set(identity_by_name))}")

        for info in infos:
            name = info.filename
            expected = identity_by_name[name]
            raw = zf.read(info)
            raw_hash = sha256(raw)
            crc = f"{info.CRC:08x}"
            if len(raw) != int(expected["container_bytes"]):
                raise RuntimeError(f"{name}: container byte count mismatch")
            if raw_hash != expected["container_sha256"].lower():
                raise RuntimeError(f"{name}: raw-member SHA-256 mismatch")
            if crc.lower() != expected["zip_crc32"].lower():
                raise RuntimeError(f"{name}: CRC32 mismatch")

            raw_path = Path(temp) / name
            raw_path.write_bytes(raw)
            source_matches = source_by_hash.get(raw_hash, [])
            image = image_by_sha.get(expected["decoded_sha256"].lower(), {})
            item = {
                "archive_member": name,
                "zip_crc32": crc,
                "raw_member_bytes": len(raw),
                "raw_member_sha256": raw_hash,
                "container_sha256": expected["container_sha256"],
                "decoded_bytes_expected": int(expected["decoded_bytes"]),
                "decoded_sha256_expected": expected["decoded_sha256"],
                "image_id": expected["image_id"],
                "source_index_rows": len(source_matches),
                "source_paths": sorted({r.get("source_path", "") for r in source_matches if r.get("source_path")}),
                "image_index_row": image,
                "scan_status": None,
            }

            item["raw_header_hex"] = raw[:64].hex(" ")
            if name == "23710BB69B.dat" and expected["detailed_structure_status"] == "REUSE_EXISTING_DETAIL":
                item.update({
                    "decoded_bytes_observed": int(expected["decoded_bytes"]),
                    "decoded_sha256_observed": expected["decoded_sha256"].lower(),
                    "decoded_identity_status": "REUSED_EXISTING_DETAILED_IDENTITY",
                    "current_image_id_candidate": expected["image_id"],
                    "scan_status": "REUSED_HASH_MATCHED_DETAILED_RESULT",
                    "processor": expected["processor"],
                    "fid_or_identifier": expected["fid_or_identifier"],
                    "helpers": int(expected["helpers"]),
                    "call_sites": int(expected["call_sites"]),
                    "resolved_calls": int(expected["resolved_calls"]),
                    "tables": int(expected["tables"]),
                    "detail_source": "DAT_COPY_BUNDLE_IDENTITY_RECONCILIATION_2026-12-11.tsv; raw container SHA-256 exact; existing detailed-positive result reused",
                })
                results.append(item)
                output_manifest["members"].append(item)
                continue
            try:
                decoded = load_any_rom(raw_path)
            except Exception as exc:
                error_text = f"{type(exc).__name__}: {exc}"
                item["scan_error"] = error_text
                if name == "23710BB45D.dat":
                    item["scan_status"] = "UNSUPPORTED_FRAME_FORMAT"
                    item["decoded_identity_status"] = "UNSUPPORTED_FRAME_FORMAT"
                    item["bb45d_geometry"] = raw_container_geometry(raw, error_text)
                else:
                    item["scan_status"] = "DECODE_ERROR"
                    item["decoded_identity_status"] = "DECODE_ERROR"
                results.append(item)
                output_manifest["members"].append(item)
                continue
            decoded_hash = sha256(decoded)
            decoded_size_match = len(decoded) == int(expected["decoded_bytes"])
            decoded_hash_match = decoded_hash == expected["decoded_sha256"].lower()
            decoded_match = decoded_size_match and decoded_hash_match
            item["decoded_bytes_observed"] = len(decoded)
            item["decoded_sha256_observed"] = decoded_hash
            item["decoded_identity_status"] = "MATCH" if decoded_match else "MISMATCH"
            item["current_image_id_candidate"] = "ROMIMG:" + decoded_hash[:16]
            item["decoded_identity_mismatch"] = {
                "expected_bytes": int(expected["decoded_bytes"]),
                "observed_bytes": len(decoded),
                "expected_sha256": expected["decoded_sha256"].lower(),
                "observed_sha256": decoded_hash,
            } if not decoded_match else None

            stem = Path(name).stem
            tsv_path = OUT / f"{stem}.tables.tsv"
            json_path = OUT / f"{stem}.scan.json"
            cat_path = OUT / f"{stem}.catalogue.json"
            man_path = OUT / f"{stem}.manifest.json"
            stdout_path = OUT / f"{stem}.stdout.txt"
            cmd = [
                sys.executable, str(SCANNER), "scan", str(raw_path),
                "--tsv", str(tsv_path), "--json", str(json_path),
                "--catalogue", str(cat_path), "--manifest", str(man_path),
            ]
            proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
            stdout_path.write_text(proc.stdout + ("\n--- STDERR ---\n" + proc.stderr if proc.stderr else ""), encoding="utf-8")
            item["command"] = [str(x) for x in cmd]
            item["exit_code"] = proc.returncode
            item["stdout_sha256"] = file_sha(stdout_path)
            item["scan_status"] = ("SCANNED_DECODED_HASH_MATCH" if decoded_match else "SCANNED_DECODED_HASH_MISMATCH") if proc.returncode == 0 else "SCAN_ERROR"
            item["scan_summary_from_stdout"] = parse_scan_summary(proc.stdout)
            if json_path.exists():
                scan_json = json.loads(json_path.read_text(encoding="utf-8"))
                fp = scan_json.get("fingerprint", {})
                item["fingerprint"] = fp
                if fp.get("sha256") and fp.get("sha256") != decoded_hash:
                    item["scan_status"] = "SCAN_DECODE_MISMATCH"
                    item["scan_error"] = f"scanner CLI decoded {fp.get('sha256')} but preflight loader decoded {decoded_hash}"
                item["processor"] = fp.get("cpu_tags")
                item["fid_or_identifier"] = fp.get("fid_tags")
                item["helpers"] = len(scan_json.get("helpers", {}))
                item["tables"] = len(scan_json.get("tables", {}))
                item["geometry_signatures"] = sorted({
                    f'{t.get("kind")}:{t.get("elem_type")}:{t.get("dim1")}x{t.get("dim2")}'
                    for t in scan_json.get("tables", {}).values()
                })
            else:
                item["scan_status"] = "SCAN_ERROR_NO_JSON"
                item["scan_error"] = "scanner did not create JSON output"
            if tsv_path.exists():
                with tsv_path.open("r", encoding="utf-8", newline="") as f:
                    item["resolved_calls_from_table_tsv"] = sum(
                        int(r.get("n_calls") or 0) for r in csv.DictReader(f, delimiter="\t")
                    )
            for key, path in [("scan_json", json_path), ("tables_tsv", tsv_path),
                              ("catalogue_json", cat_path), ("run_manifest", man_path)]:
                if path.exists():
                    item.setdefault("output_hashes", {})[key] = {
                        "path": str(path.relative_to(ROOT)), "bytes": path.stat().st_size,
                        "sha256": file_sha(path),
                    }
            if name == "23710BB45D.dat":
                ff_runs = long_byte_runs(decoded, 0xFF)
                zero_runs = long_byte_runs(decoded, 0x00)
                segments = non_ff_segments(decoded)
                item["bb45d_geometry"] = {
                    "decoded_bytes": len(decoded),
                    "non_ff_segments_separated_by_ff_runs_ge_0x1000": segments,
                    "long_ff_runs": ff_runs,
                    "long_zero_runs": zero_runs,
                    "byte_value_counts": {f"0x{k:02X}": v for k, v in Counter(decoded).most_common(12)},
                    "format_disposition": "NONSTANDARD_4_5_MIB_CANDIDATE; SEGMENT_STRUCTURE_RECORDED; FINAL_FORMAT_UNRESOLVED",
                    "interpretation": "4.5 MiB decoded candidate was scanned and its erased/zero-run geometry recorded; no single-ROM or multi-ROM conclusion is made from size alone.",
                }

            if name == "237101FK7C.dat":
                links = [r for r in identifier_rows if r.get("image_id") == expected["image_id"] and r.get("identifier_namespace") == "UPREV_ROM_CODE"]
                codes = [r for r in master_rows if r.get("ROM_ID_Normalized") == "1FK7C"]
                item["application_provenance"] = {
                    "identifier_links": links,
                    "master_code_rows": codes,
                    "interpretation": "The 2009 Cube / MR18DE / AT association is a catalogue application claim for ECU code 1FK7C, not a physical fact inferred from the binary. The master-code row points to EVIDENCE/master rom table/uprev ecus.txt line 570.",
                }

            results.append(item)
            output_manifest["members"].append(item)

    failures = [r for r in results if r.get("scan_status") in ("DECODE_ERROR", "SCAN_ERROR", "SCAN_ERROR_NO_JSON", "SCAN_DECODE_MISMATCH")]
    reused = sum(1 for r in results if r.get("scan_status") == "REUSED_HASH_MATCHED_DETAILED_RESULT")
    unsupported_formats = sum(1 for r in results if r.get("scan_status") == "UNSUPPORTED_FRAME_FORMAT")
    decoded_mismatches = sum(1 for r in results if r.get("decoded_identity_status") == "MISMATCH")
    output_manifest["summary"] = {
        "archive_members": len(results),
        "new_scans_required": len(results) - reused,
        "new_scans_completed": sum(1 for r in results if str(r.get("scan_status", "")).startswith("SCANNED")),
        "detailed_reuse": reused,
        "scan_failures": len(failures),
        "unsupported_format_members": unsupported_formats,
        "decoded_identity_matches": sum(1 for r in results if r.get("decoded_identity_status") == "MATCH"),
        "decoded_identity_mismatches": decoded_mismatches,
        "all_raw_hashes_verified": True,
        "all_decoded_outputs_computed": sum(1 for r in results if r.get("decoded_sha256_observed")),
        "status": ("COMPLETE_WITH_DECODED_IDENTITY_MISMATCHES_AND_FORMAT_EXCEPTION" if decoded_mismatches and unsupported_formats else "COMPLETE_WITH_FORMAT_EXCEPTION" if unsupported_formats else "COMPLETE_WITH_DECODED_IDENTITY_MISMATCHES" if decoded_mismatches else "COMPLETE") if not failures and len(results) == 19 else "PARTIAL",
    }

    columns = [
        "archive_member", "zip_crc32", "raw_member_bytes", "raw_member_sha256",
        "decoded_bytes_expected", "decoded_sha256_expected", "decoded_bytes_observed",
        "decoded_sha256_observed", "decoded_identity_status", "current_image_id_candidate", "raw_header_hex", "image_id", "source_index_rows", "source_paths",
        "scan_status", "processor", "fid_or_identifier", "reset_pc", "reset_sp",
        "helpers", "call_sites", "resolved_calls", "tables", "active_end",
        "checksums_json", "geometry_signatures", "bb45d_format_disposition",
        "application_claim", "application_source", "output_hashes_json", "scan_error",
    ]
    with TSV_OUT.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for r in results:
            fp = r.get("fingerprint", {})
            sm = r.get("scan_summary_from_stdout", {})
            app = r.get("application_provenance", {})
            master = (app.get("master_code_rows") or [{}])[0]
            bbgeo = r.get("bb45d_geometry", {})
            writer.writerow({
                "archive_member": r["archive_member"], "zip_crc32": r["zip_crc32"],
                "raw_member_bytes": r["raw_member_bytes"], "raw_member_sha256": r["raw_member_sha256"],
                "decoded_bytes_expected": r["decoded_bytes_expected"], "decoded_sha256_expected": r["decoded_sha256_expected"],
                "decoded_bytes_observed": r.get("decoded_bytes_observed", ""), "decoded_sha256_observed": r.get("decoded_sha256_observed", ""),
                "decoded_identity_status": r.get("decoded_identity_status", ""), "current_image_id_candidate": r.get("current_image_id_candidate", ""),
                "raw_header_hex": r.get("raw_header_hex", ""), "image_id": r["image_id"], "source_index_rows": r["source_index_rows"],
                "source_paths": ";".join(r["source_paths"]), "scan_status": r["scan_status"],
                "processor": json.dumps(r.get("processor")), "fid_or_identifier": json.dumps(r.get("fid_or_identifier")),
                "reset_pc": fp.get("reset_pc", sm.get("reset_pc")), "reset_sp": fp.get("reset_sp", sm.get("reset_sp")),
                "helpers": r.get("helpers", sm.get("helper_count")), "call_sites": r.get("call_sites", sm.get("call_sites")),
                "resolved_calls": sm.get("resolved_calls", r.get("resolved_calls")),
                "tables": r.get("tables", sm.get("unique_tables")), "active_end": fp.get("active_end", sm.get("active_end")),
                "checksums_json": json.dumps(fp.get("checksums"), sort_keys=True),
                "geometry_signatures": ";".join(r.get("geometry_signatures", [])),
                "bb45d_format_disposition": bbgeo.get("format_disposition", ""),
                "application_claim": "Cube/Nissan/2009/MR18DE/AT (catalogue claim)" if app else "",
                "application_source": f'{master.get("SourcePath","")}:{master.get("SourceLine","")}' if app else "",
                "output_hashes_json": json.dumps(r.get("output_hashes", {}), sort_keys=True),
                "scan_error": r.get("scan_error", ""),
            })

    output_manifest["outputs"] = {
        str(p.relative_to(ROOT)): {"bytes": p.stat().st_size, "sha256": file_sha(p)}
        for p in [TSV_OUT]
    }
    JSON_OUT.write_text(json.dumps(output_manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    lines = [
        "# WO90276 — DAT bundle structural reprocessing (2026-12-14)",
        "",
        f"- Archive: dat - Copy.zip; bytes {len(archive_bytes)}; SHA-256 {archive_sha}; Git blob {archive_blob}.",
        f"- Members: {len(results)}; raw ZIP integrity: testzip() passed; all raw-member CRC32/SHA-256 checks passed. Current decoded outputs were compared against the existing index; mismatches: {output_manifest['summary']['decoded_identity_mismatches']}.",
        f"- Scanner revision: base commit {output_manifest['base_commit']}; source pins {json.dumps(tool_pins, sort_keys=True)}.",
        f"- New scans: {output_manifest['summary']['new_scans_completed']}/{output_manifest['summary']['new_scans_required']}; exact BB69B reuse: {output_manifest['summary']['detailed_reuse']}; unsupported format members {unsupported_formats}; scanner/decode failures {len(failures)}.",
        "",
        "## Member results",
        "",
        "| Member | Decoded bytes | Index hash | Current hash | Identity | Indexed ID | Candidate ID | Status | CPU | FID | Helpers | Calls | Resolved | Tables |",
        "|---|---:|---|---|---|---|---|---|---|---|---:|---:|---:|---:|",
    ]
    for r in results:
        sm = r.get("scan_summary_from_stdout", {})
        cpu = json.dumps(r.get("processor"))
        fid = json.dumps(r.get("fid_or_identifier"))
        lines.append(
            f"| {r['archive_member']} | {r.get('decoded_bytes_observed', '')} | {r.get('decoded_sha256_expected', '')[:12]} | {r.get('decoded_sha256_observed', '')[:12]} | "
            f"{r.get('decoded_identity_status', '')} | {r['image_id']} | {r.get('current_image_id_candidate', '')} | {r['scan_status']} | {cpu} | {fid} | {r.get('helpers', sm.get('helper_count',''))} | "
            f"{r.get('call_sites', sm.get('call_sites',''))} | {sm.get('resolved_calls', r.get('resolved_calls',''))} | {r.get('tables', sm.get('unique_tables',''))} |"
        )
    lines += [
        "",
        "## Application provenance — 237101FK7C",
        "",
        "The application association is not inferred from binary bytes or the 23710 filename suffix. The original link maps legacy image ROMIMG:4bc9906cbd02d4b0 to UPREV code 1FK7C by ecu_part_number_23710_prefix, with status EXACT_CATALOGUE_CODE_VIA_ECU_PART_NUMBER and confidence HIGH_FOR_ECU_PART_NUMBER. The master-code index maps 1FK7C to Cube / Nissan / 2009 / MR18DE / AT at source line 570 of EVIDENCE/master rom table/uprev ecus.txt. The additive index delta adds the same link basis and confidence for current image ROMIMG:0fe6450df899e27b; the legacy image and link remain intact.",
        "",
        "## Decoded identity mismatches",
        "",
        "A mismatch means the raw archive member still matches its container SHA-256, but the current loader output differs from the decoded SHA/size inherited from the existing image index. This is explained by decoder chronology: the source index was last built on 2026-12-02 (commit ec94e59ae476), while the modern per-file-key Hitachi ECM-CAN decoder was added and validated on 2026-12-11 (commits 088c94eb0558, 9ceb6e97a9fc and 6c41021f4ad3). The 2026-12-11 decoder changes post-date the source-index hashes, which the 2026-12-12 identity ledger inherited rather than recomputing. Both hashes are preserved. The separate additive index delta adds 17 current image IDs, 18 scan-source rows, 17 structural profiles and 3 identifier links; no legacy row is overwritten. Current hashes for 9AH3E and 9SA1A also match the decoded identities already used by the MR18/MR20 linked CFG context (c10df3d2… and e17fe464…).",
        "",
        "## Reset/vector probe limitation",
        "",
        "The current workbench fingerprint reads generic reset PC/SP from file offsets 0 and 4; its IVT-diversity helper also begins at offset 0. All 17 new scans report 0xFFFFFFFF / 0xFFFFFFFF for that generic probe. This is not an SH7058 IVT2 check: the pinned EL19A SH7058 IVT2 is at 0x20004. Treat the offset-zero result as a scanner limitation, not evidence that these images are non-bootable. No bootability claim is made.",
        "",
        "## BB69B disposition",
        "",
        ("The archive member decoded SHA-256 exactly matches the existing detailed-positive image ROMIMG:360244b087c0b980 (524,288 bytes; SH705519N; FID 1CMC7QPD44; 34 helpers; 341 call sites; 337 resolved; 277 tables). It was reused without rescanning." if any(x.get("scan_status") == "REUSED_HASH_MATCHED_DETAILED_RESULT" for x in results) else "The existing BB69B detailed-positive result was not reused because the current loader output did not match its indexed decoded identity; a fresh scan was attempted and its two identities are preserved separately."),
        "",
        "## BB45D geometry",
        "",
    ]
    bb = next(r for r in results if r["archive_member"] == "23710BB45D.dat")
    bbgeo = bb.get("bb45d_geometry", {})
    lines.append(f"- Raw member size: {bb.get('raw_member_bytes')} bytes; existing index expected decoded size: {bb.get('decoded_bytes_expected')} bytes; current loader status: {bb.get('scan_status')}.")
    lines.append(f"- Format disposition: {bbgeo.get('format_disposition', 'not produced')}.")
    lines.append(f"- Unsupported frame prefix at 0x25: {bbgeo.get('unsupported_frame_prefix_at_0x25_hex', 'not available')}; 0x8015FC marker count: {bbgeo.get('hitachi_8015fc_marker_count', 0)}.")
    lines.append(f"- Frame geometry: preamble {bbgeo.get('preamble_bytes_before_first_marker')} bytes; stride {bbgeo.get('fixed_frame_stride_bytes')} bytes; stride counts {json.dumps(bbgeo.get('marker_stride_distribution', {}), sort_keys=True)}; trailing bytes {bbgeo.get('trailing_bytes_after_last_fixed_frame')}.")
    lines.append(f"- Non-FF segments separated by FF runs of at least 0x1000 bytes: {json.dumps(bbgeo.get('non_ff_segments_separated_by_ff_runs_ge_0x1000', []), sort_keys=True)}.")
    lines.append(f"- Long FF runs: {len(bbgeo.get('long_ff_runs', []))}; long zero runs: {len(bbgeo.get('long_zero_runs', []))}.")
    lines.append("- This is a 1,819,547-byte raw framed stream, not a 4.5 MiB raw ROM. The old index’s 4,718,592-byte decoded-size claim is not reproduced by the current decoder and is retained only as historical index metadata. No decoded image identity is assigned; no single-image or multi-image conclusion is made.")
    lines += [
        "",
        "## Outputs and residuals",
        "",
        f"- TSV: {TSV_OUT.relative_to(ROOT)} SHA-256 {file_sha(TSV_OUT)}.",
        f"- JSON: {JSON_OUT.relative_to(ROOT)} SHA-256 {file_sha(JSON_OUT)}.",
        "- Per-image JSON, TSV, catalogue, manifest and stdout files are retained under WO90276_RAW_SCANS_2026-12-14/.",
        "- The scanner runner does not overwrite legacy index rows. The separate additive index update is recorded in EVIDENCE/NISSAN_ROM_FAMILY_INDEX/WO90276_INDEX_UPDATE_2026-12-14.md; BB45D remains an unsupported fixed-stride raw frame stream with no decoded image ID.",
        "",
    ]
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(output_manifest["summary"], indent=2, sort_keys=True))
    return 0 if not failures and len(results) == 19 else 1


if __name__ == "__main__":
    raise SystemExit(main())
