"""Task 3/4 - architecture evidence, disassembly and cross-references.

Working hypothesis (tested in the report): ROM file offset == SH CPU address,
i.e. 1 MiB flash mapped at 0x00000000, on-chip RAM in 0xFFFFxxxx.

Usage: python rom_disasm.py
"""
import os
import re
import struct
import sys

import capstone

_HERE = os.path.dirname(os.path.abspath(__file__))
STOCK = os.path.join(_HERE, "EM43A Back To Stock.OsirisROM.romdata.bin")
TUNED = os.path.join(_HERE, "EM43A.OsirisROM.romdata.bin")

PATCH = (0x0BE3EC, 0x0BFF90)      # banner + patch code + signature
PATCH_TAIL = (0x0BFF90, 0x0C0000)  # 56 bytes of trampolines/tables
CAL_PAGES = (0x0C0000, 0x0C2800)   # appended calibration pages
LOW_STUBS = (0x006500, 0x007A00)   # low-region stubs in the erased gap

_ALL_PATCH = (0x0BE3EC, 0x0C2800)
_ALL_LOW = (0x006500, 0x007A00)


def sh():
    for name in ("CS_MODE_SH2", "CS_MODE_SH2A", "CS_MODE_SH4"):
        if hasattr(capstone, name):
            md = capstone.Cs(capstone.CS_ARCH_SH,
                             getattr(capstone, name) | capstone.CS_MODE_BIG_ENDIAN)
            print("# using %s | BIG_ENDIAN" % name)
            return md
    raise SystemExit("capstone has no SH mode")


def be32(d, o):
    return struct.unpack_from(">I", d, o)[0]


def disasm_range(md, d, start, end, out=None, skip_ff=True):
    """SH is fixed 16-bit; decode word by word so one bad word cannot stop
    the sweep.  Returns list of (addr, word, mnemonic, op_str)."""
    insns = []
    off = start
    while off + 1 < end:
        w = (d[off] << 8) | d[off + 1]
        ins = next(md.disasm(d[off:off + 2], off), None)
        if ins is None:
            insns.append((off, w, ".word", "%04x" % w))
        else:
            insns.append((off, w, ins.mnemonic, ins.op_str))
        off += 2
    if skip_ff:
        while insns and insns[-1][1] == 0xFFFF:
            insns.pop()
    if out:
        with open(out, "w", encoding="utf-8") as f:
            for ad, wd, m, o in insns:
                f.write("%06X  %04x  %-10s %s\n" % (ad, wd, m, o))
    return insns


def stats(insns):
    from collections import Counter
    c = Counter(m for _, _, m, _ in insns)
    return {"n": len(insns), "undecoded": c.get(".word", 0),
            "rts": c.get("rts", 0), "nop": c.get("nop", 0),
            "bsr": c.get("bsr", 0), "bra": c.get("bra", 0),
            "jsr": c.get("jsr", 0), "jmp": c.get("jmp", 0),
            "movl_pc": sum(1 for _, w, _, _ in insns if (w >> 12) == 0xD),
            "top": c.most_common(10)}


def movl_literals(md, d, start, end):
    """(insn addr, literal addr, literal BE32) for every mov.l @(disp,pc)."""
    res = []
    for ad, w, m, o in disasm_range(md, d, start, end):
        if (w >> 12) == 0xD:
            la = ((ad + 4) & ~3) + (w & 0xFF) * 4
            if la + 4 <= len(d):
                res.append((ad, la, be32(d, la)))
    return res


def ptr_scan(d, lo, hi, label, skip=None):
    hits = []
    for o in range(0, len(d) - 3, 2):
        w = be32(d, o)
        if lo <= w < hi and not (skip and skip[0] <= o < skip[1]):
            hits.append((o, w))
    print("\n# %s: %d 32-bit BE slots referencing [%#x,%#x)" % (label, len(hits), lo, hi))
    tables = []
    for o, w in hits:
        if tables and o - tables[-1][-1][0] == 4:
            tables[-1].append((o, w))
        else:
            tables.append([(o, w)])
    for t in tables:
        if len(t) >= 3:
            print("   TABLE %06X..%06X (%d entries)" % (t[0][0], t[-1][0] + 4, len(t)))
            for o, w in t[:14]:
                print("      %06X %08X  ctx=%s" % (o, w, d[max(0, o - 4):o + 8].hex()))
        else:
            for o, w in t:
                print("   %06X %08X  ctx=%s" % (o, w, d[max(0, o - 8):o + 12].hex()))
    return hits


