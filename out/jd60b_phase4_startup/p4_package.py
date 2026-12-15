#!/usr/bin/env python3
"""Phase 4: what the records of the r9 programming package are."""
import csv
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p4_lib as P

rom = P.load_rom()
bl = P.blocks(rom)
trace = []
with (P.P2 / "reconstructed/traceability/r9_addr24_trace.tsv").open(encoding="utf-8") as f:
    for x in csv.DictReader(f, delimiter="\t"):
        trace.append(x)
assert len(trace) == len(bl) == 21302

lens = Counter(b["L"] for b in bl)
rlens = Counter(b.get("l") for b in bl)
# ordering
strict = all(b["A"] > a["A"] for a, b in zip(bl, bl[1:]))
cont = sum(1 for a, b in zip(bl, bl[1:]) if b["A"] == a["A"] + a["L"])
gapsteps = [(a, b) for a, b in zip(bl, bl[1:]) if b["A"] > a["A"] + a["L"]]
overlap = [(a, b) for a, b in zip(bl, bl[1:]) if b["A"] < a["A"] + a["L"]]

# segments (same rule as p4_segments.py)
segs = []
for b in bl:
    if not segs or b["A"] != segs[-1]["end"]:
        segs.append(dict(start=b["A"], end=b["A"] + b["L"], blocks=[b]))
    else:
        segs[-1]["end"] = b["A"] + b["L"]
        segs[-1]["blocks"].append(b)
seg_ends = {s["end"] for s in segs[:-1]}
short = []
for b in bl:
    if b["L"] != 48:
        short.append(dict(record=b["i"], address=P.hexs(b["A"], 6), body_length=b["L"],
                          record_length=b.get("l"), body_end=P.hexs(b["A"] + b["L"], 6),
                          at_segment_end=str((b["A"] + b["L"]) in seg_ends or b["i"] == bl[-1]["i"]),
                          valid_source=str(P.valid_source(b)),
                          first_bytes=b["body"][:8].hex()))
short_rows = short
P.write_tsv("short_records.tsv", list(short_rows[0].keys()), short_rows)

# address jumps between records
jump_rows = []
for k, (a, b) in enumerate(gapsteps, start=1):
    jump_rows.append(dict(jump=k, after_record=a["i"], before_record=b["i"],
                          gap_start=P.hexs(a["A"] + a["L"], 6), gap_end=P.hexs(b["A"], 6),
                          gap_length=b["A"] - (a["A"] + a["L"])))
P.write_tsv("record_address_jumps.tsv", ["jump", "after_record", "before_record", "gap_start",
                                          "gap_end", "gap_length"], jump_rows)

# coverage vs span
span_start, span_end = 0x480000, 0x87C9E4
covered = sum(b["L"] for b in bl)
gbytes = span_end - span_start - covered
refs = P.refs_from_stream()
bt = P.branch_targets(bl, valid_only=True)
covset = set()
for b in bl:
    for a in range(b["A"], b["A"] + b["L"]):
        covset.add(a)


def cls(a):
    if a in covset:
        return "covered"
    if span_start <= a < span_end:
        return "gap_in_span"
    return "outside_span"


ref_cls = Counter(cls(r["addr"]) for r in refs)
bt_cls = Counter(cls(t["target"]) for t in bt)
bt_gap = [dict(here=P.hexs(t["here"], 6), target=P.hexs(t["target"], 6), op=t["op"],
               block=P.hexs(t["block"]["A"], 6)) for t in bt if cls(t["target"]) != "covered"]
refs_big = [r for r in refs if 0x5B5EA4 <= r["addr"] < 0x840000]

# per-record classification by region
n_int = sum(1 for b in bl if b["A"] < 0x800000)
n_ext = len(bl) - n_int
out = dict(
    record_count_total=21303,
    record_count_total_note="1 header/identifier record (JD60B) plus 21302 body blocks (Phase 2)",
    block_records=len(bl),
    body_length_max=48,
    record_length_max=60,
    body_length_hist={str(k): v for k, v in sorted(lens.items())},
    record_length_hist={str(k): v for k, v in sorted(rlens.items())},
    addresses_strictly_increasing=strict,
    consecutive_address_steps=cont,
    gap_jumps=len(gapsteps),
    overlaps=len(overlap),
    covered_bytes=covered,
    span_bytes=span_end - span_start,
    coverage_pct="%.2f" % (100.0 * covered / (span_end - span_start)),
    gap_bytes=gbytes,
    segments=len(segs),
    blocks_flash_window=n_int,
    blocks_ext_840000=n_ext,
    records_flash_window=sum(b["L"] for b in bl if b["A"] < 0x800000),
    records_ext_840000=sum(b["L"] for b in bl if b["A"] >= 0x840000),
    short_records=short_rows,
    short_records_at_segment_end=sum(1 for r in short_rows if r["at_segment_end"] == "True"),
    refs_by_class=dict(ref_cls),
    refs_into_big_gap_5B5EA4_840000=len(refs_big),
    valid_branch_targets_total=len(bt),
    valid_branch_targets_by_class=dict(bt_cls),
    valid_branch_targets_not_covered=bt_gap,
)
P.dump("package.json", out)
print("blocks:", len(bl), "lengths:", dict(lens))
print("strict:", strict, "contiguous steps:", cont, "gap jumps:", len(gapsteps), "overlaps:", len(overlap))
print("covered:", covered, "span:", span_end - span_start, out["coverage_pct"] + "%")
print("short:", len(short_rows), "at segment end:", out["short_records_at_segment_end"])
print("refs:", dict(ref_cls), "valid branch target classes:", dict(bt_cls), "outside:", bt_gap)
