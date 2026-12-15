#!/usr/bin/env python3
"""Phase 3: branch targets that leave the r9 image span, by source quality.

Read-only. Recomputes the direct branches of the r9 image with the Phase 2
p2_image24.py rule. For every branch it records whether the source block is
4-aligned, opcode code-like and in the code zone, and classifies the target:

  - in a covered block,
  - inside the image span but in a gap,
  - outside the image span.

For the gap and outside targets it also classifies the target address against
the documented map at base 0x00400000.
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p3_lib as P

rom = P.load_rom()
bl = P.blocks(rom)
regions = P.load_map()
lo = min(b["A"] for b in bl)
hi = max(b["A"] + b["L"] for b in bl)
cov = bytearray(hi - lo)
for b in bl:
    cov[b["A"] - lo:b["A"] + b["L"] - lo] = b"\x01" * b["L"]


def classify_target(t):
    d = dict(in_image_span=(lo <= t < hi), target_mod4=(t % 4))
    if d["in_image_span"]:
        d["status"] = "in_block" if cov[t - lo] else "gap"
        d["region_mpc555"] = ""
        d["region_mpc561"] = ""
        d["target_class"] = "inside image span (gap)" if d["status"] == "gap" else "inside image span (covered)"
        return d
    d["status"] = "outside"
    if P.INTERNAL_BASE <= t < P.INTERNAL_BASE + P.INTERNAL_SIZE:
        off = t - P.INTERNAL_BASE
        r5 = P.region_of_offset(off, regions, "MPC555")
        r6 = P.region_of_offset(off, regions, "MPC561/MPC562")
        d["region_mpc555"] = r5["region"] + " [" + r5["kind"] + ", impl=" + r5["implemented"] + "]"
        d["region_mpc561"] = r6["region"] + " [" + r6["kind"] + ", impl=" + r6["implemented"] + "]"
        d["target_class"] = "inside internal 4-Mbyte block (offset 0x%06X)" % off
    elif 0 <= t < 0x1000000:
        d["region_mpc555"] = ""
        d["region_mpc561"] = ""
        d["target_class"] = ("24-bit, above internal block (>=0x800000)" if t >= 0x800000
                             else "24-bit, below internal base (<0x400000)")
    else:
        d["region_mpc555"] = ""
        d["region_mpc561"] = ""
        d["target_class"] = "outside 24-bit (sign-extended 32-bit)"
    return d


stat = Counter()
cross = Counter()
valid_unresolved = []
rows = []
n_branch = 0
for br in P.branches_from_blocks(bl):
    n_branch += 1
    b = br["block"]
    aligned = (b["A"] % 4 == 0)
    codelike = P.code_like(b["body"])
    z = P.zone(b["i"])
    valid = aligned and codelike and z == "code_zone"
    c = classify_target(br["target"])
    st = c["status"]
    stat[st] += 1
    cross[(("valid" if valid else "invalid"), st)] += 1
    if st != "in_block":
        row = dict(status=st,
                   target_hex=P.hexs(br["target"]),
                   target_signed=br["target"],
                   here_hex=P.hexs(br["here"], 6),
                   source_block_A=P.hexs(b["A"], 6),
                   source_record=b["i"],
                   source_aligned4=aligned,
                   source_code_like=codelike,
                   source_zone=z,
                   source_valid=valid,
                   cursor_op=br["op"],
                   instruction=P.hexs(br["word"]),
                   target_mod4=c["target_mod4"],
                   target_class=c["target_class"],
                   target_region_mpc555=c["region_mpc555"],
                   target_region_mpc561=c["region_mpc561"])
        rows.append(row)
        if valid:
            valid_unresolved.append(row)

with (P.OUT / "branch_targets_unresolved.tsv").open("w", encoding="utf-8", newline="\n") as f:
    cols = list(rows[0].keys())
    f.write("\t".join(cols) + "\n")
    for r in rows:
        f.write("\t".join(str(r[c]) for c in cols) + "\n")

srcclass = Counter()
for (raw_valid, st), n in cross.items():
    srcclass[st] += n

res = dict(
    branches_total=n_branch,
    status=dict(stat),
    by_source_class={
        "valid_source(aligned4+code_like+code_zone)": {
            "total": sum(n for (v, s), n in cross.items() if v == "valid"),
            "in_block": cross.get(("valid", "in_block"), 0),
            "gap": cross.get(("valid", "gap"), 0),
            "outside": cross.get(("valid", "outside"), 0)},
        "invalid_source(other)": {
            "total": sum(n for (v, s), n in cross.items() if v == "invalid"),
            "in_block": cross.get(("invalid", "in_block"), 0),
            "gap": cross.get(("invalid", "gap"), 0),
            "outside": cross.get(("invalid", "outside"), 0)},
    },
    outside_by_source_valid=dict(Counter(
        ("valid" if r["source_valid"] else "invalid") for r in rows if r["status"] == "outside")),
    gap_by_source_valid=dict(Counter(
        ("valid" if r["source_valid"] else "invalid") for r in rows if r["status"] == "gap")),
    valid_source_unresolved=[
        dict(status=r["status"], target_hex=r["target_hex"], source_block_A=r["source_block_A"],
             source_record=r["source_record"], here_hex=r["here_hex"], cursor_op=r["cursor_op"],
             instruction=r["instruction"], target_class=r["target_class"])
        for r in valid_unresolved],
    valid_source_unresolved_count=len(valid_unresolved),
    outside_target_source_target_mod4=dict(Counter(
        r["target_mod4"] for r in rows if r["status"] == "outside")),
    outside_target_class=dict(Counter(
        ("outside 24-bit" if r["target_class"].startswith("outside 24-bit")
         else ("inside internal block" if r["target_class"].startswith("inside internal")
               else r["target_class"]))
        for r in rows if r["status"] == "outside")),
    gap_target_class=dict(Counter(
        ("inside internal block" if r["target_class"].startswith("inside internal")
         else r["target_class"]) for r in rows if r["status"] == "gap")),
    outside_target_in_internal_block=sum(
        1 for r in rows if r["status"] == "outside" and r["target_class"].startswith("inside internal")),
    gap_target_in_internal_block=sum(
        1 for r in rows if r["status"] == "gap" and r["target_class"].startswith("inside internal")),
    note=("The outside/gap target list is in branch_targets_unresolved.tsv. A branch from a "
          "block whose start address is not 4-aligned is decoded from rotated words and is "
          "not a real instruction; a data block decoded as code also gives false branches."),
)
P.dump("branches.json", res)
print(json.dumps({k: v for k, v in res.items() if k != "valid_source_unresolved"}, indent=1))
print("\nvalid-source unresolved targets:")
for r in valid_unresolved:
    print("  %-8s %s  from block %s (rec %d)" % (r["status"], r["target_hex"],
                                                 r["source_block_A"], r["source_record"]))
