#!/usr/bin/env python3
"""WO90288 Phase 2: readable metadata extraction.

Builds:
  repro_readable_source_register.tsv   — every readable source: path, sha256, encoding, delimiter, headers, row count, classification
  repro_metadata_records.tsv.gz        — row-level records: source path, row number, headers (JSON), raw values (JSON)

Read-only. No DAT decode / ROM scan. Reuses nothing (out/jd60b_repro_csv_xref/ does not exist).
"""
import csv
import gzip
import hashlib
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(r"E:\Nissan Consult\ReproProgramming")
LIST_TXT = ROOT / "list.txt"
OUT_DIR = ROOT / "EVIDENCE" / "REPROGRAMMING_CORPUS_DISCOVERY"
SCRATCH = OUT_DIR / "scratch"
REGISTER_TSV = OUT_DIR / "repro_readable_source_register.tsv"
RECORDS_GZ = OUT_DIR / "repro_metadata_records.tsv.gz"

MAX_READ_BYTES = 200_000_000   # cap for full text read / record extraction
RECORD_EXTRACT_MAX_BYTES = 50_000_000  # cap for row-level record extraction

TEXT_EXTS = {
    ".csv", ".tsv", ".psv", ".txt", ".md", ".log", ".readme",
    ".xml", ".json", ".jsonl", ".ini", ".cfg", ".inf", ".html", ".htm",
    ".xcal", ".a2l", ".ols",
}
# files with these extensions are candidate readable even if not in TEXT_EXTS (sniffed)


def sha256_file(path: Path):
    h = hashlib.sha256()
    try:
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        return h.hexdigest(), None
    except Exception as e:
        return None, f"hash_error:{type(e).__name__}"


def read_head(path: Path, n: int = 4096):
    try:
        with open(path, "rb") as f:
            return f.read(n), None
    except Exception as e:
        return None, f"read_error:{type(e).__name__}"


def is_binary(data: bytes) -> bool:
    if b"\x00" in data:
        return True
    # ratio of non-printable (excluding common whitespace)
    if not data:
        return False
    printable = sum(1 for b in data if b in (9, 10, 13) or 32 <= b < 127)
    return printable / len(data) < 0.85


def detect_encoding(path: Path):
    """Try utf-8-sig, utf-8, then latin-1/cp1252 fallback. Returns (encoding, confidence_note)."""
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "utf-8"):
        try:
            raw.decode(enc)
            return enc, "decoded_ok"
        except UnicodeDecodeError:
            continue
    # latin-1 always decodes; cp1252 may fail on some bytes
    try:
        raw.decode("cp1252")
        return "cp1252", "fallback_cp1252"
    except UnicodeDecodeError:
        return "latin-1", "fallback_latin1"


def detect_delimiter(header_line: str):
    candidates = {"\t": header_line.count("\t"), ",": header_line.count(","),
                  "|": header_line.count("|"), ";": header_line.count(";")}
    best = max(candidates, key=candidates.get)
    return best if candidates[best] > 0 else None


def classify(path: Path, head: bytes, encoding: str):
    ext = path.suffix.lower()
    if head is None:
        return "unreadable"
    if ext in (".csv", ".tsv", ".psv"):
        return "delimited_text"
    if ext == ".xml":
        return "xml"
    if ext == ".json":
        return "json"
    if ext == ".jsonl":
        return "jsonl"
    if ext in (".ini", ".cfg", ".inf"):
        return "ini_cfg"
    if ext in (".html", ".htm"):
        return "html"
    if ext in (".txt", ".md", ".log", ".readme"):
        return "text"
    if ext == ".xcal":
        return "xcal"
    if ext == ".a2l":
        return "a2l"
    if ext == ".ols":
        return "ols"
    # sniff by content
    text = head.decode(encoding, errors="replace")[:2000]
    if text.lstrip().startswith("{") or text.lstrip().startswith("["):
        return "json_like"
    if "<" in text and (">" in text):
        return "xml_like"
    if re.search(r"[\t,|;]", text.splitlines()[0] if text.splitlines() else ""):
        return "delimited_like"
    return "text"


