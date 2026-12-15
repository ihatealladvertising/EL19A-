#!/usr/bin/env python3
"""Phase 1 / Investigation A: record boundary validation.

Read-only. Walks the file record by record using the length byte, then checks
that the 4-byte tag sits at the expected place. Writes record_index.tsv and
raw/records.json.

No semantic claim is made about any field.
"""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

SRC = Path(sys.argv[1])
OUTDIR = Path(sys.argv[2])
RAW = OUTDIR / "raw"
RAW.mkdir(parents=True, exist_ok=True)

rom = SRC.read_bytes()
n = len(rom)
TAG_EXPECTED = bytes.fromhex("15f13482")

records = []
off = 0
errors = []
while off < n:
    if off + 5 > n:
        errors.append({"offset": off, "error": "fewer than 5 bytes left"})
        break
    b0 = rom[off]
    length = (b0 & 0x3F) + 4
    tag = rom[off + 1:off + 5]
    if off + length > n:
        errors.append({"offset": off, "error": "length runs past end of file",
                       "length": length})
        break
    records.append({
        "index": len(records),
        "offset": off,
        "length": length,
        "len_byte": b0,
        "len_byte_bits76": (b0 >> 6) & 0x3,
        "len_byte_low6": b0 & 0x3F,
        "tag_hex": tag.hex(),
        "tag_ok": tag == TAG_EXPECTED,
        "payload_offset": off + 5,
        "payload_len": length - 5,
        "payload_sha256": hashlib.sha256(rom[off + 5:off + length]).hexdigest(),
        "record_sha256": hashlib.sha256(rom[off:off + length]).hexdigest(),
    })
    off += length

tiling_ok = (off == n)
lengths = Counter(r["length"] for r in records)
tags = Counter(r["tag_hex"] for r in records)
bits76 = Counter(r["len_byte_bits76"] for r in records)

# Independent check: does the 4-byte tag occur anywhere else?
import re
tag_hits = [m.start() for m in re.finditer(re.escape(TAG_EXPECTED), rom)]
expected_tag_offsets = {r["offset"] + 1 for r in records if r["tag_ok"]}
extra_tag_hits = [h for h in tag_hits if h not in expected_tag_offsets]

# Records that are not 60 bytes long
irregular = [r for r in records if r["length"] != 60]

# Does every record end exactly where the next one starts? (implied by the walk)
summary = {
    "input_path": str(SRC),
    "size_bytes": n,
    "sha256": hashlib.sha256(rom).hexdigest(),
    "md5": hashlib.md5(rom).hexdigest(),
    "record_count": len(records),
    "tiling_covers_file_exactly": tiling_ok,
    "walk_end_offset": off,
    "length_histogram": [{"length": k, "count": v} for k, v in sorted(lengths.items())],
    "len_byte_bits76_histogram": [{"bits": k, "count": v} for k, v in sorted(bits76.items())],
    "tag_histogram": [{"tag": k, "count": v} for k, v in tags.most_common()],
    "tag_occurrences_in_file": len(tag_hits),
    "tag_occurrences_at_record_header": len(expected_tag_offsets),
    "tag_occurrences_elsewhere": extra_tag_hits,
    "irregular_record_count": len(irregular),
    "irregular_records": [{k: r[k] for k in ("index", "offset", "length", "len_byte", "tag_hex")}
                          for r in irregular],
    "parse_errors": errors,
    "first_record_bytes_hex": rom[:records[0]["length"]].hex() if records else "",
}
(RAW / "records.json").write_text(json.dumps({"summary": summary, "records": records},
                                             indent=1) + "\n", encoding="utf-8")

with (OUTDIR / "record_index.tsv").open("w", encoding="utf-8", newline="\n") as f:
    f.write("record_index\tabs_offset\tlength\tlen_byte\tlen_byte_bits76\t"
            "tag_hex\ttag_matches_15f13482\tpayload_offset\tpayload_len\t"
            "payload_sha256_16\trecord_sha256_16\tcluster_id\n")
    for r in records:
        f.write("%d\t%d\t%d\t0x%02X\t%d\t%s\t%s\t%d\t%d\t%s\t%s\t\n" % (
            r["index"], r["offset"], r["length"], r["len_byte"],
            r["len_byte_bits76"], r["tag_hex"],
            "yes" if r["tag_ok"] else "no", r["payload_offset"], r["payload_len"],
            r["payload_sha256"][:16], r["record_sha256"][:16]))

print(json.dumps(summary, indent=1))
