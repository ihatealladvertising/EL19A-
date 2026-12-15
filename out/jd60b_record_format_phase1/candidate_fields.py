#!/usr/bin/env python3
"""Phase 1 / Investigation D: candidate field tests.

Read-only. Each hypothesis is tested on the complete record set and the match
rate is reported. A test that passes only by chance is marked as such. No field
is named or given a meaning from one passing test.
"""
import hashlib
import json
import random
import sys
import zlib
from collections import Counter
from pathlib import Path

SRC = Path(sys.argv[1])
OUTDIR = Path(sys.argv[2])
RAW = OUTDIR / "raw"
RAW.mkdir(parents=True, exist_ok=True)
rom = SRC.read_bytes()
n = len(rom)

recs = []
off = 0
while off < n:
    b0 = rom[off]
    ln = (b0 & 0x3F) + 4
    recs.append((off, ln))
    off += ln
print("records", len(recs), "tiling_ok", off == n)
res = {}


def rate(hits, total):
    return round(100.0 * hits / total, 4) if total else 0.0


# ---- H1: length byte -------------------------------------------------------
dist = [recs[i + 1][0] - recs[i][0] for i in range(len(recs) - 1)] + [n - recs[-1][0]]
rules = {
    "(b0 & 0x3F) + 4": lambda b: (b & 0x3F) + 4,
    "(b0 & 0x7F) + 4": lambda b: (b & 0x7F) + 4,
    "b0 - 0x80 + 4": lambda b: b - 0x80 + 4,
    "(b0 & 0x3F) + 3": lambda b: (b & 0x3F) + 3,
    "b0": lambda b: b,
}
res["H1_length_byte"] = {
    "rules": {k: {"matches": sum(1 for (o, _), d in zip(recs, dist) if fn(rom[o]) == d),
                  "records": len(recs)} for k, fn in rules.items()},
    "bits_7_6_values": {"0x%X" % k: v for k, v in Counter((rom[o] >> 6) & 3 for o, _ in recs).items()},
    "high_bit_set_pct": rate(sum(1 for o, _ in recs if rom[o] & 0x80), len(recs)),
    "length_range": [min(l for _, l in recs), max(l for _, l in recs)],
    "payload_len_rule": "(b0 & 0x3F) - 2",
    "payload_len_check": {
        "matches": sum(1 for b, l in ((rom[o], l) for o, l in recs) if (b & 0x3F) - 2 == l - 6),
        "records": len(recs)},
}
print("H1", {k: v["matches"] for k, v in res["H1_length_byte"]["rules"].items()}, "of", len(recs))

# ---- H2: the four bytes after the length byte ------------------------------
field = Counter(rom[o + 1:o + 5].hex() for o, _ in recs)
res["H2_header_field"] = {
    "values": {k: v for k, v in field.most_common(5)},
    "byte1_always_0x15": all(rom[o + 1] == 0x15 for o, _ in recs),
    "byte2_values": {"0x%02X" % k: v for k, v in Counter(rom[o + 2] for o, _ in recs).most_common()},
    "occurrences_of_15f13482_in_whole_file": rom.count(bytes.fromhex("15f13482")),
    "occurrences_at_record_headers": sum(1 for o, _ in recs if rom[o + 1:o + 5] == bytes.fromhex("15f13482")),
    "record0_field_hex": rom[1:5].hex(),
    "record0_field_ascii": "".join(chr(x) if 32 <= x < 127 else "." for x in rom[3:5]),
}

# ---- H3: payload word alignment -------------------------------------------
COMMON = set(list(range(14, 24)) + list(range(32, 48)) + [31])
pool = b"".join(rom[o + 5:o + l - 1] for o, l in recs[:6000])
rng = random.Random(1234)
baseline = []
for _ in range(20000):
    i = rng.randrange(0, len(pool) - 4)
    baseline.append(int.from_bytes(pool[i:i + 4], "big"))
base_common = rate(sum(1 for w in baseline if w >> 26 in COMMON), len(baseline))

align = {}
for start in range(3, 8):
    words = []
    for o, l in recs[:6000]:
        p = rom[o + start:o + l - 1]
        for i in range(0, len(p) - 3, 4):
            words.append(int.from_bytes(p[i:i + 4], "big"))
    op = Counter(w >> 26 for w in words)
    align["payload_start_+%d" % start] = {
        "words": len(words),
        "pct_opcode_common_set": rate(sum(v for k, v in op.items() if k in COMMON), len(words)),
        "pct_opcode_0": rate(op.get(0, 0), len(words)),
        "pct_opcode_63": rate(op.get(63, 0), len(words)),
        "count_4e800020": sum(1 for w in words if w == 0x4E800020),
        "count_9421ffxx": sum(1 for w in words if (w >> 16) == 0x9421),
    }
