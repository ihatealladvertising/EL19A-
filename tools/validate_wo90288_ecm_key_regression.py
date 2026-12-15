#!/usr/bin/env python3
"""WO90288 in-memory ECM-CAN key-scoring regression; never edits production loader."""
from __future__ import annotations

import csv
import hashlib
import json
import os
import sys
import zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import sh705x_rom_loader as loader

SOURCES = [
    ("WO90276", ROOT / "dat - Copy.zip"),
    ("WO90270", ROOT / "EVIDENCE" / "side project" / "dat.zip"),
]


def patched_recover(frames: list[dict], part_numbers: list[str]) -> tuple[int, dict]:
    """Exact proposed one-line change: full part_bytes match instead of first six bytes."""
    ordered = sorted(frames, key=lambda row: row["address"])
    tail = ordered[-32:]
    encrypted_words: Counter[int] = Counter()
    for frame in tail:
        payload = frame["payload"]
        for offset in range(0, len(payload), 4):
            encrypted_words[int.from_bytes(payload[offset:offset + 4], "big")] += 1
    if not encrypted_words:
        raise ValueError("Hitachi ECM-CAN DAT has no encrypted tail words")
    erased_cipher, erased_count = encrypted_words.most_common(1)[0]
    if erased_count < 4:
        raise ValueError(
            f"Cannot recover Hitachi ECM-CAN Feistel key: most common tail word occurs only {erased_count} times"
        )

    enc_left, enc_right = (erased_cipher >> 16) & 0xFFFF, erased_cipher & 0xFFFF
    low_candidates = [
        key_lo for key_lo in range(0x10000)
        if (enc_left ^ loader._hitachi_ecm_f2(enc_right, key_lo)) == 0xFFFF
    ]
    target_f1 = enc_right ^ 0xFFFF
    high_candidates = [
        key_hi for key_hi in range(0x10000)
        if loader._hitachi_ecm_f1(0xFFFF, key_hi) == target_f1
    ]
    candidates = [(key_hi << 16) | key_lo for key_hi in high_candidates for key_lo in low_candidates]
    if not candidates:
        raise ValueError("No Feistel key candidates map the repeated encrypted tail word to erased 0xFFFFFFFF")

    first_payload = min(frames, key=lambda row: row["address"])["payload"]
    scored = []
    for key in candidates:
        sample = loader._hitachi_ecm_decrypt_bytes(first_payload[:min(32, len(first_payload))], key)
        score = 0
        for part in part_numbers:
            part_bytes = part.encode("ascii", errors="ignore")
            if len(part_bytes) >= 6 and part_bytes in sample:
                score += 100
        if len(sample) >= 4 and sample[2:4] == b"\xFF\xFF":
            score += 20
        if len(sample) >= 26:
            score += sum(1 for value in sample[4:26] if 0x30 <= value <= 0x5A)
        scored.append((score, key, sample))

    scored.sort(key=lambda row: (row[0], row[1]), reverse=True)
    best_score = scored[0][0]
    winners = [row for row in scored if row[0] == best_score]
    if len(winners) != 1 or best_score <= 0:
        raise ValueError(
            f"Ambiguous Hitachi ECM-CAN key recovery: {len(candidates)} candidates, "
            f"{len(winners)} best-scoring keys with score {best_score}"
        )
    _score, selected_key, decoded_header = winners[0]
    return selected_key, {
        "encrypted_erased_word": f"0x{erased_cipher:08X}",
        "encrypted_erased_word_occurrences_in_last_32_frames": erased_count,
        "key_candidate_count": len(candidates),
        "selected_key": f"0x{selected_key:08X}",
        "selected_header_score": best_score,
        "decrypted_application_header_hex": decoded_header.hex(" "),
        "decrypted_application_header_ascii": "".join(chr(v) if 32 <= v < 127 else "." for v in decoded_header),
        "key_selection_basis": "repeated encrypted erased-flash word plus full part-number/application-header discriminator",
    }


def collect_inputs():
    by_hash: dict[str, dict] = {}
    source_archive_stats = []
    for cohort, archive in SOURCES:
        if not archive.is_file():
            raise FileNotFoundError(f"Required regression source archive missing: {archive}")
        archive_sha = hashlib.sha256(archive.read_bytes()).hexdigest()
        members_seen = 0
        modern_seen = 0
        with zipfile.ZipFile(archive) as zf:
            for info in zf.infolist():
                if info.is_dir() or not info.filename.lower().endswith(".dat"):
                    continue
                members_seen += 1
                raw = zf.read(info)
                if not raw.startswith(b"\xA1\x15"):
                    continue
                modern_seen += 1
                raw_sha = hashlib.sha256(raw).hexdigest()
                if raw_sha not in by_hash:
                    by_hash[raw_sha] = {
                        "raw": raw,
                        "raw_sha256": raw_sha,
                        "sources": [],
                    }
                by_hash[raw_sha]["sources"].append({
                    "cohort": cohort,
                    "archive": str(archive.relative_to(ROOT)),
                    "archive_sha256": archive_sha,
                    "member": info.filename,
                    "member_size": info.file_size,
                })
        source_archive_stats.append({
            "cohort": cohort,
            "archive": str(archive.relative_to(ROOT)),
            "archive_sha256": archive_sha,
            "dat_members": members_seen,
            "modern_a115_members": modern_seen,
        })
    return list(by_hash.values()), source_archive_stats


