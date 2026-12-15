#!/usr/bin/env python3
"""Phase 2 / Priority D: payload reconstruction candidates.

Read-only. Builds seven reconstruction candidates from the record chain, writes
each one under reconstructed/, and writes a full byte-provenance map for each so
every reconstructed byte can be traced to a record index and a file offset.

Each rule returns contiguous pieces with their true source offset, so a rule
that removes bytes still has an exact map.

No candidate is declared correct. The comparison table reports measured
properties only.
"""
import bisect
import hashlib
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p2_lib as L

rom = L.load_rom()
recs = L.walk(rom)
out = L.outdir()
recdir = out / "reconstructed"
(recdir / "traceability").mkdir(parents=True, exist_ok=True)

body = [(i, o, l) for i, (o, l) in enumerate(recs) if l == 60]
allsix = [(i, o, l) for i, (o, l) in enumerate(recs)]


def p(i, o, l):
    return L.payload(rom, o, l)


# rule -> (description, function(record) -> [(bytes, absolute source offset)])
RULES = [
    ("r1_payload54", "payload as-is, 54 bytes per 60-byte record",
     lambda i, o, l: [(p(i, o, l), o + 5)], body),
    ("r2_no_address50", "drop the 4-byte ascending word, 50 bytes per record",
     lambda i, o, l: [(p(i, o, l)[4:], o + 9)], body),
    ("r3_words52", "keep 13 aligned words, drop the last 2 bytes, 52 bytes per record",
     lambda i, o, l: [(p(i, o, l)[:52], o + 5)], body),
    ("r4_no_const_byte53", "remove payload byte 3 (always 0x30), 53 bytes per record",
     lambda i, o, l: [(p(i, o, l)[:3], o + 5), (p(i, o, l)[4:], o + 9)], body),
    ("r5_all_records", "every record, payload of its natural length (includes 14 exceptions)",
     lambda i, o, l: [(p(i, o, l), o + 5)], allsix),
    ("r6_no_addr_no_tail48", "drop the ascending word and the last 2 bytes, 48 bytes per record",
     lambda i, o, l: [(p(i, o, l)[4:52], o + 9)], body),
    ("r7_field_and_payload58", "field plus payload, 58 bytes per record",
     lambda i, o, l: [(rom[o + 1:o + l - 1], o + 1)], body),
]


def build(fn, members):
    chunks = []
    segs = []
    pos = 0
    for rec in members:
        for data, src in fn(*rec):
            if not data:
                continue
            segs.append((pos, len(data), rec[0], src))
            pos += len(data)
            chunks.append(data)
    return b"".join(chunks), segs


def window_stats(stream, win=256):
    cls = Counter()
    ent = []
    zeros = 0
    for i in range(0, len(stream), win):
        w = stream[i:i + win]
        if not w:
            continue
        z = w.count(0) / len(w)
        e = L.entropy_bytes(w)
        ent.append(e)
        zeros += w.count(0)
        if z > 0.9:
            cls["zero_fill"] += 1
        elif e >= 7.2:
            cls["high_entropy"] += 1
        elif e < 4.0:
            cls["low_entropy"] += 1
        else:
            cls["mixed"] += 1
    return {
        "window_classes": dict(cls),
        "window_entropy_mean": round(sum(ent) / len(ent), 4) if ent else 0.0,
        "window_entropy_min": round(min(ent), 4) if ent else 0.0,
        "window_entropy_max": round(max(ent), 4) if ent else 0.0,
        "zero_byte_pct": round(100.0 * zeros / len(stream), 4) if stream else 0.0,
    }


def ascii_runs(stream, minlen=6):
    runs = 0
    cur = 0
    longest = 0
    for x in stream:
        if 32 <= x < 127:
            cur += 1
            longest = max(longest, cur)
        else:
            if cur >= minlen:
                runs += 1
            cur = 0
    if cur >= minlen:
        runs += 1
    return runs, longest


