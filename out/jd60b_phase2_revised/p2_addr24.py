#!/usr/bin/env python3
"""Phase 2: test the 24-bit address hypothesis A = v >> 8.

Read-only. The ascending word is v. If v = (A << 8) | 0x30, then A is a 24-bit
address and the low byte 0x30 (= 48 decimal) is the record body length.

Tests on r6 (48 code bytes per record):
  - A range and step
  - absolute references (lis+addi, AA=1 branches) against the A space and the
    block set {A_j}
  - branch targets in the A space against the block set {A_j} + [0, 48)
  - controls: shuffled displacements, shifted targets, chance coverage
"""
import bisect
import json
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
A = [v >> 8 for v in vals]
Aset = set(A)
Asorted = sorted(A)
AMIN, AMAX = min(A), max(A)
SPAN = AMAX - AMIN + 48


def in_block(t):
    j = bisect.bisect_right(Asorted, t) - 1
    return j >= 0 and t < Asorted[j] + 48


def branches():
    for pos in range(0, len(stream) - 3, 4):
        w = int.from_bytes(stream[pos:pos + 4], "big")
        op = w >> 26
        if op == 18:
            li = w & 0x03FFFFFC
            if li & 0x02000000:
                li -= 0x04000000
            yield pos, li
        elif op == 16:
            bd = w & 0xFFFC
            if bd & 0x8000:
                bd -= 0x10000
            yield pos, bd


steps = Counter(A[i + 1] - A[i] for i in range(len(A) - 1))

br = list(branches())
# branch target in A space
hits = 0
terr = Counter()
for pos, d in br:
    i, k = divmod(pos, 48)
    t = A[i] + k + d
    ok = in_block(t)
    hits += ok
    if ok:
        terr["hit"] += 1
        if t in Aset:
            terr["hit_exact_block_start"] += 1
        elif t % 4 == 0:
            terr["hit_inside_aligned"] += 1
    elif 0 <= t < 0x1000000:
        terr["miss_low_space"] += 1
    else:
        terr["miss_outside_24bit"] += 1

# controls
chance = 100.0 * 48 * len(A) / SPAN  # blocks cover this share of the address span
ctrl = {"chance_block_coverage_pct": round(chance, 4), "blocks": len(A), "span": SPAN}
rng = random.Random(7)
sh = [d for _, d in br]
rng.shuffle(sh)
h2 = 0
for (pos, _), d in zip(br, sh):
    i, k = divmod(pos, 48)
    h2 += in_block(A[i] + k + d)
ctrl["shuffled_displacements_hit_pct"] = L.rate(h2, len(br))
for shift in (0x10, 0x100, 0x1000):
    h3 = 0
    for pos, d in br:
        i, k = divmod(pos, 48)
        h3 += in_block(A[i] + k + d + shift)
    ctrl["shift_0x%X_hit_pct" % shift] = L.rate(h3, len(br))

# long range only
longres = {}
for thr in (0x100, 0x1000, 0x4000):
    sel = [(p, d) for p, d in br if abs(d) > thr]
    real = sum(1 for p, d in sel if in_block(A[p // 48] + p % 48 + d))
    dd = [d for _, d in sel]
    c = []
    for _ in range(5):
        rng.shuffle(dd)
        c.append(sum(1 for (p, _), d in zip(sel, dd) if in_block(A[p // 48] + p % 48 + d)))
    longres["abs_disp_gt_0x%X" % thr] = {
        "branches": len(sel), "real_hit_pct": L.rate(real, len(sel)),
        "shuffled_hit_pct": round(100.0 * sum(c) / 5 / len(sel), 4),
        "chance_pct": round(chance, 4)}

# absolute references from the instruction stream
words = [int.from_bytes(stream[k:k + 4], "big") for k in range(0, len(stream) - 3, 4)]
refs = []
for k, w in enumerate(words):
    op = w >> 26
    if op == 15:
        rt = (w >> 21) & 0x1F
        imm = w & 0xFFFF
        if imm == 0:
            continue
        for j in range(k + 1, min(k + 4, len(words))):
            w2 = words[j]
            if (w2 >> 26) == 14 and ((w2 >> 21) & 0x1F) == rt and ((w2 >> 16) & 0x1F) == rt:
                lo = w2 & 0xFFFF
                if lo & 0x8000:
                    lo -= 0x10000
                refs.append(((imm << 16) + lo, "lis+addi"))
                break
    elif op == 18 and ((w >> 1) & 1):
        li = w & 0x03FFFFFC
        if li & 0x02000000:
            li -= 0x04000000
        refs.append((li, "b_abs"))
addrs = [a for a, _ in refs]
in_span = sum(1 for a in addrs if AMIN <= a <= AMAX)
exact = sum(1 for a in addrs if a in Aset)
inblk = sum(1 for a in addrs if in_block(a))
ab = Counter((a >> 16) & 0xFF for a in addrs)

res = {
    "A = v >> 8": True,
    "A_min_hex": "0x%06X" % AMIN, "A_max_hex": "0x%06X" % AMAX,
    "A_span_bytes": SPAN, "blocks_used": len(A),
    "max_blocks_in_span": SPAN // 48,
    "block_coverage_pct": round(chance, 4),
    "step_in_A_units": {"0x%X" % k: c for k, c in steps.most_common(8)},
    "step_0x30_count": steps.get(0x30, 0), "steps_total": sum(steps.values()),
    "A_duplicates": len(A) - len(set(A)),
    "A_mod4": dict(Counter(a % 4 for a in A)),
    "branch_total": len(br),
    "branch_hits": hits, "branch_hit_pct": L.rate(hits, len(br)),
    "branch_detail": dict(terr),
    "controls": ctrl,
    "long_range": longres,
    "abs_refs_total": len(refs),
    "abs_refs_in_A_span": in_span, "abs_refs_in_A_span_pct": L.rate(in_span, len(refs)),
    "abs_refs_exact_block_start": exact,
    "abs_refs_inside_a_block": inblk,
    "abs_refs_top8_histogram": {"0x%02X" % k: c for k, c in ab.most_common(10)},
}
L.dump(out / "raw" / "addr24.json", res)
print(json.dumps(res, indent=1))

with (out / "addr24_examples.tsv").open("w", encoding="utf-8", newline="\n") as f:
    f.write("record_index\tv_hex\tA_hex\tA_minus_prev\n")
    prev = None
    for i, v, a in zip((r[0] for r in body), vals, A):
        f.write("%d\t0x%08X\t0x%06X\t%s\n" % (i, v, a, "" if prev is None else "0x%X" % (a - prev)))
        prev = a
