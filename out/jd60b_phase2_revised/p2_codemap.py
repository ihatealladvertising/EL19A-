#!/usr/bin/env python3
"""Phase 2: coarse code/data map of the JD60B record set.

Read-only. For each 60-byte record, scores the 12 words of payload[4:52] by
the share of words whose top 6 bits fall in the common PowerPC opcode set used
in Phase 1. A record is called code-like when 10 or more of its 12 words are in
that set. Results are grouped in blocks of 250 records.

This is a heuristic map, not a code/data proof. The label is "code-like" on
purpose.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p2_lib as L

rom = L.load_rom()
recs = L.walk(rom)
out = L.outdir()
COMMON = set(range(14, 24)) | set(range(31, 48))
body = [(i, o, l) for i, (o, l) in enumerate(recs) if l == 60]

per = []
for i, o, l in body:
    chunk = L.payload(rom, o, l)[4:52]
    words = [int.from_bytes(chunk[k:k + 4], "big") for k in range(0, 48, 4)]
    hits = sum(1 for w in words if (w >> 26) in COMMON)
    per.append((i, hits, len(words)))

BLOCK = 250
rows = []
for b in range(0, len(per), BLOCK):
    part = per[b:b + BLOCK]
    code_like = sum(1 for _, h, n in part if h >= 10)
    rows.append({
        "record_start": part[0][0], "record_end": part[-1][0],
        "records": len(part),
        "code_like_records": code_like,
        "code_like_pct": L.rate(code_like, len(part)),
        "mean_word_hits": round(sum(h for _, h, _ in part) / len(part), 3),
    })

with (out / "code_data_map.tsv").open("w", encoding="utf-8", newline="\n") as f:
    cols = list(rows[0].keys())
    f.write("\t".join(cols) + "\n")
    for r in rows:
        f.write("\t".join(str(r[c]) for c in cols) + "\n")

# two-state summary: blocks with >= 70 % code-like records vs the rest
code_blocks = [r for r in rows if r["code_like_pct"] >= 70.0]
data_blocks = [r for r in rows if r["code_like_pct"] < 30.0]
summary = {
    "block_size_records": BLOCK,
    "blocks": len(rows),
    "code_like_blocks_ge_70pct": len(code_blocks),
    "data_like_blocks_lt_30pct": len(data_blocks),
    "mid_blocks": len(rows) - len(code_blocks) - len(data_blocks),
    "first_record_with_code_like_below_50_in_last_quarter": None,
}
L.dump(out / "raw" / "code_data_map.json", {"rows": rows, "summary": summary})
print(json.dumps(summary, indent=1))
for r in rows:
    print("%6d-%6d  code_like %6.2f%%  mean_word_hits %.2f" % (
        r["record_start"], r["record_end"], r["code_like_pct"], r["mean_word_hits"]))
