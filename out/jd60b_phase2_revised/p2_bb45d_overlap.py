#!/usr/bin/env python3
"""Phase 2 / Priority F: byte overlap between JD60B payloads and 23710BB45D.dat.

Read-only. Builds a 16-byte window index over the JD60B payload reconstruction
(r1) and scans 23710BB45D.dat at every byte position.

Two classes of hit are counted separately:

  - uninformative: the 16-byte window has fewer than 5 distinct byte values
    (zero fill, 0xFF fill, a short repeating pattern). These match by chance
    in any two files with fill regions.
  - informative: the window has 5 or more distinct byte values.

Every hit is verified by an exact 16-byte compare. Informative hits are merged
into runs of consecutive bytes.
"""
import sys
import zlib
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p2_lib as L

rom = L.load_rom()
recs = L.walk(rom)
out = L.outdir()
dats = L.load_dats()
r1 = (out / "reconstructed" / "r1_payload54.bin").read_bytes()
body = [(i, o, l) for i, (o, l) in enumerate(recs) if l == 60]


def rec_of_stream(pos):
    return body[pos // 54][0]


def informative(w):
    return len(set(w)) >= 5


idx = {}
for i in range(0, len(r1) - 15):
    w = r1[i:i + 16]
    if informative(w):
        idx.setdefault(zlib.crc32(w), i)
print("informative index entries", len(idx))

target = "23710BB45D.dat"
b = dats[target]
hits = []
uninf = 0
for i in range(0, len(b) - 15):
    w = b[i:i + 16]
    j = idx.get(zlib.crc32(w))
    if j is not None and r1[j:j + 16] == w:
        hits.append((i, j))
    elif len(set(w)) < 5 and w in (b"\x00" * 16, b"\xff" * 16):
        # count the fill-window matches separately, without indexing them
        if w in r1:
            uninf += 1
print("informative hits", len(hits), "fill-window positions", uninf)

runs = []
for i, j in hits:
    if runs and i == runs[-1][0] + runs[-1][2] and j == runs[-1][1] + runs[-1][2]:
        runs[-1][2] += 1
    else:
        runs.append([i, j, 1])
runs = [r for r in runs if r[2] >= 1]
runs_bytes = [[i, j, ln + 15] for i, j, ln in runs]
covered_datset = set()
covered_romset = set()
for i, j, ln in runs_bytes:
    covered_datset.update(range(i, i + ln))
    covered_romset.update(range(j, j + ln))
print("informative runs", len(runs_bytes),
      "longest", max((r[2] for r in runs_bytes), default=0),
      "dat bytes", len(covered_datset), "rom bytes", len(covered_romset))

bucket = Counter(i // 100000 for i, _, _ in runs_bytes)
rom_rec_spread = Counter()
for i, j, ln in runs_bytes:
    rom_rec_spread[rec_of_stream(j) // 2000] += ln

with (out / "bb45d_overlap_runs.tsv").open("w", encoding="utf-8", newline="\n") as f:
    f.write("dat_offset\tdat_offset_hex\tr1_stream_offset\tlength\tjd60b_record_index_start\t"
            "jd60b_record_index_end\tcontent_hex\n")
    for i, j, ln in runs_bytes:
        f.write("%d\t0x%X\t%d\t%d\t%d\t%d\t%s\n" % (
            i, i, j, ln, rec_of_stream(j), rec_of_stream(min(j + ln - 1, len(r1) - 1)),
            b[i:i + ln].hex()))

len_buckets = Counter()
for _, _, ln in runs_bytes:
    if ln >= 48:
        len_buckets["48_or_more"] += 1
    elif ln >= 32:
        len_buckets["32_47"] += 1
    elif ln >= 24:
        len_buckets["24_31"] += 1
    elif ln >= 16:
        len_buckets["16_23"] += 1
    else:
        len_buckets["under_16"] += 1
long_runs = [r for r in runs_bytes if r[2] >= 32]
long_rom = set()
long_dat = set()
for i, j, ln in long_runs:
    long_rom.update(range(j, j + ln))
    long_dat.update(range(i, i + ln))
# records whose 48-byte body is mostly present in the DAT
rec_cov = Counter()
for i, j, ln in long_runs:
    for pos in range(j, j + ln):
        rec_cov[pos // 54] += 1
records_ge_32 = sum(1 for v in rec_cov.values() if v >= 32)
records_ge_48 = sum(1 for v in rec_cov.values() if v >= 48)

L.dump(out / "raw" / "bb45d_overlap.json", {
    "file": target, "file_size": len(b), "r1_size": len(r1),
    "informative_definition": "16-byte window with >= 5 distinct byte values",
    "informative_index_entries": len(idx),
    "informative_hits": len(hits),
    "fill_window_hits_zero_or_ff": uninf,
    "informative_runs": len(runs_bytes),
    "longest_run": max((r[2] for r in runs_bytes), default=0),
    "run_length_buckets": dict(len_buckets),
    "dat_bytes_covered": len(covered_datset),
    "rom_bytes_covered": len(covered_romset),
    "rom_bytes_covered_pct": L.rate(len(covered_romset), len(r1)),
    "runs_ge_32": len(long_runs),
    "rom_bytes_in_runs_ge_32": len(long_rom),
    "dat_bytes_in_runs_ge_32": len(long_dat),
    "jd60b_records_with_ge_32_matched_bytes": records_ge_32,
    "jd60b_records_with_48_matched_bytes": records_ge_48,
    "dat_offset_100k_buckets": {str(k * 100000): v for k, v in sorted(bucket.items())},
    "jd60b_record_buckets_of_2000": {str(k * 2000): v for k, v in sorted(rom_rec_spread.items())},
    "note": "crc32 is only a lookup key; every counted hit is confirmed by a 16-byte exact compare",
})
print("run length buckets", dict(len_buckets))
print("runs >= 32:", len(long_runs), "rom bytes", len(long_rom),
      "records with >=32 matched", records_ge_32, "records with 48", records_ge_48)
print("dat offset buckets:", sorted(bucket.items()))
print("jd60b record buckets:", sorted(rom_rec_spread.items()))
