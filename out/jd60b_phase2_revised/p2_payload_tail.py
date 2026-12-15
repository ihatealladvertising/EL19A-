#!/usr/bin/env python3
"""Phase 2 / Priority D+E support: per-record payload tail tests.

Read-only. Tests whether the 2 payload bytes after the 48-byte body
(payload[52:54]) protect payload[4:52], and whether payload[52:54] is data.
Also tests the 0x30 byte for a type meaning.

All tests run over every 60-byte record. 0 % or 100 % is reported as measured,
with no interpretation.
"""
import binascii
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p2_lib as L

rom = L.load_rom()
recs = L.walk(rom)
out = L.outdir()
body = [(o, l) for o, l in recs if l == 60]
print("60-byte records", len(body))


def rate(h, t):
    return L.rate(h, t)


tests = {}

# --- tail halfword against several body ranges -----------------------------
variants = {
    "crc16_ccitt_init_0xFFFF": lambda b: binascii.crc_hqx(b, 0xFFFF),
    "crc16_ccitt_init_0x0000": lambda b: binascii.crc_hqx(b, 0x0000),
    "sum16_big_endian": lambda b: sum(b) & 0xFFFF,
    "xor16": lambda b: (lambda v: v)(0),
}
ranges = {
    "payload[0:52]": lambda p: p[:52],
    "payload[4:52]": lambda p: p[4:52],
    "payload[0:52]_plus_field": None,  # filled below
}
res = {}
for rname, fn in variants.items():
    if rname == "xor16":
        continue
    for gname, gfn in (("payload[0:52]", lambda p: p[:52]),
                       ("payload[4:52]", lambda p: p[4:52]),
                       ("payload[0:52]+field", None)):
        hits = 0
        for o, l in body:
            p = L.payload(rom, o, l)
            if gfn is None:
                src = rom[o + 1:o + 5] + p[:52]
            else:
                src = gfn(p)
            expect = fn(src)
            if p[52:54] == expect.to_bytes(2, "big") or p[52:54] == expect.to_bytes(2, "little"):
                hits += 1
        res["%s_over_%s" % (rname, gname)] = {"matches": hits, "records": len(body),
                                              "pct": rate(hits, len(body))}

# --- low-byte 0x30 as a length or type field ------------------------------
res["low_byte_0x30"] = {
    "records_with_0x30_at_payload3": sum(1 for o, l in body if L.payload(rom, o, l)[3] == 0x30),
    "records": len(body),
    "payload_length_values": dict(Counter(l - 6 for o, l in body)),
    "note": "0x30 = 48 = 52 - 4; the byte is constant, so it cannot select a length or a type",
}

# --- is payload[0:4] ever a plausible length/count? -----------------------
words = [int.from_bytes(L.payload(rom, o, l)[:4], "big") for o, l in body]
res["first_word_properties"] = {
    "distinct": len(set(words)),
    "min_hex": "0x%08X" % min(words),
    "max_hex": "0x%08X" % max(words),
    "low_byte_values": dict(Counter(w & 0xFF for w in words)),
    "low_16_values": dict(Counter(w & 0xFFFF for w in words).most_common(4)),
    "high_16_values_distinct": len({w >> 16 for w in words}),
    "mod_0x1000_values": dict(Counter(w & 0xFFF for w in words)),
}

# --- 16-bit big-endian words in the 48-byte body: value distribution ------
hi = Counter()
lo = Counter()
for o, l in body:
    p = L.payload(rom, o, l)[4:52]
    for k in range(0, 48, 2):
        hi[p[k]] += 1
        lo[(p[k] << 8) | p[k + 1]] += 1
res["body_48_byte_values"] = {
    "distinct_16bit_words": len(lo),
    "top_16bit_words": {"0x%04X" % k: c for k, c in lo.most_common(8)},
    "zero_words": lo.get(0, 0),
    "ffff_words": lo.get(0xFFFF, 0),
}

L.dump(out / "raw" / "payload_tail_tests.json", res)
for k, v in res.items():
    print(k, v if not isinstance(v, dict) else
          {kk: vv for kk, vv in v.items() if kk in
           ("matches", "records", "pct", "distinct", "min_hex", "max_hex",
            "records_with_0x30_at_payload3")})
