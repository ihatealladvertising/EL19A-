#!/usr/bin/env python3
"""Second read-only probe: container structure of 23701JD60B.bin.

Looks for framing fields, compression magic, per-block entropy and the
trailer region around the repeated identifier tokens. Observation only.
"""
import hashlib
import json
import math
import re
import struct
import sys
from collections import Counter
from pathlib import Path

SRC = Path(sys.argv[1])
OUT = Path(sys.argv[2])
rom = SRC.read_bytes()
n = len(rom)
doc = {"size_bytes": n, "sha256": hashlib.sha256(rom).hexdigest()}


def hexdump(off, length, base=0):
    rows = []
    for i in range(off, min(off + length, n), 16):
        chunk = rom[i:i + 16]
        rows.append({
            "offset": i,
            "hex": chunk.hex(" "),
            "ascii": "".join(chr(b) if 32 <= b < 127 else "." for b in chunk),
        })
    return rows


doc["head_0x00_0x80"] = hexdump(0, 0x80)
doc["tail_last_0x100"] = hexdump(n - 0x100, 0x100)
doc["around_1273915"] = hexdump(1273915 - 0x40, 0xC0)
doc["around_1276149"] = hexdump(1276149 - 0x40, 0xC0)

# Compression / container magic anywhere in first 0x200 and at tail
magics = {
    "gzip_1f8b": b"\x1f\x8b",
    "zlib_789c": b"\x78\x9c",
    "zlib_78da": b"\x78\xda",
    "bzip2_BZh": b"BZh",
    "lzma_5d0000": b"\x5d\x00\x00",
    "xz_fd377a": b"\xfd7zXZ",
    "zstd_28b52ffd": b"\x28\xb5\x2f\xfd",
    "zip_PK": b"PK\x03\x04",
    "7z": b"7z\xbc\xaf",
}
doc["magic_hits"] = {
    k: [m.start() for m in re.finditer(re.escape(v), rom)][:10] for k, v in magics.items()
}

# Does the file contain its own size as 32-bit LE/BE?
size_forms = {
    "le32": struct.pack("<I", n),
    "be32": struct.pack(">I", n),
    "le32_minus_header": struct.pack("<I", n - 16),
    "be32_minus_header": struct.pack(">I", n - 16),
}
doc["self_size_field_hits"] = {
    k: [m.start() for m in re.finditer(re.escape(v), rom)][:10] for k, v in size_forms.items()
}

# Per-4K entropy and byte-class mix
blocks = []
for off in range(0, n, 0x1000):
    chunk = rom[off:off + 0x1000]
    c = Counter(chunk)
    ent = -sum((v / len(chunk)) * math.log2(v / len(chunk)) for v in c.values())
    blocks.append({
        "offset": off,
        "entropy_bits_per_byte": round(ent, 3),
        "ff_fraction": round(chunk.count(0xFF) / len(chunk), 3),
        "zero_fraction": round(chunk.count(0x00) / len(chunk), 3),
    })
doc["block_count_4k"] = len(blocks)
doc["entropy_min"] = min(b["entropy_bits_per_byte"] for b in blocks)
doc["entropy_max"] = max(b["entropy_bits_per_byte"] for b in blocks)
doc["entropy_mean"] = round(sum(b["entropy_bits_per_byte"] for b in blocks) / len(blocks), 3)
doc["blocks"] = blocks

# Longest zero run and longest FF run
def longest_run(byte):
    best = (0, 0)
    cur_start, cur_len = None, 0
    for i, b in enumerate(rom):
        if b == byte:
            if cur_start is None:
                cur_start = i
            cur_len += 1
            if cur_len > best[1]:
                best = (cur_start, cur_len)
        else:
            cur_start, cur_len = None, 0
    return {"start": best[0], "length": best[1]}


doc["longest_zero_run"] = longest_run(0x00)
doc["longest_ff_run"] = longest_run(0xFF)

# ASCII strings >= 6 chars in the last 0x2000 bytes
tail = rom[-0x2000:]
doc["strings_last_0x2000"] = [
    {"offset": n - 0x2000 + m.start(), "text": m.group().decode("ascii")}
    for m in re.finditer(rb"[\x20-\x7E]{6,}", tail)
][:60]

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")
for key in ("head_0x00_0x80", "tail_last_0x100", "around_1273915", "around_1276149"):
    print("==", key)
    for row in doc[key]:
        print("%08X  %-47s  %s" % (row["offset"], row["hex"], row["ascii"]))
print("== magic_hits", json.dumps(doc["magic_hits"]))
print("== self_size_field_hits", json.dumps(doc["self_size_field_hits"]))
print("== entropy", doc["entropy_min"], doc["entropy_max"], doc["entropy_mean"], "blocks", doc["block_count_4k"])
print("== longest_zero_run", doc["longest_zero_run"], "longest_ff_run", doc["longest_ff_run"])
print("== strings_last_0x2000", json.dumps(doc["strings_last_0x2000"], indent=1))
