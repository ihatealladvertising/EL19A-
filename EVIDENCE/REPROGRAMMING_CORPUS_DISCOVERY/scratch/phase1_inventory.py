#!/usr/bin/env python3
"""WO90288 Phase 1: batched, resumable file inventory builder.

Reads list.txt (immutable generated snapshot) and stats every entry,
hashing files in bounded batches with a checkpoint so the run is resumable.
Read-only: never modifies source files.
"""
import csv
import gzip
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(r"E:\Nissan Consult\ReproProgramming")
LIST_TXT = ROOT / "list.txt"
OUT_DIR = ROOT / "EVIDENCE" / "REPROGRAMMING_CORPUS_DISCOVERY"
SCRATCH = OUT_DIR / "scratch"
INVENTORY_TSV = OUT_DIR / "repro_file_inventory.tsv"
CHECKPOINT = SCRATCH / "phase1_checkpoint.json"

BATCH_SIZE = 200  # files hashed per batch before checkpoint write


def sha256_file(path: Path):
    h = hashlib.sha256()
    try:
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        return h.hexdigest(), None
    except Exception as e:
        return None, f"hash_error:{type(e).__name__}"


def detect_type(path: Path, is_dir: bool):
    if is_dir:
        return "directory"
    # extension + magic sniff
    ext = path.suffix.lower()
    magic = None
    try:
        with open(path, "rb") as f:
            magic = f.read(16)
    except Exception:
        return "unreadable"
    if magic.startswith(b"PK\x03\x04") or magic.startswith(b"PK\x05\x06"):
        return "zip"
    if magic.startswith(b"7z\xBC\xAF\x27\x1C"):
        return "7z"
    if magic.startswith(b"\x1f\x8b\x08"):
        return "gzip"
    if magic.startswith(b"\xfd7zXZ\x00"):
        return "xz"
    if magic.startswith(b"BZh"):
        return "bzip2"
    if magic.startswith(b"%PDF"):
        return "pdf"
    if magic.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if magic.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if magic.startswith(b"GIF87a") or magic.startswith(b"GIF89a"):
        return "gif"
    if magic.startswith(b"<!DOCTYPE html") or magic.startswith(b"<html"):
        return "html"
    if magic.startswith(b"{") or magic.startswith(b"["):
        return "json_like"
    if magic.startswith(b"\x7fELF"):
        return "elf"
    if magic.startswith(b"MZ"):
        return "pe"
    if ext in (".csv", ".tsv", ".psv"):
        return "delimited_text"
    if ext in (".txt", ".md", ".log", ".readme"):
        return "text"
    if ext == ".xml":
        return "xml"
    if ext == ".json":
        return "json"
    if ext == ".ini" or ext == ".cfg" or ext == ".inf":
        return "ini_cfg"
    if ext == ".dat":
        return "dat"
    if ext == ".bin":
        return "bin"
    if ext == ".pdx":
        return "pdx"
    if ext == ".kwp":
        return "kwp"
    if ext == ".xcal":
        return "xcal"
    if ext == ".ols":
        return "ols"
    if ext == ".a2l":
        return "a2l"
    if ext == ".7z":
        return "7z"
    if ext == ".zip":
        return "zip"
    if ext == ".gz":
        return "gzip"
    if ext == ".xls":
        return "xls"
    return "unknown"


