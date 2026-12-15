#!/usr/bin/env python3
"""Phase 2 / Priority F: cross-file correlation with the 19 sibling DAT files.

Read-only. Compares container rules, identifier layout, string content and byte
content. The output keeps these categories separate:

  container format | software family | processor architecture |
  application code | calibration data | exact firmware revision

No category is inferred from another.
"""
import hashlib
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p2_lib as L

rom = L.load_rom()
recs = L.walk(rom)
out = L.outdir()
dats = L.load_dats()

# 16-byte window fingerprints from the JD60B payload bytes
r1 = (out / "reconstructed" / "r1_payload54.bin").read_bytes()
rom_windows = {hashlib.blake2b(r1[i:i + 16], digest_size=8).digest()
               for i in range(0, len(r1) - 15, 16)}
print("ROM 16-byte windows sampled:", len(rom_windows))


def walk_check(b):
    """Walk with length rule and checksum. Returns count and failure point."""
    off = 0
    ok = 0
    while off + 5 <= len(b):
        ln = (b[off] & 0x3F) + 4
        if off + ln > len(b):
            break
        if (sum(b[off:off + ln - 1]) & 0xFF) != b[off + ln - 1]:
            break
        ok += 1
        off += ln
    return ok, off


rows = []
detail = {}
for name in sorted(dats):
    b = dats[name]
    h = L.hashes(b)
    valid, stop = walk_check(b)
    # 16-byte window overlap, linear stride, all positions
    hits = 0
    total = 0
    for i in range(0, len(b) - 15, 16):
        total += 1
        if hashlib.blake2b(b[i:i + 16], digest_size=8).digest() in rom_windows:
            hits += 1
    # bytes 0..67 comparison with the JD60B identifier block
    same_prefix = 0
    for i in range(min(67, len(b))):
        same_prefix += b[i] == rom[i]
    entry = {
        "file": name, "size": h["size"], "sha256_16": h["sha256"][:16],
        "container_records_valid": valid, "container_stop_offset": stop,
        "container_bytes_matched_pct": L.rate(stop, h["size"]),
        "first_3_records_match_jd60b_bytes": "yes" if valid >= 3 else "no",
        "identical_bytes_in_first_67": same_prefix,
        "shared_16byte_windows": hits, "windows_sampled": total,
        "shared_window_pct": L.rate(hits, total),
        "entropy": L.entropy_bytes(b[:65536]),
        "first_80_bytes_hex": b[:80].hex(),
    }
    rows.append(entry)
    detail[name] = entry

cols = ["file", "size", "sha256_16", "container_records_valid", "container_stop_offset",
        "container_bytes_matched_pct", "first_3_records_match_jd60b_bytes",
        "identical_bytes_in_first_67", "shared_16byte_windows", "windows_sampled",
        "shared_window_pct", "entropy"]
with (out / "cross_file_correlations.tsv").open("w", encoding="utf-8", newline="\n") as f:
    f.write("\t".join(cols) + "\n")
    for r in rows:
        f.write("\t".join(str(r[c]) for c in cols) + "\n")

# family test: do the DAT identifier records use the same field layout?
ident = {}
for name in sorted(dats):
    b = dats[name]
    if len(b) < 67:
        continue
    rec0 = b[0:37]
    rec1_len = (b[37] & 0x3F) + 4
    rec1 = b[37:37 + rec1_len]
    rec2_len = (b[37 + rec1_len] & 0x3F) + 4
    rec2 = b[37 + rec1_len:37 + rec1_len + rec2_len]
    ident[name] = {
        "record0_field_hex": rec0[1:5].hex(),
        "record0_ascii": L.printable(rec0[3:]),
        "record1_len": rec1_len, "record1_field_hex": rec1[1:5].hex(),
        "record1_text": L.printable(rec1[5:-1]),
        "record2_len": rec2_len, "record2_field_hex": rec2[1:5].hex(),
        "record2_text": L.printable(rec2[5:-1]),
    }

L.dump(out / "raw" / "crossfile.json", {
    "input": {"path": str(L.ROM_PATH), **L.hashes(rom)},
    "dat_archive": str(L.ZIP_PATH),
    "dat_count": len(dats),
    "files": detail,
    "identifier_records": ident,
    "jd60b_identifier_bytes_hex": rom[:100].hex(),
})
print("files", len(dats))
for r in rows:
    print("%-22s %8d valid=%2d stop=%6d shared=%d/%d" % (
        r["file"], r["size"], r["container_records_valid"],
        r["container_stop_offset"], r["shared_16byte_windows"], r["windows_sampled"]))
