"""Task 2/3 - classify every stock/tuned difference site.

For each merged difference range:
  * stock and tuned bytes,
  * 4 KiB block class in each image plus SH 'code score' (rts count),
  * if the changed 32-bit BE value looks like a pointer, report its target
    and the target's class.

Also checks whether the appended 0x800-byte pages duplicate OEM bytes.

Usage: python diff_sites.py
"""
import os
import struct

import numpy as np
import capstone
from rom_map import diff_ranges, block_kind, entropy

_HERE = os.path.dirname(os.path.abspath(__file__))
STOCK = os.path.join(_HERE, "EM43A Back To Stock.OsirisROM.romdata.bin")
TUNED = os.path.join(_HERE, "EM43A.OsirisROM.romdata.bin")

md = capstone.Cs(capstone.CS_ARCH_SH, capstone.CS_MODE_SH2 | capstone.CS_MODE_BIG_ENDIAN)


def be32(d, o):
    return struct.unpack_from(">I", d, o)[0]


def block_of(off):
    return off & ~0xFFF


def code_score(d, off):
    s = block_of(off)
    n = 0
    for i in range(s, min(s + 0x1000, len(d) - 1), 2):
        for ins in md.disasm(d[i:i + 2], i):
            if ins.mnemonic == "rts":
                n += 1
    return n


def classify_value(v):
    if v == 0xFFFFFFFF:
        return "erased-const"
    if 0xFFFF0000 <= v <= 0xFFFFFFFF:
        return "RAM pointer"
    if 0 < v < 0x100000:
        return "flash pointer"
    return ""


def main():
    a = open(STOCK, "rb").read()
    b = open(TUNED, "rb").read()
    aa = np.frombuffer(a, np.uint8)
    bb = np.frombuffer(b, np.uint8)
    ranges = diff_ranges(aa, bb)
    print("%-9s %-9s %-6s %-28s %-24s %s" %
          ("start", "end", "len", "stock -> tuned dword", "classes", "note"))
    for s, e, c in ranges:
        st = a[s:e]
        tu = b[s:e]
        note = []
        # align on dword boundary to read a 32-bit value
        w = s & ~3
        vs, vt = be32(a, w), be32(b, w)
        cs, ct = classify_value(vs), classify_value(vt)
        kind = "%s/%s" % (block_kind(aa[block_of(s):block_of(s) + 0x1000]),
                          block_kind(bb[block_of(s):block_of(s) + 0x1000]))
        if st == b"\xff" * len(st):
            note.append("was-ERASED")
        if cs or ct:
            note.append("%s->%s" % (cs or "?", ct or "?"))
            if ct.startswith("flash pointer"):
                note.append("target=%06X(%s)" % (vt, block_kind(bb[block_of(vt):block_of(vt) + 0x1000])))
        print("%08X %08X %-6d %08X -> %08X  %-16s %s" %
              (s, e, c, vs, vt, kind, " ".join(note)))

    print("\n--- the 0x0FF000..0x100000 area (last 4 KiB) ---")
    for off in range(0x0FF000, 0x100000, 0x10):
        print("  %06X %s | %s" % (off, a[off:off + 0x10].hex(), b[off:off + 0x10].hex()))

    print("\n--- 0x0BFF90..0x0C0020 (trampolines) stock | tuned ---")
    for off in range(0x0BFF90, 0x0C0020, 0x10):
        print("  %06X %s | %s" % (off, a[off:off + 0x10].hex(), b[off:off + 0x10].hex()))

    print("\n--- appended pages: do they duplicate OEM bytes? ---")
    for k in range(5):
        s = 0xC0000 + k * 0x800
        page = b[s:s + 0x800]
        body = page[0x20:]
        hits = []
        i = a.find(body)
        while i >= 0 and len(hits) < 4:
            hits.append(i)
            i = a.find(body, i + 1)
        hits_t = []
        i = b.find(body, 0x1000)
        while i >= 0 and len(hits_t) < 4:
            hits_t.append(i)
            i = b.find(body, i + 1)
        print("  page %d at %06X: hdr=%s" % (k, s, page[:0x20].hex()))
        print("      identical 0x7E0 body in STOCK at %s" % ([hex(x) for x in hits] or "none"))
        print("      identical 0x7E0 body in TUNED at %s" % ([hex(x) for x in hits_t] or "none"))


if __name__ == "__main__":
    main()