def main():
    records, archive_stats = collect_inputs()
    original_recover = loader._recover_hitachi_ecm_can_key
    results = []
    for item in records:
        raw = item["raw"]
        row = {
            "raw_container_sha256": item["raw_sha256"],
            "raw_container_bytes": len(raw),
            "sources": item["sources"],
            "baseline_status": None,
            "patched_status": None,
        }
        try:
            baseline_image, baseline_meta = loader.load_hitachi_ecm_can_dat(raw)
            row["baseline_status"] = "PASS"
            row["baseline_selected_key"] = baseline_meta["selected_key"]
            row["baseline_key_candidate_count"] = baseline_meta["key_candidate_count"]
            row["baseline_header_score"] = baseline_meta["selected_header_score"]
            row["baseline_image_sha256"] = hashlib.sha256(baseline_image).hexdigest()
        except Exception as exc:
            row["baseline_status"] = "FAIL"
            row["baseline_error"] = f"{type(exc).__name__}: {exc}"
            results.append(row)
            continue

        try:
            loader._recover_hitachi_ecm_can_key = patched_recover
            patched_image, patched_meta = loader.load_hitachi_ecm_can_dat(raw)
            row["patched_status"] = "PASS"
            row["patched_selected_key"] = patched_meta["selected_key"]
            row["patched_key_candidate_count"] = patched_meta["key_candidate_count"]
            row["patched_header_score"] = patched_meta["selected_header_score"]
            row["patched_image_sha256"] = hashlib.sha256(patched_image).hexdigest()
            row["selected_key_unchanged"] = (
                row["baseline_selected_key"] == row["patched_selected_key"]
            )
            row["decoded_image_byte_identical"] = baseline_image == patched_image
            row["decoded_sha256_unchanged"] = (
                row["baseline_image_sha256"] == row["patched_image_sha256"]
            )
            row["crc_and_metadata_checks_passed"] = True
        except Exception as exc:
            row["patched_status"] = "FAIL"
            row["patched_error"] = f"{type(exc).__name__}: {exc}"
            row["selected_key_unchanged"] = False
            row["decoded_image_byte_identical"] = False
            row["decoded_sha256_unchanged"] = False
            row["crc_and_metadata_checks_passed"] = False
        finally:
            loader._recover_hitachi_ecm_can_key = original_recover
        results.append(row)

    baseline_pass = [r for r in results if r["baseline_status"] == "PASS"]
    all_pass = bool(baseline_pass) and all(
        r.get("patched_status") == "PASS"
        and r.get("selected_key_unchanged") is True
        and r.get("decoded_image_byte_identical") is True
        and r.get("decoded_sha256_unchanged") is True
        and r.get("crc_and_metadata_checks_passed") is True
        for r in baseline_pass
    )
    summary = {
        "schema": "wo90288-ecm-key-regression-v1",
        "production_loader_modified": False,
        "patch_mode": "in-memory monkeypatch of _recover_hitachi_ecm_can_key only",
        "change_under_test": "part_bytes[:6] in sample -> part_bytes in sample",
        "source_archives": archive_stats,
        "unique_modern_a115_containers": len(records),
        "baseline_successes": len(baseline_pass),
        "baseline_failures": len(results) - len(baseline_pass),
        "patched_successes": sum(r.get("patched_status") == "PASS" for r in baseline_pass),
        "unchanged_key_count": sum(r.get("selected_key_unchanged") is True for r in baseline_pass),
        "byte_identical_image_count": sum(r.get("decoded_image_byte_identical") is True for r in baseline_pass),
        "overall_pass": all_pass,
        "results": results,
    }
    out_dir = Path(os.environ.get("WO90288_OUTPUT_DIR", os.environ.get("RUNNER_TEMP", "/tmp")))
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "wo90288_ecm_key_regression.json"
    tsv_path = out_dir / "wo90288_ecm_key_regression.tsv"
    json_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    columns = [
        "raw_container_sha256", "raw_container_bytes", "sources",
        "baseline_status", "baseline_selected_key", "baseline_key_candidate_count",
        "baseline_header_score", "baseline_image_sha256", "patched_status",
        "patched_selected_key", "patched_key_candidate_count", "patched_header_score",
        "patched_image_sha256", "selected_key_unchanged", "decoded_image_byte_identical",
        "decoded_sha256_unchanged", "crc_and_metadata_checks_passed", "baseline_error", "patched_error",
    ]
    with tsv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns, delimiter="\t", extrasaction="ignore")
        writer.writeheader()
        for r in results:
            out = dict(r)
            out["sources"] = json.dumps(r["sources"], sort_keys=True)
            writer.writerow(out)
    print(json.dumps({k: v for k, v in summary.items() if k != "results"}, indent=2))
    if not all_pass:
        raise SystemExit("WO90288 ECM-CAN key regression FAILED; see JSON/TSV artifacts")


if __name__ == "__main__":
    main()
