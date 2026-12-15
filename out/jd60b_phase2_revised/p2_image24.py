#!/usr/bin/env python3
"""Phase 2: record field split test and 24-bit address-space image (r9).

Read-only on the input. The first four payload bytes are tested as:

    payload[0:3]  24-bit big-endian address A
    payload[3]    block length L (= total record length - 12)

If the split is right, then:
  - L equals the record length - 12 for every record (except record 0),
  - the next record address equals A + L (contiguous placement),
  - block contents (payload[4:4+L]) place into a 24-bit image at address A.

The script writes reconstructed/r9_addr24_image.bin (span image; gap bytes are
zero fill and are NOT input bytes; see r9_addr24_gaps.tsv). It also scores the
image with the same PowerPC / SH-2 idiom tests.
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p2_lib as L
from capstone import CS_ARCH_PPC, CS_ARCH_SH, CS_MODE_32, CS_MODE_BIG_ENDIAN, CS_MODE_SH2, Cs

rom = L.load_rom()
recs = L.walk(rom)
out = L.outdir()
recdir = out / "reconstructed"
PPC_COMMON = set(range(14, 24)) | set(range(31, 48))

rows = []
for i, (o, l) in enumerate(recs):
    p = L.payload(rom, o, l)
    A = int.from_bytes(p[0:3], "big")
    Lb = p[3]
    body = p[4:4 + Lb]
    tail = p[4 + Lb:]
    rows.append(dict(i=i, o=o, l=l, A=A, L=Lb, body=body, tail=tail, p=p))

# --- test 1: field split ---------------------------------------------------
len_ok = sum(1 for r in rows if r["L"] == r["l"] - 12)
body_ok = sum(1 for r in rows if len(r["p"]) == r["L"] + 6)
tail_lens = Counter(len(r["tail"]) for r in rows)
step_ok = sum(1 for a, b in zip(rows, rows[1:]) if b["A"] - a["A"] == a["L"])
step_resid = Counter(b["A"] - a["A"] - a["L"] for a, b in zip(rows, rows[1:]))

# --- test 2: image ---------------------------------------------------------
# Record 0 is the identifier record: its payload[3] is ASCII (len 37, "60B"),
# so it is not a block and does not enter the image.
blocks = rows[1:]
amin = min(r["A"] for r in blocks)
amax = max(r["A"] + r["L"] for r in blocks)
span = amax - amin
img = bytearray(span)
covered = bytearray(span)          # 1 where a block byte exists
overlaps = 0
gaps = []
covered_bytes = 0
prev_end = None
for r in blocks:
    s = r["A"] - amin
    e = s + r["L"]
    for k in range(s, e):
        if covered[k]:
            overlaps += 1
    img[s:e] = r["body"]
    covered[s:e] = b"\x01" * r["L"]
    covered_bytes += r["L"]
    if prev_end is not None and s > prev_end:
        gaps.append((amin + prev_end, s - prev_end))
    prev_end = e if prev_end is None else max(prev_end, e)

gap_bytes = sum(g[1] for g in gaps)
(recdir / "r9_addr24_image.bin").write_bytes(bytes(img))
with (recdir / "traceability" / "r9_addr24_trace.tsv").open("w", encoding="utf-8", newline="\n") as f:
    f.write("image_address\timage_address_hex\tlength\trecord_index\tsource_file_offset\tblock_tail_hex\n")
    for r in blocks:
        f.write("%d\t0x%06X\t%d\t%d\t%d\t%s\n" % (
            r["A"], r["A"], r["L"], r["i"], r["o"] + 9, r["tail"].hex()))
with (out / "r9_addr24_gaps.tsv").open("w", encoding="utf-8", newline="\n") as f:
    f.write("gap_start_hex\tgap_length\n")
    for a, ln in gaps:
        f.write("0x%06X\t%d\n" % (a, ln))


def decode(stream):
    outd = []
    md = Cs(CS_ARCH_PPC, CS_MODE_BIG_ENDIAN | CS_MODE_32)
    off = 0
    n = len(stream)
    while off + 4 <= n:
        prog = False
        for ins in md.disasm(stream[off:off + 2048], off):
            prog = True
            outd.append((ins.address, ins.size))
            off = ins.address + ins.size
            if off + 4 > min(n, off + 2048):
                break
        if not prog:
            off += 4
    return outd


def score_words(words):
    pro = epi = blr = stwu = 0
    for k, w in enumerate(words):
        nxt = words[k + 1] if k + 1 < len(words) else None
        if (w >> 16) == 0x9421:
            stwu += 1
            if nxt == 0x7C0802A6:
                pro += 1
        if (w >> 16) == 0x3821 and nxt == 0x4E800020:
            epi += 1
        if w == 0x4E800020:
            blr += 1
    common = sum(1 for w in words if (w >> 26) in PPC_COMMON)
    return {"words": len(words), "common_opcode_pct": L.rate(common, len(words)),
            "stwu_r1": stwu, "blr": blr, "prologue_pairs": pro, "epilogue_pairs": epi}


img_b = bytes(img)
cov = bytes(covered)
phase_scores = {}
for ph in range(4):
    words = [int.from_bytes(img_b[k:k + 4], "big") for k in range(ph, span - 3, 4)]
    cw = [int.from_bytes(img_b[k:k + 4], "big") for k in range(ph, span - 3, 4)
          if cov[k] and cov[k + 1] and cov[k + 2] and cov[k + 3]]
    sc = score_words(cw)
    sc["prologue_pairs_all_image"] = score_words(words)["prologue_pairs"]
    phase_scores["phase_%d" % ph] = sc

# SH-2 idiom count on the image (phase 0)
hw = [int.from_bytes(img_b[k:k + 2], "big") for k in range(0, span - 1, 2)]
sts = sum(1 for k, h in enumerate(hw) if h == 0x4F22 and k + 1 < len(hw) and (hw[k + 1] & 0xFF00) == 0x7F00)
lds = sum(1 for k, h in enumerate(hw) if h == 0x4F26 and k + 1 < len(hw) and hw[k + 1] == 0x000B)

# block alignment
misaligned = [r for r in rows if r["A"] % 4 != 0]
def code_like(r):
    body = r["body"]
    if len(body) < 4:
        return False
    ws = [int.from_bytes(body[k:k + 4], "big") for k in range(0, len(body) - 3, 4)]
    return L.rate(sum(1 for w in ws if (w >> 26) in PPC_COMMON), len(ws)) >= 80.0
cl = [r for r in rows if code_like(r)]
cl_misaligned = sum(1 for r in cl if r["A"] % 4 != 0)

# branch targets in the image: decode only the block words aligned on each
# block start (A + 0, 4, 8, ...)
def branches():
    for r in blocks:
        base = r["A"]
        body = r["body"]
        for k in range(0, len(body) - 3, 4):
            w = int.from_bytes(body[k:k + 4], "big")
            op = w >> 26
            here = base + k
            if op == 18:
                li = w & 0x03FFFFFC
                if li & 0x02000000:
                    li -= 0x04000000
                yield (li if (w >> 1) & 1 else here + li), here, "b/bl"
            elif op == 16:
                bd = w & 0xFFFC
                if bd & 0x8000:
                    bd -= 0x10000
                yield (bd if (w >> 1) & 1 else here + bd), here, "bc/bcl"


bt = Counter()
for t, here, kind in branches():
    bt["total"] += 1
    if amin <= t < amax:
        bt["inside_image_span"] += 1
        s = t - amin
        if cov[s]:
            bt["in_block"] += 1
            if t % 4 == 0:
                bt["in_block_aligned4"] += 1
        else:
            bt["in_gap"] += 1
    else:
        bt["outside_span"] += 1

# control: shuffle the displacement list among the branch positions
import random
brl = list(branches())
disps = [(t - here) for t, here, kind in brl]
rng = random.Random(11)
rng.shuffle(disps)
ch = 0
for (t, here, kind), d in zip(brl, disps):
    tt = t + (d - (t - here))
    if amin <= tt < amax and cov[tt - amin]:
        ch += 1
bt["control_shuffled_displacements_in_block_pct"] = L.rate(ch, len(brl))
bt["control_shuffled_displacements_in_block"] = ch
bt["real_in_block_pct"] = L.rate(bt["in_block"], bt["total"])
bt["coverage_pct"] = L.rate(covered_bytes, span)

res = {
    "field_split_test": {
        "records": len(rows),
        "byte3_equals_len_minus_12": len_ok,
        "byte3_equals_len_minus_12_pct": L.rate(len_ok, len(rows)),
        "exception": [r["i"] for r in rows if r["L"] != r["l"] - 12],
        "payload_len_equals_L_plus_6": body_ok,
        "tail_length_histogram": {str(k): v for k, v in tail_lens.items()},
        "next_A_equals_A_plus_L": step_ok,
        "next_A_equals_A_plus_L_pct": L.rate(step_ok, len(rows) - 1),
        "step_residual_histogram": {str(k): v for k, v in step_resid.most_common(12)},
    },
    "image": {
        "min_A_hex": "0x%06X" % amin, "max_end_hex": "0x%06X" % amax,
        "span_bytes": span, "covered_bytes": covered_bytes,
        "coverage_pct": L.rate(covered_bytes, span),
        "overlapping_bytes": overlaps,
        "gap_count": len(gaps), "gap_bytes": gap_bytes,
        "gap_bytes_pct": L.rate(gap_bytes, span),
        "largest_gaps": [["0x%06X" % a, ln] for a, ln in sorted(gaps, key=lambda g: -g[1])[:10]],
    },
    "phase_scores_on_covered_words": phase_scores,
    "sh2_sts_prologue_pairs": sts, "sh2_lds_rts_epilogue_pairs": lds,
    "blocks": {"total": len(blocks), "A_mod4_zero": sum(1 for r in blocks if r["A"] % 4 == 0),
               "A_misaligned": sum(1 for r in blocks if r["A"] % 4 != 0),
               "code_like_blocks": len(cl), "code_like_misaligned": cl_misaligned},
    "branches_in_image_space": dict(bt),
    "record0_note": "record 0 (37-byte identifier) is not a block: its byte 3 is ASCII, it is excluded from the image and the block counts",
}
L.dump(out / "raw" / "image24.json", res)
print(json.dumps(res, indent=1))
