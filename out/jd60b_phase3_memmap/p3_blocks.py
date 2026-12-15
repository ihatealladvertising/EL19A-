#!/usr/bin/env python3
"""Phase 3: where do the r9 address-image blocks fall on the documented maps?

Read-only. Uses the Phase 2 record walker and the normalized memory map
(memory_map_normalized.tsv). The runtime internal block base is 0x00400000
(IMMR[ISB]=001); the offset columns of the table are relative to the block base.
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p3_lib as P

rom = P.load_rom()
bl = P.blocks(rom)
regions = P.load_map()

# complete partition check of the two maps
for v in P.VARIANTS:
    rs = sorted([r for r in regions if r["variant"] == v], key=lambda r: r["offset_start_int"])
    assert rs[0]["offset_start_int"] == 0, v
    for a, b in zip(rs, rs[1:]):
        assert a["offset_end_int"] + 1 == b["offset_start_int"], (v, a["region"], b["region"])
    assert rs[-1]["offset_end_int"] == 0x3FFFFF, v

amin = min(b["A"] for b in bl)
amax = max(b["A"] + b["L"] for b in bl)

# contiguous segments
segs = []
cur = None
for b in bl:
    if cur and b["A"] <= cur["end"]:
        cur["end"] = max(cur["end"], b["A"] + b["L"])
        cur["blocks"] += 1
        cur["last_record"] = b["i"]
    else:
        if cur:
            segs.append(cur)
        cur = dict(start=b["A"], end=b["A"] + b["L"], blocks=1,
                   first_record=b["i"], last_record=b["i"])
segs.append(cur)

with (P.OUT / "image_segments.tsv").open("w", encoding="utf-8", newline="\n") as f:
    f.write("segment\tstart_hex\tend_hex\tlength\tblocks\tfirst_record\tlast_record\n")
    for n, s in enumerate(segs, 1):
        f.write("%d\t%s\t%s\t%d\t%d\t%d\t%d\n" % (
            n, P.hexs(s["start"]), P.hexs(s["end"] - 1), s["end"] - s["start"],
            s["blocks"], s["first_record"], s["last_record"]))

# block classification per variant
agg = {v: defaultdict(lambda: dict(blocks=0, bytes=0)) for v in P.VARIANTS}
inside = 0
outside = 0
for b in bl:
    off = b["A"] - P.INTERNAL_BASE
    inblock = 0 <= off < P.INTERNAL_SIZE
    inside += inblock
    outside += (not inblock)
    for v in P.VARIANTS:
        if inblock:
            r = P.region_of_offset(off, regions, v)
            key = (r["region"], r["kind"], r["implemented"], r["offset_start"], r["offset_end"])
        else:
            key = ("OUTSIDE internal 4-Mbyte block", "external (chip-select or other)", "unknown", "", "")
        agg[v][key]["blocks"] += 1
        agg[v][key]["bytes"] += b["L"]

rows_out = []
for v in P.VARIANTS:
    for key, d in sorted(agg[v].items(), key=lambda kv: kv[1]["bytes"], reverse=True):
        rows_out.append(dict(variant=v, region=key[0], kind=key[1], implemented=key[2],
                             offset_start=key[3], offset_end=key[4],
                             blocks=d["blocks"], bytes_covered=d["bytes"]))
with (P.OUT / "blocks_by_region.tsv").open("w", encoding="utf-8", newline="\n") as f:
    cols = ["variant", "region", "kind", "implemented", "offset_start", "offset_end",
            "blocks", "bytes_covered"]
    f.write("\t".join(cols) + "\n")
    for r in rows_out:
        f.write("\t".join(str(r[c]) for c in cols) + "\n")

# record-zone split of block addresses
zone_blocks = Counter()
zone_bytes = Counter()
for b in bl:
    z = P.zone(b["i"])
    zone_blocks[z] += 1
    zone_bytes[z] += b["L"]

res = dict(
    blocks=len(bl),
    min_A_hex=P.hexs(amin), max_A_hex=P.hexs(max(b["A"] for b in bl)),
    max_end_hex=P.hexs(amax), span_bytes=amax - amin,
    internal_base_hex=P.hexs(P.INTERNAL_BASE),
    blocks_inside_internal_block=inside,
    blocks_outside_internal_block=outside,
    blocks_outside_internal_block_pct=round(100.0 * outside / len(bl), 4),
    segment_count=len(segs),
    segments=[dict(start_hex=P.hexs(s["start"]), end_hex=P.hexs(s["end"] - 1),
                   length=s["end"] - s["start"], blocks=s["blocks"],
                   first_record=s["first_record"], last_record=s["last_record"]) for s in segs],
    blocks_by_region=rows_out,
    zone_blocks=dict(zone_blocks), zone_bytes=dict(zone_bytes),
    first_block_hex=P.hexs(amin),
    first_block_offset_from_internal_base_hex=P.hexs(amin - P.INTERNAL_BASE),
    note=("classification uses IMMR[ISB]=001 base 0x00400000; offset columns of "
          "memory_map_normalized.tsv are the manual addresses with ISB=000"),
)
P.dump("blocks.json", res)
print(json.dumps({k: v for k, v in res.items() if k not in ("segments", "blocks_by_region")}, indent=1))
for r in rows_out:
    if r["bytes_covered"]:
        print("%-13s %-52s %4d blocks %7d bytes" % (
            r["variant"], r["region"], r["blocks"], r["bytes_covered"]))
