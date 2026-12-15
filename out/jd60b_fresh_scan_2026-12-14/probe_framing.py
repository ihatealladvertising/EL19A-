#!/usr/bin/env python3
"""Third read-only probe: quantify the repeated record framing in 23701JD60B.bin."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

SRC = Path(sys.argv[1])
OUT = Path(sys.argv[2])
rom = SRC.read_bytes()
n = len(rom)

MARKER = bytes.fromhex("b815f13482")
hits = [m.start() for m in re.finditer(re.escape(MARKER), rom)]
gaps = Counter(b - a for a, b in zip(hits, hits[1:]))
doc = {
    "marker_hex": MARKER.hex(),
    "marker_count": len(hits),
    "first_offsets": hits[:12],
    "last_offsets": hits[-6:],
    "gap_histogram_top": [{"gap": g, "count": c} for g, c in gaps.most_common(10)],
    "marker_mod_64": Counter(h % 64 for h in hits).most_common(8),
    "marker_mod_16": Counter(h % 16 for h in hits).most_common(8),
    "coverage_first_to_last": (hits[-1] - hits[0]) if hits else 0,
    "size_bytes": n,
}

# Byte that follows each marker (record type / length candidate)
doc["byte_after_marker"] = Counter(rom[h + 5] for h in hits).most_common(12)

# Does a 64-byte grid starting at the first marker explain the file length?
if hits:
    first = hits[0]
    doc["first_marker_offset"] = first
    doc["bytes_before_first_marker"] = first
    doc["file_end_minus_last_marker"] = n - hits[-1]

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")
print(json.dumps(doc, indent=2, sort_keys=True))
