#!/usr/bin/env python3
"""Phase 2 / Priority A: exact string provenance.

Read-only. Searches exact byte patterns in the canonical ROM and in the 19
sibling DAT files. Every hit is mapped to a record, to a payload position and
to its context. Strings that are absent are reported as absent.

No hit is promoted to an identity claim. This script only reports bytes.
"""
import bisect
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p2_lib as L

STRINGS = [
    "ERCOSEK", "V4Y", "0.1.16", "MPC555", "JD60B", "4BEJD500",
    "23701JD60B", "JD59C", "26013", "3M0450103M04", "10122581AA",
    "0CA3M04503M04500", "10160891AA",
]
ENCODINGS = ("ascii", "utf-16-le", "utf-16-be")

rom = L.load_rom()
recs = L.walk(rom)
out = L.outdir()
starts = [o for o, _ in recs]
ends = [o + l for o, l in recs]

assert sum(l for _, l in recs) == len(rom)


def find_all(hay, needle):
    hits = []
    i = hay.find(needle)
    while i != -1:
        hits.append(i)
        i = hay.find(needle, i + 1)
    return hits


def locate(offset):
    i = bisect.bisect_right(starts, offset) - 1
    if i < 0:
        return None
    off, ln = recs[i]
    if offset >= off + ln:
        return None
    return i, off, ln


rows = []
for s in STRINGS:
    for enc in ENCODINGS:
        try:
            needle = s.encode(enc)
        except UnicodeEncodeError:
            continue
        for off in find_all(rom, needle):
            loc = locate(off)
            ci = L.printable(rom[max(0, off - 64):off])
            co = L.printable(rom[off + len(needle):off + len(needle) + 64])
            if loc is None:
                rows.append(dict(string=s, encoding=enc, offset=off,
                                 matched_hex=needle.hex(), length=len(needle),
                                 record_index="", record_offset="", record_length="",
                                 record_field_hex="", payload_rel="",
                                 crosses_boundary="", record_class="outside_records",
                                 context_before_ascii=ci, context_after_ascii=co))
                continue
            i, o, ln = loc
            in_field = o + 1 <= off < o + L.PAYLOAD_OFFSET
            rows.append(dict(
                string=s, encoding=enc, offset=off, matched_hex=needle.hex(),
                length=len(needle), record_index=i, record_offset=o,
                record_length=ln, record_field_hex=rom[o + 1:o + 5].hex(),
                payload_rel=off - (o + L.PAYLOAD_OFFSET),
                crosses_boundary="yes" if off + len(needle) > o + ln else "no",
                record_class=L.record_class(i, ln),
                in_field_region="yes" if in_field else "no",
                context_before_ascii=ci, context_after_ascii=co))

cols = ["string", "encoding", "offset_dec", "offset_hex", "length", "matched_hex",
        "record_index", "record_offset", "record_length", "record_field_hex",
        "payload_rel", "in_field_region", "crosses_record_boundary", "record_class",
        "context_before_ascii", "context_after_ascii"]
with (out / "string_occurrences.tsv").open("w", encoding="utf-8", newline="\n") as f:
    f.write("\t".join(cols) + "\n")
    for r in rows:
        f.write("\t".join([
            r["string"], r["encoding"], str(r["offset"]), "0x%X" % r["offset"],
            str(r["length"]), r["matched_hex"], str(r["record_index"]),
            str(r["record_offset"]), str(r["record_length"]), r["record_field_hex"],
            str(r["payload_rel"]), r.get("in_field_region", ""), r["crosses_boundary"],
            r["record_class"], r["context_before_ascii"], r["context_after_ascii"]]) + "\n")

# Per string: total hits and presence summary
present = {}
for s in STRINGS:
    hits = [r for r in rows if r["string"] == s]
    present[s] = {
        "total_hits": len(hits),
        "encodings_present": sorted({r["encoding"] for r in hits}),
        "offsets_hex": ["0x%X" % r["offset"] for r in hits],
        "absent": len(hits) == 0,
    }

# ---- cross-file search -----------------------------------------------------
dats = L.load_dats()
dat_rows = []
for name in sorted(dats):
    b = dats[name]
    h = L.hashes(b)
    for s in STRINGS:
        for enc in ("ascii", "utf-16-le"):
            needle = s.encode(enc)
            hits = find_all(b, needle)
            dat_rows.append({
                "file": name, "file_size": h["size"], "file_sha256": h["sha256"],
                "string": s, "encoding": enc, "hits": len(hits),
                "first_offset": hits[0] if hits else "",
                "in_first_67_bytes": "yes" if hits and hits[0] < 67 else "no",
            })

with (out / "string_cross_file_comparison.tsv").open("w", encoding="utf-8", newline="\n") as f:
    f.write("file\tfile_size\tfile_sha256\tstring\tencoding\thits\tfirst_offset\tin_first_67_bytes\n")
    for r in dat_rows:
        f.write("%s\t%d\t%s\t%s\t%s\t%d\t%s\t%s\n" % (
            r["file"], r["file_size"], r["file_sha256"], r["string"], r["encoding"],
            r["hits"], r["first_offset"], r["in_first_67_bytes"]))

dat_summary = {}
for name in sorted(dats):
    hits = [r for r in dat_rows if r["file"] == name and r["hits"]]
    dat_summary[name] = {
        "size": len(dats[name]),
        "strings_found": sorted({r["string"] for r in hits}),
        "total_hits": sum(r["hits"] for r in hits),
    }

L.dump(out / "raw" / "strings.json", {
    "input": {"path": str(L.ROM_PATH), **L.hashes(rom)},
    "strings_searched": STRINGS,
    "encodings": list(ENCODINGS),
    "rom": present,
    "rom_occurrences": rows,
    "dat_summary": dat_summary,
    "dat_occurrences": dat_rows,
})
print("string hits in ROM:")
for s, v in present.items():
    print("  %-18s %-3d %s" % (s, v["total_hits"], v["offsets_hex"][:6]))
print("DAT files:", len(dats))
print("DAT strings found:", {k: v["strings_found"] for k, v in dat_summary.items() if v["strings_found"]})
print("rows:", len(rows))
