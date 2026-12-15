#!/usr/bin/env python3
"""Phase 2 / Priority E: independent disassembly samples and branch targets.

Read-only. Uses capstone for the instruction text. Branch targets are computed
from the instruction encoding in this script, so the control-flow check does not
depend on the disassembler's own target arithmetic.

Every sample and every branch row carries the record index and file offset of
its source bytes, taken from the traceability map of the reconstruction.
"""
import bisect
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
sdir = out / "disassembly_samples"
sdir.mkdir(parents=True, exist_ok=True)

BINS = ["r3_words52", "r6_no_addr_no_tail48", "r1_payload54"]
SAMPLE = 512
LABELS = [("start", 0), ("quarter", 0.25), ("middle", 0.5), ("three_quarter", 0.75)]


def load_map(rule_id):
    starts, rows = [], []
    with (recdir / "traceability" / (rule_id + ".tsv")).open(encoding="utf-8") as f:
        next(f)
        for line in f:
            a, ln, idx, src = line.rstrip("\n").split("\t")
            starts.append(int(a))
            rows.append((int(a), int(ln), int(idx), int(src)))
    return starts, rows


def source_of(starts, rows, pos):
    k = bisect.bisect_right(starts, pos) - 1
    if k < 0 or pos >= rows[k][0] + rows[k][1]:
        return None
    a, ln, idx, src = rows[k]
    return idx, src + (pos - a)


def ppc_targets(stream):
    n = len(stream)
    for i in range(0, n - 3, 4):
        w = int.from_bytes(stream[i:i + 4], "big")
        op = w >> 26
        if op == 18:
            li = w & 0x03FFFFFC
            if li & 0x02000000:
                li -= 0x04000000
            yield i, w, ("bl" if w & 1 else "b"), (li if (w >> 1) & 1 else i + li)
        elif op == 16:
            bd = w & 0xFFFC
            if bd & 0x8000:
                bd -= 0x10000
            yield i, w, ("bcl" if w & 1 else "bc"), (bd if (w >> 1) & 1 else i + bd)


def sh_targets(stream):
    n = len(stream)
    for i in range(0, n - 1, 2):
        h = (stream[i] << 8) | stream[i + 1]
        if (h & 0xF000) == 0xA000:
            d = h & 0xFFF
            if d & 0x800:
                d -= 0x1000
            yield i, h, "bra", i + 4 + 2 * d
        elif (h & 0xF000) == 0xB000:
            d = h & 0xFFF
            if d & 0x800:
                d -= 0x1000
            yield i, h, "bsr", i + 4 + 2 * d
        elif (h & 0xFF00) in (0x8900, 0x8B00, 0x8D00, 0x8F00):
            d = h & 0xFF
            if d & 0x80:
                d -= 0x100
            yield i, h, "bt/bf", i + 4 + 2 * d


def write_sample(rule_id, arch, label, pos, stream, starts, rows):
    width = 4 if arch == "ppc32_be" else 2
    md = Cs(CS_ARCH_PPC, CS_MODE_BIG_ENDIAN | CS_MODE_32) if arch == "ppc32_be" \
        else Cs(CS_ARCH_SH, CS_MODE_SH2 | CS_MODE_BIG_ENDIAN)
    pos = pos - (pos % width)
    chunk = stream[pos:pos + SAMPLE]
    src = source_of(starts, rows, pos)
    src_end = source_of(starts, rows, min(pos + SAMPLE - 1, len(stream) - 1))
    path = sdir / ("%s_%s_%s_0x%X.txt" % (rule_id, arch, label, pos))
    with path.open("w", encoding="utf-8", newline="\n") as f:
        f.write("# reconstruction: %s\n# arch: %s\n" % (rule_id, arch))
        f.write("# stream offset: %d (0x%X)\n" % (pos, pos))
        f.write("# source record at sample start: %s\n" % (src,))
        f.write("# source record at sample end: %s\n" % (src_end,))
        f.write("# bytes: stream[%d:%d]\n#\n" % (pos, pos + len(chunk)))
        for ins in md.disasm(chunk, pos):
            f.write("%08X  %-16s  %-10s %s\n" % (
                ins.address, ins.bytes.hex(), ins.mnemonic, ins.op_str))
    return path


branch_rows = []
agg = {}
for rid in BINS:
    stream = (recdir / (rid + ".bin")).read_bytes()
    starts, rows = load_map(rid)
    for arch in ("ppc32_be", "sh2_be"):
        for label, frac in LABELS:
            pos = int(len(stream) * frac)
            write_sample(rid, arch, label, pos, stream, starts, rows)
        # aggregate branch statistics over the whole stream, plus rows for sample windows
        gen = ppc_targets(stream) if arch == "ppc32_be" else sh_targets(stream)
        width = 4 if arch == "ppc32_be" else 2
        n = len(stream)
        stats = Counter()
        sample_spans = [(int(len(stream) * fr), int(len(stream) * fr) + SAMPLE) for _, fr in LABELS]
        for off, ins, kind, target in gen:
            stats["direct"] += 1
            inside = 0 <= target < n
            if inside:
                stats["inside"] += 1
                if target % width == 0:
                    stats["aligned"] += 1
                else:
                    stats["unaligned"] += 1
                tsrc = source_of(starts, rows, target)
                if tsrc is None:
                    stats["target_not_mapped"] += 1
                else:
                    stats["target_mapped"] += 1
                    rec_len = recs[tsrc[0]][1]
                    if rec_len != 60:
                        stats["target_in_exceptional_record"] += 1
            else:
                stats["outside"] += 1
            in_sample = any(a <= off < b for a, b in sample_spans)
            if in_sample:
                tsrc = source_of(starts, rows, target) if inside else None
                branch_rows.append({
                    "reconstruction": rid, "arch": arch,
                    "branch_stream_offset": off,
                    "branch_stream_offset_hex": "0x%X" % off,
                    "instruction_hex": ins.to_bytes(width, "big").hex(),
                    "kind": kind, "target_stream_offset": target,
                    "target_hex": "0x%X" % target,
                    "target_in_stream": "yes" if inside else "no",
                    "target_aligned": ("yes" if target % width == 0 else "no") if inside else "",
                    "target_record_index": tsrc[0] if tsrc else "",
                    "target_file_offset": tsrc[1] if tsrc else "",
                    "source_record_index": (source_of(starts, rows, off) or ["", ""])[0],
                })
        agg["%s|%s" % (rid, arch)] = dict(stats)
        print(rid, arch, dict(stats))

cols = ["reconstruction", "arch", "branch_stream_offset", "branch_stream_offset_hex",
        "instruction_hex", "kind", "target_stream_offset", "target_hex",
        "target_in_stream", "target_aligned", "target_record_index",
        "target_file_offset", "source_record_index"]
with (out / "branch_target_analysis.tsv").open("w", encoding="utf-8", newline="\n") as f:
    f.write("\t".join(cols) + "\n")
    for r in branch_rows:
        f.write("\t".join(str(r[c]) for c in cols) + "\n")

L.dump(out / "raw" / "branch.json", {
    "aggregate_full_stream": agg,
    "sampled_windows_bytes": SAMPLE,
    "branch_rows_written": len(branch_rows),
    "note": "per-branch rows are for four 512-byte windows per stream; aggregates cover the whole stream",
})
print("branch rows", len(branch_rows))