rng = random.Random(20261215)
comparison = []
detail = {}
for rule_id, desc, fn, members in RULES:
    stream, segs = build(fn, members)
    (recdir / (rule_id + ".bin")).write_bytes(stream)

    with (recdir / "traceability" / (rule_id + ".tsv")).open("w", encoding="utf-8", newline="\n") as f:
        f.write("stream_start\tstream_length\trecord_index\tsource_file_offset\n")
        for s in segs:
            f.write("%d\t%d\t%d\t%d\n" % s)

    sstarts = [s[0] for s in segs]
    ok = tries = 0
    for _ in range(4000):
        pos = rng.randrange(0, len(stream))
        k = bisect.bisect_right(sstarts, pos) - 1
        if k < 0:
            continue
        start, ln, i, foff = segs[k]
        if pos >= start + ln:
            continue
        tries += 1
        if stream[pos] == rom[foff + (pos - start)]:
            ok += 1
    wsp = window_stats(stream)
    runs, longest = ascii_runs(stream)
    info = {
        "rule_id": rule_id,
        "description": desc,
        "records_included": len(members),
        "records_total": len(recs),
        "records_excluded": len(recs) - len(members),
        "excluded_reason": "" if len(members) == len(recs) else "60-byte body filter",
        "segments": len(segs),
        "stream_size": len(stream),
        "size_mod4": len(stream) % 4,
        "sha256": hashlib.sha256(stream).hexdigest(),
        "sha256_16": hashlib.sha256(stream).hexdigest()[:16],
        "provenance_samples": tries,
        "provenance_match_pct": L.rate(ok, tries),
        "entropy_whole": L.entropy_bytes(stream),
        "zero_byte_pct": wsp["zero_byte_pct"],
        "ff_byte_pct": round(100.0 * stream.count(0xFF) / len(stream), 4),
        "ascii_runs_min6": runs,
        "longest_ascii_run": longest,
        "window_classes": wsp["window_classes"],
        "window_entropy_mean": wsp["window_entropy_mean"],
    }
    comparison.append(info)
    detail[rule_id] = info
    print("%-24s %8d bytes mod4=%d segs=%d prov=%s%% ent=%.2f %s" % (
        rule_id, len(stream), len(stream) % 4, len(segs),
        info["provenance_match_pct"], info["entropy_whole"], wsp["window_classes"]))

# ---- r8: sparse address-mapped layout, map only --------------------------
vals = [(i, o, int.from_bytes(p(i, o, l)[:4], "big")) for i, o, l in body]
base = min(v for _, _, v in vals)
span = max(v for _, _, v in vals) - base
offsets = sorted(v - base for _, _, v in vals)
overlaps = sum(1 for a, b in zip(offsets, offsets[1:]) if b - a < 54)
gaps = sum(1 for a, b in zip(offsets, offsets[1:]) if b - a > 54)
with (recdir / "r8_sparse_address_map.tsv").open("w", encoding="utf-8", newline="\n") as f:
    f.write("record_index\tsource_file_offset\tfirst_payload_word\tmapped_offset\tmapped_offset_hex\n")
    for i, o, v in vals:
        f.write("%d\t%d\t0x%08X\t%d\t0x%X\n" % (i, o, v, v - base, v - base))
addr_mapped = {
    "rule_id": "r8_sparse_address_map",
    "description": "payloads placed at (ascending word - min) in a sparse image; map only",
    "records_included": len(vals),
    "span_bytes": span,
    "span_hex": "0x%X" % span,
    "overlapping_placements": overlaps,
    "gap_placements": gaps,
    "density_pct": round(100.0 * 54 * len(vals) / span, 4),
    "note": "no .bin written: a 1.07 GB zero-filled image would add bytes that are not in the input",
}
comparison.append(addr_mapped)

cols = ["rule_id", "description", "records_included", "records_total", "records_excluded",
        "excluded_reason", "segments", "stream_size", "size_mod4", "sha256_16",
        "provenance_samples", "provenance_match_pct", "entropy_whole", "zero_byte_pct",
        "ff_byte_pct", "ascii_runs_min6", "longest_ascii_run", "window_classes",
        "window_entropy_mean", "span_bytes", "overlapping_placements", "gap_placements",
        "density_pct", "note"]
with (out / "reconstruction_comparison.tsv").open("w", encoding="utf-8", newline="\n") as f:
    f.write("\t".join(cols + ["architecture_compatibility", "branch_target_consistency"]) + "\n")
    for c in comparison:
        f.write("\t".join(str(c.get(k, "")) for k in cols) + "\t\t\n")

L.dump(out / "raw" / "reconstruction.json", {
    "input": {"path": str(L.ROM_PATH), **L.hashes(rom)},
    "rules": detail,
    "r8_sparse_address_map": addr_mapped,
})
print("wrote", len(detail), "binaries and r8 map")