def extract_delimited_rows(path, encoding, delimiter, max_bytes):
    records = []
    try:
        with open(path, "r", encoding=encoding, errors="replace", newline="") as f:
            reader = csv.reader(f, delimiter=delimiter)
            headers = None
            row_num = 0
            bytes_read = 0
            for row in reader:
                row_num += 1
                if headers is None:
                    headers = [h.strip() for h in row]
                    continue
                if len(row) != len(headers):
                    records.append({
                        "row_number": row_num,
                        "malformed": True,
                        "expected_cols": len(headers),
                        "actual_cols": len(row),
                        "raw_values": row,
                    })
                else:
                    records.append({
                        "row_number": row_num,
                        "malformed": False,
                        "raw_values": row,
                    })
                # rough byte tracking
                bytes_read += len("\t".join(row).encode(encoding, errors="replace")) + 1
                if bytes_read > max_bytes:
                    records.append({"row_number": row_num + 1, "truncated": True,
                                    "note": f"record extraction stopped at {max_bytes} bytes"})
                    break
        return headers, records
    except Exception as e:
        return None, [{"row_number": 0, "extraction_error": f"{type(e).__name__}: {e}"}]


def extract_json_rows(path, encoding, max_bytes):
    records = []
    try:
        text = path.read_text(encoding=encoding, errors="replace")
        data = json.loads(text)
        if isinstance(data, list):
            headers = None
            if data and isinstance(data[0], dict):
                headers = list(data[0].keys())
            for i, item in enumerate(data):
                if isinstance(item, dict):
                    records.append({"row_number": i + 1, "malformed": False,
                                    "headers": headers, "raw_values": [item.get(h) for h in headers] if headers else [item]})
                else:
                    records.append({"row_number": i + 1, "malformed": False,
                                    "headers": ["value"], "raw_values": [item]})
        elif isinstance(data, dict):
            headers = list(data.keys())
            records.append({"row_number": 1, "malformed": False, "headers": headers,
                            "raw_values": [data.get(h) for h in headers]})
        else:
            records.append({"row_number": 1, "malformed": False, "headers": ["value"],
                            "raw_values": [data]})
        return headers, records
    except Exception as e:
        return None, [{"row_number": 0, "extraction_error": f"{type(e).__name__}: {e}"}]


def extract_jsonl_rows(path, encoding, max_bytes):
    records = []
    headers = None
    try:
        with open(path, "r", encoding=encoding, errors="replace") as f:
            for i, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError:
                    records.append({"row_number": i, "malformed": True,
                                    "raw_values": [line], "note": "json_parse_error"})
                    continue
                if headers is None and isinstance(obj, dict):
                    headers = list(obj.keys())
                if isinstance(obj, dict):
                    records.append({"row_number": i, "malformed": False, "headers": headers,
                                    "raw_values": [obj.get(h) for h in headers] if headers else [obj]})
                else:
                    records.append({"row_number": i, "malformed": False, "headers": ["value"],
                                    "raw_values": [obj]})
                if i > 0 and i * 200 > max_bytes:
                    records.append({"row_number": i + 1, "truncated": True,
                                    "note": f"record extraction stopped near byte cap {max_bytes}"})
                    break
        return headers, records
    except Exception as e:
        return None, [{"row_number": 0, "extraction_error": f"{type(e).__name__}: {e}"}]


def extract_xml_rows(path, encoding, max_bytes):
    # Lightweight: register XML but don't fully parse tables (schema varies); capture table/storageaddress refs.
    records = []
    table_refs = []
    try:
        text = path.read_text(encoding=encoding, errors="replace")
        for m in re.finditer(r'<table[^>]+name="([^"]*)"[^>]*storageaddress="([^"]*)"', text):
            table_refs.append({"name": m.group(1), "storageaddress": m.group(2)})
        records.append({"row_number": 1, "malformed": False, "headers": ["table_refs"],
                        "raw_values": [json.dumps(table_refs, )]})
        return ["table_refs"], records
    except Exception as e:
        return None, [{"row_number": 0, "extraction_error": f"{type(e).__name__}: {e}"}]


def extract_text_rows(path, encoding, max_bytes):
    # Treat each non-empty line as a record; no fixed schema.
    records = []
    try:
        with open(path, "r", encoding=encoding, errors="replace") as f:
            for i, line in enumerate(f, 1):
                line = line.rstrip("\n").rstrip("\r")
                if line.strip() == "":
                    continue
                records.append({"row_number": i, "malformed": False,
                                "headers": ["line"], "raw_values": [line]})
                if i * (len(line) + 2) > max_bytes:
                    records.append({"row_number": i + 1, "truncated": True,
                                    "note": f"record extraction stopped near byte cap {max_bytes}"})
                    break
        return ["line"], records
    except Exception as e:
        return None, [{"row_number": 0, "extraction_error": f"{type(e).__name__}: {e}"}]


