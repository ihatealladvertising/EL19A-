#!/usr/bin/env python3
"""Shared read-only helpers for JD60B Phase 3.

Reuses the Phase 2 walker and checks the input hashes. It never writes to the
input, to Phase 0, to Phase 1 or to Phase 2. The record layout and the r9
address image are taken from Phase 2 as established facts.
"""
import bisect
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
P2 = HERE.parent / "jd60b_phase2_revised"
sys.path.insert(0, str(P2))
import p2_lib as L  # noqa: E402  (Phase 2 helper, read-only)

ROM = L.ROM_PATH
OUT = HERE
RAW = OUT / "raw"

INTERNAL_BASE = 0x00400000        # IMMR[ISB]=001, see memory_map_normalized.tsv
INTERNAL_SIZE = 0x00400000
VARIANTS = ["MPC555", "MPC561/MPC562"]
PPC_COMMON = set(range(14, 24)) | set(range(31, 48))
# Phase 2 code/data boundary: blocks at 0x840000 and above are the data zone
# (first block 0x840000, record 17556, starts with an ASCII string).
DATA_ZONE_FIRST_RECORD = 17556


def load_rom():
    return L.load_rom()


def walk(rom):
    return L.walk(rom)


def payload(rom, off, ln):
    return L.payload(rom, off, ln)


def blocks(rom):
    """One dict per record that is a block (all records except record 0)."""
    recs = walk(rom)
    rows = []
    for i, (o, l) in enumerate(recs):
        p = payload(rom, o, l)
        if i == 0:
            continue
        A = int.from_bytes(p[0:3], "big")
        Lb = p[3]
        rows.append(dict(i=i, o=o, l=l, A=A, L=Lb, body=p[4:4 + Lb], tail=p[4 + Lb:]))
    return rows


def code_like(body):
    ws = [int.from_bytes(body[k:k + 4], "big") for k in range(0, len(body) - 3, 4)]
    if not ws:
        return False
    return 100.0 * sum(1 for w in ws if (w >> 26) in PPC_COMMON) / len(ws) >= 80.0


def zone(record_index):
    return "data_zone" if record_index >= DATA_ZONE_FIRST_RECORD else "code_zone"


def block_lookup(bl):
    """Return (starts, by_start) for mapping a stream offset to a block."""
    by_start = {}
    pos = 0
    for b in bl:
        by_start[pos] = b
        pos += b["L"]
    return sorted(by_start), by_start


def block_at(starts, by_start, stream_off):
    k = bisect.bisect_right(starts, stream_off) - 1
    if k < 0:
        return None
    b = by_start[starts[k]]
    if stream_off >= starts[k] + b["L"]:
        return None
    return b


def dump(name, obj):
    RAW.mkdir(parents=True, exist_ok=True)
    (RAW / name).write_text(json.dumps(obj, indent=1) + "\n", encoding="utf-8")


def hexs(a, w=8):
    return "0x%0*X" % (w, a & 0xFFFFFFFF)


def load_map():
    """Read memory_map_normalized.tsv into a list of dicts with int bounds."""
    rows = []
    with (OUT / "memory_map_normalized.tsv").open(encoding="utf-8") as f:
        head = f.readline().rstrip("\n").split("\t")
        for line in f:
            if not line.strip():
                continue
            r = dict(zip(head, line.rstrip("\n").split("\t")))
            r["offset_start_int"] = int(r["offset_start"], 16)
            r["offset_end_int"] = int(r["offset_end"], 16)
            r["abs_start_int"] = int(r["abs_start_base_400000"], 16)
            r["abs_end_int"] = int(r["abs_end_base_400000"], 16)
            rows.append(r)
    return rows


def region_of_offset(off, regions, variant):
    """Return the region dict for an offset in the internal block, or None."""
    for r in regions:
        if r["variant"] != variant:
            continue
        if r["offset_start_int"] <= off <= r["offset_end_int"]:
            return r
    return None


def refs_from_stream(stream):
    """Absolute references computed from the r6 stream, same rule as Phase 2."""
    words = [int.from_bytes(stream[k:k + 4], "big") for k in range(0, len(stream) - 3, 4)]
    refs = []
    for k, w in enumerate(words):
        op = w >> 26
        if op == 15:
            rt = (w >> 21) & 0x1F
            imm = w & 0xFFFF
            if imm == 0:
                continue
            for j in range(k + 1, min(k + 4, len(words))):
                w2 = words[j]
                if (w2 >> 26) == 14 and ((w2 >> 21) & 0x1F) == rt and ((w2 >> 16) & 0x1F) == rt:
                    lo = w2 & 0xFFFF
                    if lo & 0x8000:
                        lo -= 0x10000
                    refs.append(dict(addr=(imm << 16) + lo, stream_off=k * 4, pair_off=j * 4,
                                     kind="lis+addi", word=w))
                    break
        elif op == 18 and ((w >> 1) & 1):
            li = w & 0x03FFFFFC
            if li & 0x02000000:
                li -= 0x04000000
            refs.append(dict(addr=li, stream_off=k * 4, pair_off=k * 4, kind="b_abs", word=w))
    return refs


def branches_from_blocks(bl):
    """Direct branches in the r9 image, from block words aligned on block start.

    Same rule as Phase 2 p2_image24.py. Target arithmetic is done from the
    instruction encoding, not from a disassembler.
    """
    for b in bl:
        base = b["A"]
        body = b["body"]
        for k in range(0, len(body) - 3, 4):
            w = int.from_bytes(body[k:k + 4], "big")
            op = w >> 26
            here = base + k
            if op == 18:
                li = w & 0x03FFFFFC
                if li & 0x02000000:
                    li -= 0x04000000
                yield dict(target=(li if (w >> 1) & 1 else here + li), here=here,
                           op=op, word=w, block=b)
            elif op == 16:
                bd = w & 0xFFFC
                if bd & 0x8000:
                    bd -= 0x10000
                yield dict(target=(bd if (w >> 1) & 1 else here + bd), here=here,
                           op=op, word=w, block=b)
