#!/usr/bin/env python3
"""Phase 2 / Priority E: branch targets against the address model of the ascending word.

Read-only. The reconstructed stream r6 has 48 code bytes per 60-byte record.
The ascending 32-bit word (payload[0:4]) gives one value v per record.

Three placement models are tested on the PowerPC branch instructions:

  M1: the 48 code bytes live at [v, v + 48)
  M2: the 48 code bytes live at [v - 48, v)      (v is the end address)
  M3: the 48 code bytes live at [v + 4, v + 52)

For each direct branch the target address is (address of the branch) plus the
displacement from the instruction encoding. The hit test asks whether the
target address falls inside one of the 21,289 48-byte blocks.

Chance rate: the blocks cover about 0.096 % of the 1.07 GB address span, so a
wrong model should give about 0.1 %. A control run permutes the block bases to
measure the chance rate of this exact layout.
"""
import bisect
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p2_lib as L

rom = L.load_rom()
recs = L.walk(rom)
out = L.outdir()
stream = (out / "reconstructed" / "r6_no_addr_no_tail48.bin").read_bytes()
body = [(i, o, l) for i, (o, l) in enumerate(recs) if l == 60]
vals = [int.from_bytes(L.payload(rom, o, l)[:4], "big") for i, o, l in body]
assert len(vals) * 48 == len(stream)


def ppc_branches(stream):
    for pos in range(0, len(stream) - 3, 4):
        w = int.from_bytes(stream[pos:pos + 4], "big")
        op = w >> 26
        if op == 18:
            li = w & 0x03FFFFFC
            if li & 0x02000000:
                li -= 0x04000000
            yield pos, ("bl" if w & 1 else "b"), li
        elif op == 16:
            bd = w & 0xFFFC
            if bd & 0x8000:
                bd -= 0x10000
            yield pos, ("bcl" if w & 1 else "bc"), bd


def evaluate(bases):
    order = sorted(range(len(bases)), key=lambda k: bases[k])
    sb = [bases[k] for k in order]
    hits = Counter()
    total = 0
    for pos, kind, disp in ppc_branches(stream):
        ri, k = pos // 48, pos % 48
        a = bases[ri] + k
        t = a + disp
        total += 1
        j = bisect.bisect_right(sb, t) - 1
        if j >= 0 and t < sb[j] + 48:
            hits["hit"] += 1
            if t % 4 == 0:
                hits["hit_aligned4"] += 1
            hits["hit_record_offset_%d" % (t - sb[j])] += 0
        else:
            hits["miss"] += 1
    return {"total": total, "hit": hits["hit"],
            "hit_pct": L.rate(hits["hit"], total),
            "hit_aligned4_pct": L.rate(hits["hit_aligned4"], total)}


results = {}
for name, off in (("M1_code_at_v", 0), ("M2_code_ends_at_v", -48), ("M3_code_at_v_plus_4", 4)):
    bases = [v + off for v in vals]
    results[name] = evaluate(bases)

# chance rate: probability that a branch displacement lands in the first 48 bytes
# of a 12 KiB slot, if the displacement had no relation to the block layout
chance_pct = 100.0 * 48 / 0x3000
ctrl = {"chance_if_displacement_unrelated_pct": round(chance_pct, 4)}

# control A: shift every target by a fixed amount before the hit test
for shift in (0x10, 0x100, 0x1000, 0x2000):
    bases = list(vals)
    sb = sorted(bases)
    hit = total = 0
    for pos, kind, disp in ppc_branches(stream):
        ri, k = pos // 48, pos % 48
        t = vals[ri] + k + disp + shift
        j = bisect.bisect_right(sb, t) - 1
        total += 1
        if j >= 0 and t < sb[j] + 48:
            hit += 1
    ctrl["shift_targets_by_0x%X_pct" % shift] = L.rate(hit, total)

# control B: shuffle the displacements among the branch positions
rng = random.Random(99)
branches = list(ppc_branches(stream))
disps = [d for _, _, d in branches]
rng.shuffle(disps)
sb = sorted(vals)
hit = total = 0
for (pos, kind, _), d in zip(branches, disps):
    ri, k = pos // 48, pos % 48
    t = vals[ri] + k + d
    j = bisect.bisect_right(sb, t) - 1
    total += 1
    if j >= 0 and t < sb[j] + 48:
        hit += 1
ctrl["shuffled_displacements_pct"] = L.rate(hit, total)

# hit rate by stream third (code region, code region, data region)
sb = sorted(vals)
third = len(stream) // 3
tc = [Counter(), Counter(), Counter()]
for pos, kind, disp in ppc_branches(stream):
    ri, k = pos // 48, pos % 48
    t = vals[ri] + k + disp
    j = bisect.bisect_right(sb, t) - 1
    g = min(pos // third, 2)
    tc[g]["total"] += 1
    if j >= 0 and t < sb[j] + 48:
        tc[g]["hit"] += 1
ctrl["hit_pct_by_stream_third"] = [
    {"third": k, "total": c["total"], "hit": c["hit"],
     "hit_pct": L.rate(c["hit"], c["total"])} for k, c in enumerate(tc)]

# also: how many targets land inside the full 0x3000 window of any record value?
order = sorted(vals)
full_hit = full_total = 0
for pos, kind, disp in ppc_branches(stream):
    ri, k = pos // 48, pos % 48
    t = vals[ri] + k + disp
    j = bisect.bisect_right(order, t) - 1
    full_total += 1
    if j >= 0 and t - order[j] < 0x3000:
        full_hit += 1

results["M4_inside_any_12k_window"] = {
    "total": full_total, "hit": full_hit, "hit_pct": L.rate(full_hit, full_total),
    "note": "a target inside any 0x3000 window of any record value; the windows are sparse in the 1.07 GB span",
}
results["controls"] = ctrl
sb_sorted = sorted(vals)

# long-range branches only: the offset inside a slot (0..47) is negligible against
# the slot spacing of 0x3000, so this isolates the slot grid of v from local targets.
long_tests = {}
rng2 = random.Random(7)
for thr in (0x1000, 0x3000, 0x10000):
    sel = [(p, d) for p, kind, d in ppc_branches(stream) if abs(d) > thr]

    def hit_count(disps):
        h = 0
        for (pos, _), d in zip(sel, disps):
            ri, k = divmod(pos, 48)
            t = vals[ri] + k + d
            j = bisect.bisect_right(sb_sorted, t) - 1
            if j >= 0 and t < sb_sorted[j] + 48:
                h += 1
        return h

    real = hit_count([d for _, d in sel])
    ctrl_vals = []
    for _ in range(5):
        dd = [d for _, d in sel]
        rng2.shuffle(dd)
        ctrl_vals.append(hit_count(dd))
    long_tests["abs_disp_gt_0x%X" % thr] = {
        "branches": len(sel),
        "real_hits": real, "real_hit_pct": L.rate(real, len(sel)),
        "shuffled_control_hit_pct": round(100.0 * sum(ctrl_vals) / 5 / len(sel), 4),
        "chance_pct": round(100.0 * 48 / 0x3000, 4),
    }
    print(long_tests["abs_disp_gt_0x%X" % thr])
results["long_range_branch_test"] = long_tests
L.dump(out / "raw" / "address_model_branch.json", results)
for k, v in results.items():
    print(k, v)