res["H3_payload_alignment"] = {
    "unshifted_baseline_pct_common": base_common,
    "candidates": align,
    "blr_pattern": {
        "hex": "4e800020",
        "occurrences_in_file": rom.count(bytes.fromhex("4e800020")),
        "mod4_histogram": dict(Counter(
            i % 4 for i in range(n) if rom[i:i + 4] == bytes.fromhex("4e800020"))),
    },
}
print("H3 alignment:", {k: v["pct_opcode_common_set"] for k, v in align.items()},
      "baseline", base_common)

# ---- H4: checksum ----------------------------------------------------------
def xor8(b):
    v = 0
    for x in b:
        v ^= x
    return v


sum8 = sum(1 for o, l in recs if (sum(rom[o:o + l - 1]) & 0xFF) == rom[o + l - 1])
tests = {
    "sum8_over_record_minus_last": {"matches": sum8, "records": len(recs)},
    "sum8_skipping_length_byte": {
        "matches": sum(1 for o, l in recs if (sum(rom[o + 1:o + l - 1]) & 0xFF) == rom[o + l - 1]),
        "records": len(recs)},
    "xor8_over_record_minus_last": {
        "matches": sum(1 for o, l in recs if xor8(rom[o:o + l - 1]) == rom[o + l - 1]),
        "records": len(recs)},
    "crc32_last4": {
        "matches": sum(1 for o, l in recs
                       if (rom[o + l - 4:o + l] == (zlib.crc32(rom[o:o + l - 4]) & 0xFFFFFFFF).to_bytes(4, "big")
                           or rom[o + l - 4:o + l] == (zlib.crc32(rom[o:o + l - 4]) & 0xFFFFFFFF).to_bytes(4, "little"))),
        "records": len(recs)},
    "crc16_ccitt_last2": {
        "matches": sum(1 for o, l in recs
                       if rom[o + l - 2:o + l] == __import__("binascii").crc_hqx(rom[o:o + l - 2], 0xFFFF).to_bytes(2, "big")),
        "records": len(recs)},
}
for k in tests:
    tests[k]["pct"] = rate(tests[k]["matches"], tests[k]["records"])
res["H4_checksum"] = tests
print("H4:", {k: v["pct"] for k, v in tests.items()})

# ---- H5: counters / sequences ---------------------------------------------
mono = []
for k in range(54):
    vals = [rom[o + 5 + k] for o, _ in recs[:6000]]
    inc = sum(1 for a, b in zip(vals, vals[1:]) if b == a + 1)
    mono.append(round(100.0 * inc / (len(vals) - 1), 2))
# 16-bit big-endian words at payload start: monotonically increasing?
w = [int.from_bytes(rom[o + 5:o + 7], "big") for o, _ in recs[:6000]]
res["H5_counters"] = {
    "pct_consecutive_records_where_byte_equals_prev_plus_1": mono,
    "max_single_byte_pct": max(mono),
    "min_single_byte_pct": min(mono),
    "random_baseline_pct": round(100.0 / 256, 3),
    "first_payload_word_be_increasing_pct": rate(
        sum(1 for a, b in zip(w, w[1:]) if b == a + 1), len(w) - 1),
}

# ---- H6: byte periodicity inside the payload ------------------------------
rep = {}
for period in (1, 2, 4, 8):
    same = total = 0
    for o, l in recs:
        p = rom[o + 5:o + l - 1]
        for i in range(0, len(p) - period):
            total += 1
            same += p[i] == p[i + period]
    rep["period_%d" % period] = rate(same, total)
res["H6_payload_periodicity"] = rep

# ---- H7: global record statistics -----------------------------------------
payloads = [rom[o + 5:o + l - 1] for o, l in recs]
stream = b"".join(payloads)
res["H7_stream"] = {
    "payload_bytes_total": len(stream),
    "payload_len_histogram": {"%d" % (l - 6): c for l, c in
                              Counter(l for _, l in recs).most_common()},
    "stream_len_mod_4": len(stream) % 4,
    "stream_sha256": hashlib.sha256(stream).hexdigest(),
    "payloads_identical_to_previous": sum(1 for a, b in zip(payloads, payloads[1:]) if a == b),
    "unique_payloads": len(set(payloads)),
    "payload_zero_bytes": stream.count(0),
    "payload_ff_bytes": stream.count(0xFF),
    "records_with_all_zero_payload": sum(1 for p in payloads if p.count(0) == len(p)),
    "records_with_all_ff_payload": sum(1 for p in payloads if p.count(0xFF) == len(p)),
}
print("H7", res["H7_stream"]["payload_bytes_total"], res["H7_stream"]["unique_payloads"])

(RAW / "candidate_tests.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
print(json.dumps({k: res[k] for k in ("H1_length_byte", "H2_header_field", "H7_stream")}, indent=1))
