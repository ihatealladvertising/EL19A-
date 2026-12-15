#!/usr/bin/env python3
"""Read-only byte-level probe of 23701JD60B.bin.

Records direct observations only: size, hashes, header words, erased runs,
non-0xFF extents, ASCII tokens and their offsets. Makes no identity claim.
"""
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

SRC = Path(sys.argv[1])
OUT = Path(sys.argv[2])
rom = SRC.read_bytes()

doc = {
    "input_path": str(SRC),
    "size_bytes": len(rom),
    "sha256": hashlib.sha256(rom).hexdigest(),
    "md5": hashlib.md5(rom).hexdigest(),
}

# Header / first words
doc["first_64_bytes_hex"] = rom[:64].hex()
doc["first_16_words_be"] = ["0x%08X" % w for w in struct.unpack_from(">16I", rom, 0)]
doc["last_32_bytes_hex"] = rom[-32:].hex()

# Erased (0xFF) runs and non-FF extents
runs = []
start = None
for i, b in enumerate(rom):
    if b == 0xFF:
        if start is None:
            start = i
    else:
        if start is not None:
            runs.append((start, i))
            start = None
if start is not None:
    runs.append((start, len(rom)))
big = [r for r in runs if r[1] - r[0] >= 0x1000]
doc["ff_run_count"] = len(runs)
doc["ff_bytes_total"] = sum(b - a for a, b in runs)
doc["ff_runs_ge_4k"] = [{"start": a, "end_exclusive": b, "length": b - a} for a, b in big]
doc["first_non_ff_offset"] = next((i for i, b in enumerate(rom) if b != 0xFF), None)
doc["last_non_ff_offset"] = next((len(rom) - 1 - i for i, b in enumerate(reversed(rom)) if b != 0xFF), None)

# ASCII tokens of interest
tokens = {}
for pat in (rb"4BEJD500", rb"JD60B", rb"DATABASE", rb"SH70[0-9A-Z]{2,6}", rb"LOADER[0-9A-Z]{2,6}"):
    hits = [m.start() for m in re.finditer(pat, rom)]
    tokens[pat.decode()] = {"count": len(hits), "offsets": hits[:20]}
doc["token_hits"] = tokens

# Printable ASCII strings >= 8 chars in first 0x2000 and around 4BEJD500
def strings(buf, base, minlen=8):
    out = []
    for m in re.finditer(rb"[\x20-\x7E]{%d,}" % minlen, buf):
        out.append({"offset": base + m.start(), "text": m.group().decode("ascii")})
    return out

doc["strings_first_0x2000"] = strings(rom[:0x2000], 0)[:40]
hit = tokens["4BEJD500"]["offsets"]
if hit:
    a = max(0, hit[0] - 0x100)
    doc["strings_around_4BEJD500"] = strings(rom[a:hit[0] + 0x100], a)[:40]

# 0x00 runs (padding) and byte histogram summary
doc["zero_bytes_total"] = rom.count(0)
doc["distinct_byte_values"] = len(set(rom))

# SH-2 vector table plausibility (first 256 longwords)
vecs = struct.unpack_from(">256I", rom, 0)
doc["vector0_reset_pc"] = "0x%08X" % vecs[0]
doc["vector1_reset_sp"] = "0x%08X" % vecs[1]
doc["vectors_in_file_range"] = sum(1 for v in vecs[2:] if 0 < v < len(rom))
doc["vectors_in_ram_range"] = sum(1 for v in vecs[2:] if 0xFFFF0000 <= v <= 0xFFFFFFFF)
doc["vectors_erased"] = sum(1 for v in vecs[2:] if v == 0xFFFFFFFF)

# Size arithmetic
doc["size_hex"] = "0x%X" % len(rom)
doc["size_mod_1024"] = len(rom) % 1024
doc["size_mod_4096"] = len(rom) % 4096
doc["size_minus_0x20000"] = len(rom) - 0x20000

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")
print(json.dumps({k: doc[k] for k in (
    "size_bytes", "sha256", "md5", "first_16_words_be", "ff_run_count",
    "ff_bytes_total", "first_non_ff_offset", "last_non_ff_offset",
    "vector0_reset_pc", "vector1_reset_sp", "vectors_in_file_range",
    "vectors_in_ram_range", "vectors_erased", "size_hex", "size_mod_1024",
    "size_mod_4096", "zero_bytes_total", "distinct_byte_values")}, indent=2))
print("token_hits:", json.dumps(doc["token_hits"], indent=2))
print("ff_runs_ge_4k:", json.dumps(doc["ff_runs_ge_4k"], indent=2))
print("strings_first_0x2000:", json.dumps(doc["strings_first_0x2000"], indent=2))
print("strings_around_4BEJD500:", json.dumps(doc.get("strings_around_4BEJD500"), indent=2))