def main():
    SCRATCH.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    entries = []
    with open(LIST_TXT, "r", encoding="utf-8-sig") as f:
        for line in f:
            line = line.rstrip("\n")
            if line.strip():
                entries.append(line)

    print(f"[phase2] entries in list.txt: {len(entries)}")

    register_rows = []
    all_records = []  # list of dicts for metadata_records
    readable_count = 0
    binary_count = 0
    unreadable_count = 0
    record_files = 0
    total_records = 0

    # duplicate filename detection
    basename_map = {}
    for rel in entries:
        base = os.path.basename(rel)
        basename_map.setdefault(base, []).append(rel)
    duplicate_basenames = {b: paths for b, paths in basename_map.items() if len(paths) > 1}

    for idx, rel in enumerate(entries, 1):
        abspath = str(ROOT / rel)
        p = Path(abspath)
        if p.is_dir():
            continue
        try:
            st = p.stat()
            size = st.st_size
        except Exception as e:
            unreadable_count += 1
            register_rows.append({
                "record_id": f"WO90288-P2-{idx:07d}",
                "rel_path": rel,
                "abs_path": abspath,
                "entry_type": "file",
                "readable": False,
                "classification": "inaccessible",
                "encoding": "",
                "delimiter": "",
                "headers": "",
                "header_count": 0,
                "row_count": 0,
                "bytes": 0,
                "sha256": "",
                "hash_error": f"stat_error:{type(e).__name__}",
                "is_duplicate_basename": rel in duplicate_basenames and len(duplicate_basenames[os.path.basename(rel)]) > 1,
                "duplicate_group_size": len(duplicate_basenames.get(os.path.basename(rel), [])),
                "record_extraction": "skipped",
                "notes": "inaccessible",
            })
            continue

        digest, hash_err = sha256_file(p)
        head_raw, head_err = read_head(p, 4096)
        if head_err or head_raw is None:
            unreadable_count += 1
            register_rows.append({
                "record_id": f"WO90288-P2-{idx:07d}", "rel_path": rel, "abs_path": abspath,
                "entry_type": "file", "readable": False, "classification": "unreadable",
                "encoding": "", "delimiter": "", "headers": "", "header_count": 0,
                "row_count": 0, "bytes": size, "sha256": digest or "",
                "hash_error": hash_err or head_err, "is_duplicate_basename": False,
                "duplicate_group_size": 1, "record_extraction": "skipped", "notes": head_err or "unreadable",
            })
            continue

        binary = is_binary(head_raw)
        if binary:
            binary_count += 1
            register_rows.append({
                "record_id": f"WO90288-P2-{idx:07d}", "rel_path": rel, "abs_path": abspath,
                "entry_type": "file", "readable": False, "classification": "binary",
                "encoding": "", "delimiter": "", "headers": "", "header_count": 0,
                "row_count": 0, "bytes": size, "sha256": digest,
                "hash_error": "", "is_duplicate_basename": rel in duplicate_basenames and len(duplicate_basenames[os.path.basename(rel)]) > 1,
                "duplicate_group_size": len(duplicate_basenames.get(os.path.basename(rel), [])),
                "record_extraction": "skipped", "notes": "binary (null byte or low printable ratio)",
            })
            continue

        readable_count += 1
        encoding, enc_note = detect_encoding(p)
        classification = classify(p, head_raw, encoding)
        delimiter = ""
        headers = ""
        header_count = 0
        row_count = 0
        record_extraction = "skipped"
        notes = enc_note

        # Only attempt record extraction for structured/small-enough text files
        if size <= RECORD_EXTRACT_MAX_BYTES and classification in (
            "delimited_text", "delimited_like", "json", "jsonl", "xml", "xml_like", "json_like", "text", "ini_cfg", "html", "xcal", "a2l", "ols"
        ):
            try:
                text_sample = p.read_text(encoding=encoding, errors="replace")
                lines = text_sample.splitlines()
                row_count = len([l for l in lines if l.strip() != ""])
            except Exception:
                row_count = 0
            if classification in ("delimited_text", "delimited_like"):
                try:
                    with open(p, "r", encoding=encoding, errors="replace", newline="") as f:
                        first = f.readline()
                    delimiter = detect_delimiter(first) or ""
                    hdrs, recs = extract_delimited_rows(p, encoding, delimiter, RECORD_EXTRACT_MAX_BYTES)
                    headers = "\t".join(hdrs) if hdrs else ""
                    header_count = len(hdrs) if hdrs else 0
                    record_extraction = "delimited"
                    notes += f"; delimited_delimiter={repr(delimiter)}"
                except Exception as e:
                    notes += f"; delimited_extract_error:{type(e).__name__}"
            elif classification in ("json", "json_like"):
                hdrs, recs = extract_json_rows(p, encoding, RECORD_EXTRACT_MAX_BYTES)
                headers = "\t".join(hdrs) if hdrs else ""
                header_count = len(hdrs) if hdrs else 0
                record_extraction = "json"
            elif classification == "jsonl":
                hdrs, recs = extract_jsonl_rows(p, encoding, RECORD_EXTRACT_MAX_BYTES)
                headers = "\t".join(hdrs) if hdrs else ""
                header_count = len(hdrs) if hdrs else 0
                record_extraction = "jsonl"
            elif classification in ("xml", "xml_like"):
                hdrs, recs = extract_xml_rows(p, encoding, RECORD_EXTRACT_MAX_BYTES)
                headers = "\t".join(hdrs) if hdrs else ""
                header_count = len(hdrs) if hdrs else 0
                record_extraction = "xml_table_refs"
            else:
                hdrs, recs = extract_text_rows(p, encoding, RECORD_EXTRACT_MAX_BYTES)
                headers = "\t".join(hdrs) if hdrs else ""
                header_count = len(hdrs) if hdrs else 0
                record_extraction = "text_lines"

            # Write records with source provenance
            source_sha = digest
            for rec in recs:
                all_records.append({
                    "source_path": abspath,
                    "rel_path": rel,
                    "source_sha256": source_sha,
                    "row_number": rec.get("row_number", 0),
                    "headers": json.dumps(rec.get("headers", [])),
                    "raw_values": json.dumps(rec.get("raw_values", [])),
                    "malformed": rec.get("malformed", False),
                    "truncated": rec.get("truncated", False),
                    "extraction_error": rec.get("extraction_error", ""),
                    "note": rec.get("note", ""),
                })
                total_records += 1
            record_files += 1

        # header row count for register
        if not headers and row_count == 0:
            try:
                with open(p, "r", encoding=encoding, errors="replace") as f:
                    row_count = sum(1 for _ in f)
            except Exception:
                row_count = 0

        register_rows.append({
            "record_id": f"WO90288-P2-{idx:07d}",
            "rel_path": rel,
            "abs_path": abspath,
            "entry_type": "file",
            "readable": True,
            "classification": classification,
            "encoding": encoding,
            "delimiter": delimiter,
            "headers": headers,
            "header_count": header_count,
            "row_count": row_count,
            "bytes": size,
            "sha256": digest,
            "hash_error": hash_err or "",
            "is_duplicate_basename": rel in duplicate_basenames and len(duplicate_basenames[os.path.basename(rel)]) > 1,
            "duplicate_group_size": len(duplicate_basenames.get(os.path.basename(rel), [])),
            "record_extraction": record_extraction,
            "notes": notes,
        })

    # Write register TSV
    reg_fields = [
        "record_id", "rel_path", "abs_path", "entry_type", "readable", "classification",
        "encoding", "delimiter", "headers", "header_count", "row_count", "bytes",
        "sha256", "hash_error", "is_duplicate_basename", "duplicate_group_size",
        "record_extraction", "notes",
    ]
    with open(REGISTER_TSV, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=reg_fields, delimiter="\t")
        w.writeheader()
        for r in register_rows:
            w.writerow(r)

    # Write metadata records gzipped TSV
    rec_fields = [
        "source_path", "rel_path", "source_sha256", "row_number", "headers",
        "raw_values", "malformed", "truncated", "extraction_error", "note",
    ]
    with gzip.open(RECORDS_GZ, "wt", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rec_fields, delimiter="\t")
        w.writeheader()
        for r in all_records:
            w.writerow(r)

    summary = {
        "wo_id": "WO90288",
        "phase": 2,
        "entries_in_list_txt": len(entries),
        "readable_files": readable_count,
        "binary_files": binary_count,
        "unreadable_files": unreadable_count,
        "duplicate_basename_groups": len(duplicate_basenames),
        "record_extraction_files": record_files,
        "total_metadata_records": total_records,
        "register_tsv": str(REGISTER_TSV),
        "records_gz": str(RECORDS_GZ),
        "max_read_bytes": MAX_READ_BYTES,
        "record_extract_max_bytes": RECORD_EXTRACT_MAX_BYTES,
    }
    with open(SCRATCH / "phase2_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