def main():
    stock = open(STOCK, "rb").read()
    tuned = open(TUNED, "rb").read()
    md = sh()

    print("=" * 78)
    print("ARCHITECTURE EVIDENCE")
    print("  first 8 BE32 words:")
    for i in range(0, 32, 4):
        print("    [%02X] = %08X" % (i, be32(tuned, i)))
    print("  candidate (entry, stack) = (%08X, %08X)" % (be32(tuned, 0), be32(tuned, 4)))
    tgt = be32(tuned, 0)
    print("  disassembly at entry %06X:" % tgt)
    for ad, w, m, o in disasm_range(md, tuned, tgt, tgt + 64, skip_ff=False):
        print("    %06X  %04x  %-10s %s" % (ad, w, m, o))

    print("\n  per-4KiB code score:")
    rows = []
    for off in range(0, len(tuned), 0x1000):
        ins = disasm_range(md, tuned, off, off + 0x1000, skip_ff=False)
        rts = sum(1 for i in ins if i[2] == "rts")
        ml = sum(1 for i in ins if (i[1] >> 12) == 0xD)
        rows.append((off, rts, ml))
    runs = []
    for off, rts, ml in rows:
        codeish = rts >= 3
        if runs and runs[-1][2] == codeish and runs[-1][1] == off:
            runs[-1][1] = off + 0x1000
            runs[-1][3] += rts
            runs[-1][4] += ml
        else:
            runs.append([off, off + 0x1000, codeish, rts, ml])
    for s, e, codeish, rts, ml in runs:
        print("    %06X-%06X %8d  %-11s rts=%-4d mov.l@pc=%d" %
              (s, e, e - s, "CODE" if codeish else "data/fill", rts, ml))

    for label, rng, out in (
            ("PATCH PAYLOAD (banner+code+signature)", PATCH,
             os.path.join(_HERE, "T3_patch_disasm.txt")),
            ("PATCH TAIL (trampolines/tables)", PATCH_TAIL,
             os.path.join(_HERE, "T3_tail_disasm.txt")),
            ("LOW REGION (stubs in erased gap)", LOW_STUBS,
             os.path.join(_HERE, "T3_low_disasm.txt")),
            ("CAL PAGES header", (0x0C0000, 0x0C0100), None)):
        print("\n" + "=" * 78)
        print("%s  %#x..%#x" % (label, rng[0], rng[1]))
        ins = disasm_range(md, tuned, rng[0], rng[1], out=out)
        print("  %s" % stats(ins))
        shown = 0
        for ad, w, m, o in ins:
            if shown >= 40:
                print("    ... (%d more words, see %s)" % (len(ins) - shown, out))
                break
            print("    %06X  %04x  %-10s %s" % (ad, w, m, o))
            shown += 1

    print("\n" + "=" * 78)
    print("CROSS-REFERENCES INTO CANDIDATE REGIONS")
    ptr_scan(tuned, _ALL_PATCH[0], _ALL_PATCH[1], "tuned -> patch/cal", skip=_ALL_PATCH)
    ptr_scan(tuned, _ALL_LOW[0], _ALL_LOW[1], "tuned -> low stubs", skip=(0x6000, 0x8080))
    ptr_scan(stock, _ALL_PATCH[0], _ALL_PATCH[1], "stock -> patch range")

    print("\n" + "=" * 78)
    print("LITERAL POOLS (mov.l @(disp,pc)) IN PATCH/STUB CODE")
    for ad, la, val in movl_literals(md, tuned, *PATCH):
        tag = ""
        if _ALL_PATCH[0] <= val < _ALL_PATCH[1]:
            tag = "  <-- patch/cal"
        elif val >= 0xFFFF0000:
            tag = "  <-- RAM"
        elif val < 0x100000:
            tag = "  <-- flash"
        print("    %06X -> [%06X]=%08X%s" % (ad, la, val, tag))

    print("\n" + "=" * 78)
    print("BRANCH TARGETS INTO CANDIDATE REGIONS (whole-image sweep)")
    hits = 0
    for ad, w, m, o in disasm_range(md, tuned, 0, len(tuned), skip_ff=False):
        if m in ("bra", "bsr", "bf", "bt"):
            mm = re.search(r"0x([0-9a-f]+)", o)
            if not mm:
                continue
            t = int(mm.group(1), 16)
            if _ALL_PATCH[0] <= t < _ALL_PATCH[1] or _ALL_LOW[0] <= t < _ALL_LOW[1]:
                print("    %06X %-6s %s" % (ad, m, o))
                hits += 1
                if hits > 30:
                    print("    ... truncated")
                    break
    if hits == 0:
        print("    none")


if __name__ == "__main__":
    main()
