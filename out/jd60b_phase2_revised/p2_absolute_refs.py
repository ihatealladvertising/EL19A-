#!/usr/bin/env python3
"""Phase 2 / Priority E: absolute address references made by the decoded code.

Read-only. Scans the r6 PowerPC word stream (48 code bytes per record) for:

  - lis rX, imm16 (opcode 15) followed within 3 instructions by addi rX, rX, imm
    on the same register: address = (imm16 << 16) + sign_extend(imm)
  - branches with the AA bit set: absolute target

and compares the addresses with the record address field v:

  - v range: 0x48000030 to 0x87C99030
  - v & 0xFFFF0000 values
  - v - 0x30

This is a consistency test between two independent parts of the file: instruction
immediates and the record header word. A negative result is evidence against the
matching interpretation; a positive result is support, not proof.
"""
import json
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
words = [int.from_bytes(stream[k:k + 4], "big") for k in range(0, len(stream) - 3, 4)]

refs = []
lenient = 0
for k, w in enumerate(words):
    op = w >> 26
    if op == 15:                                   # lis
        rt = (w >> 21) & 0x1F
        imm = w & 0xFFFF
        if imm == 0:
            continue
        lenient += 1
        for j in range(k + 1, min(k + 4, len(words))):
            w2 = words[j]
            if (w2 >> 26) == 14 and ((w2 >> 21) & 0x1F) == rt and ((w2 >> 16) & 0x1F) == rt:
                lo = w2 & 0xFFFF
                if lo & 0x8000:
                    lo -= 0x10000
                refs.append((k * 4, (imm << 16) + lo, "lis+addi"))
                break
    elif op == 18 and ((w >> 1) & 1):               # b/bl with AA=1
        li = w & 0x03FFFFFC
        if li & 0x02000000:
            li -= 0x04000000
        refs.append((k * 4, li, "b_abs"))

addrs = [a for _, a, _ in refs]
vmin, vmax = min(vals), max(vals)
hi16 = {v >> 16 for v in vals}
in_v_range = sum(1 for a in addrs if vmin <= a <= vmax)
in_16mib = sum(1 for a in addrs if 0 <= a <= 0x00FFFFFF)
top_bytes = Counter((a >> 24) & 0xFF for a in addrs)
top16_hits = sum(1 for a in addrs if (a >> 16) in hi16)

res = {
    "stream": "r6_no_addr_no_tail48",
    "words": len(words),
    "lis_with_nonzero_imm": lenient,
    "lis_plus_addi_pairs": sum(1 for _, _, k in refs if k == "lis+addi"),
    "absolute_branches_AA": sum(1 for _, _, k in refs if k == "b_abs"),
    "references": len(refs),
    "min_hex": "0x%08X" % min(addrs) if addrs else None,
    "max_hex": "0x%08X" % max(addrs) if addrs else None,
    "inside_v_range": in_v_range,
    "inside_v_range_pct": L.rate(in_v_range, len(refs)),
    "inside_16mib_0x00ffffff": in_16mib,
    "inside_16mib_pct": L.rate(in_16mib, len(refs)),
    "top_byte_histogram": {"0x%02X" % k: c for k, c in top_bytes.most_common(16)},
    "top16_matches_a_v_top16": top16_hits,
    "v_range_hex": ["0x%08X" % vmin, "0x%08X" % vmax],
    "sample_refs": [{"stream_offset": o, "addr_hex": "0x%08X" % a, "kind": k}
                    for o, a, k in refs[:20]],
    "note": "references are absolute addresses computed from the instruction immediates",
}
L.dump(out / "raw" / "absolute_refs.json", res)
print(json.dumps({k: v for k, v in res.items() if k != "sample_refs"}, indent=1))