def main():
    SCRATCH.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Load checkpoint if resuming
    processed = {}  # relpath -> inventory row dict
    if CHECKPOINT.exists():
        try:
            with open(CHECKPOINT, "r", encoding="utf-8") as f:
                cp = json.load(f)
            processed = cp.get("processed", {})
            print(f"[checkpoint] resuming with {len(processed)} entries already processed")
        except Exception as e:
            print(f"[checkpoint] could not read checkpoint, starting fresh: {e}")
            processed = {}

    # Read list.txt entries
    entries = []
    with open(LIST_TXT, "r", encoding="utf-8-sig") as f:
        for line in f:
            line = line.rstrip("\n")
            if line.strip() == "":
                continue
            entries.append(line)

    print(f"[phase1] entries in list.txt: {len(entries)}")

    rows = []
    dirs = 0
    files = 0
    inaccessible = 0
    duplicates = set()
    seen = {}
    pending_hash = []  # (relpath, abspath)

    def flush_hash_batch():
        nonlocal pending_hash, hashed_this_batch
        for rel, abspath in pending_hash:
            p = Path(abspath)
            if p.is_dir():
                continue
            digest, err = sha256_file(p)
            row = processed.get(rel, {})
            row["sha256"] = digest
            row["hash_error"] = err
            processed[rel] = row
        pending_hash = []
        hashed_this_batch = 0
        # write checkpoint
        cp = {"processed": processed, "total_entries": len(entries)}
        tmp = CHECKPOINT.with_suffix(".json.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cp, f, indent=1)
        os.replace(tmp, CHECKPOINT)
        print(f"[checkpoint] wrote checkpoint ({len(processed)}/{len(entries)})")

    for idx, rel in enumerate(entries, 1):
        abspath = str(ROOT / rel)
        if rel in seen:
            duplicates.add(rel)
        seen[rel] = seen.get(rel, 0) + 1

        try:
            p = Path(abspath)
            is_dir = p.is_dir()
            st = p.stat()
            ftype = detect_type(p, is_dir)
            size = st.st_size if not is_dir else 0
            mtime = st.st_mtime
            readable = os.access(abspath, os.R_OK)
            status = "ok" if readable else "inaccessible"
            if not readable:
                inaccessible += 1
            row = {
                "record_id": f"WO90288-P1-{idx:07d}",
                "rel_path": rel,
                "abs_path": abspath,
                "entry_type": "directory" if is_dir else "file",
                "detected_type": ftype,
                "extension": p.suffix.lower() if not is_dir else "",
                "bytes": size,
                "mtime": mtime,
                "readable": readable,
                "processing_status": status,
                "sha256": "",
                "hash_error": "",
                "duplicate_of": "",
                "in_list_txt": "yes",
            }
            # reuse existing checkpoint hash if present (avoid re-hash on resume)
            existing = processed.get(rel, {})
            if existing.get("sha256"):
                row["sha256"] = existing["sha256"]
                row["hash_error"] = existing.get("hash_error", "")
            if is_dir:
                dirs += 1
            else:
                files += 1
                if not row["sha256"]:
                    pending_hash.append((rel, abspath))
                    hashed_this_batch += 1
                    if hashed_this_batch >= BATCH_SIZE:
                        flush_hash_batch()
            rows.append(row)
        except FileNotFoundError:
            inaccessible += 1
            rows.append({
                "record_id": f"WO90288-P1-{idx:07d}",
                "rel_path": rel,
                "abs_path": abspath,
                "entry_type": "missing",
                "detected_type": "missing",
                "extension": "",
                "bytes": 0,
                "mtime": "",
                "readable": False,
                "processing_status": "missing",
                "sha256": "",
                "hash_error": "file_not_found",
                "duplicate_of": "",
                "in_list_txt": "yes",
            })
        except Exception as e:
            inaccessible += 1
            rows.append({
                "record_id": f"WO90288-P1-{idx:07d}",
                "rel_path": rel,
                "abs_path": abspath,
                "entry_type": "error",
                "detected_type": "error",
                "extension": "",
                "bytes": 0,
                "mtime": "",
                "readable": False,
                "processing_status": "error",
                "sha256": "",
                "hash_error": f"stat_error:{type(e).__name__}",
                "duplicate_of": "",
                "in_list_txt": "yes",
            })

    # flush remaining
    if pending_hash:
        flush_hash_batch()

    # mark duplicates
    for row in rows:
        if row["rel_path"] in duplicates and row["entry_type"] == "file":
            row["duplicate_of"] = "duplicate_filename"

    # Write TSV
    fieldnames = [
        "record_id", "rel_path", "abs_path", "entry_type", "detected_type",
        "extension", "bytes", "mtime", "readable", "processing_status",
        "sha256", "hash_error", "duplicate_of", "in_list_txt",
    ]
    with open(INVENTORY_TSV, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, delimiter="\t")
        w.writeheader()
        for row in rows:
            w.writerow(row)

    # Independent filesystem reconciliation
    fs_entries = []
    git = str(ROOT / ".git")
    for p in ROOT.rglob("*"):
        sp = str(p)
        if sp == git or sp.startswith(git + os.sep):
            continue
        rel = sp[len(str(ROOT)) + 1:]
        fs_entries.append(rel)

    list_set = set(entries)
    fs_set = set(fs_entries)
    in_list_not_fs = sorted(list_set - fs_set)
    in_fs_not_list = sorted(fs_set - list_set)

    # duplicate filenames (basename) across directories
    basename_map = {}
    for rel in entries:
        base = os.path.basename(rel)
        basename_map.setdefault(base, []).append(rel)
    dup_filenames = {b: paths for b, paths in basename_map.items() if len(paths) > 1}

    summary = {
        "wo_id": "WO90288",
        "phase": 1,
        "list_txt_path": str(LIST_TXT),
        "list_txt_note": "generated snapshot; no user-supplied list.txt was present",
        "list_txt_bytes": (LIST_TXT.stat().st_size if LIST_TXT.exists() else 0),
        "list_txt_sha256": hashlib.sha256(LIST_TXT.read_bytes()).hexdigest() if LIST_TXT.exists() else "",
        "list_txt_line_count": len(entries),
        "entries_in_list_txt": len(entries),
        "actual_filesystem_entries": len(fs_entries),
        "inventory_rows_written": len(rows),
        "directories": dirs,
        "files": files,
        "inaccessible_or_missing": inaccessible,
        "duplicate_paths_in_listing": len(duplicates),
        "duplicate_filenames_across_dirs": len(dup_filenames),
        "in_list_not_on_filesystem": len(in_list_not_fs),
        "on_filesystem_not_in_list": len(in_fs_not_list),
        "inventory_tsv": str(INVENTORY_TSV),
        "checkpoint": str(CHECKPOINT),
    }
    with open(SCRATCH / "phase1_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=1)

    print(json.dumps(summary, indent=1))
    if in_list_not_fs:
        print(f"[warn] {len(in_list_not_fs)} list entries not on filesystem (first 10): {in_list_not_fs[:10]}")
    if in_fs_not_list:
        print(f"[warn] {len(in_fs_not_list)} filesystem entries not in list (first 10): {in_fs_not_list[:10]}")
    if dup_filenames:
        print(f"[info] {len(dup_filenames)} duplicate filenames across directories")


if __name__ == "__main__":
    main()
