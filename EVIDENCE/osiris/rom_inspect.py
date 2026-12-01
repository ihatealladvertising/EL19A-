"""Hexdump / structural inspection of interesting decrypted-ROM regions."""
import os
import sys
import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
STOCK = os.path.join(_HERE, "EM43A Back To Stock.OsirisROM.romdata.bin")
TUNED = os.path.join(_HERE, "EM43A.OsirisROM.romdata.bin")


def hexdump(d, start, end, base=16):
    for off in range(start, end, base):
        chunk = d[off:off + base]
        hx = " ".join("%02x" % c for c in chunk)
        asc = "".join(chr(c) if 32 <= c < 127 else "." for c in chunk)
        print("  %06X  %-*s  %s" % (off, base * 3 - 1, hx, asc))


def main():
    a = open(STOCK, "rb").read()
    b = open(TUNED, "rb").read()
    regions = [(0x0BE3D4, 0x0BE440),
               (0x0BE400, 0x0BE720),
               (0x0BE6F0, 0x0BE780),
               (0x0C0000, 0x0C0120),
               (0x0C0200, 0x0C0240),
               (0x0C09A0, 0x0C0A30),
               (0x0C2780, 0x0C2810),
               (0x064F00, 0x065060),
               (0x0070F0, 0x007130),
               (0x007960, 0x0079A0)]
    for s, e in regions:
        print("=" * 78)
        print("TUNED  %#08x..%#08x" % (s, e))
        hexdump(b, s, e)
        if a[s:e] != b[s:e]:
            print("  STOCK  (differs)")
            hexdump(a, s, e)

    # periodicity inside the appended block
    print("=" * 78)
    print("periodicity of 0xC0220..0xC2800 (0x800 window)")
    np_b = np.frombuffer(b, np.uint8)
    base = 0x0C0220
    win = 0x780
    blk0 = np_b[base:base + win]
    for k in range(1, 6):
        off = base + k * 0x800
        if off + win > len(np_b):
            break
        same = int((np_b[off:off + win] == blk0).sum())
        print("  block +%#06x: %d/%d bytes identical to first block (%.1f%%)"
              % (k * 0x800, same, win, 100.0 * same / win))

    # 16-bit words that follow the UPRV signature
    print("=" * 78)
    print("words after signature (BE16) at 0xBE6F0:")
    import struct
    for i in range(0x0BE6F0, 0x0BE760, 2):
        v = struct.unpack_from(">H", b, i)[0]
        print("  %06X: %04x" % (i, v))

    # what changed at the sparse 4-byte sites?
    print("=" * 78)
    print("sample sparse 4-byte tune changes")
    for off in (0x009964, 0x028881, 0x02CE80, 0x033647, 0x05F608, 0x0B70C9, 0x0BAA85):
        print("  %06X stock=%s tuned=%s" % (off, a[off - 4:off + 8].hex(),
                                            b[off - 4:off + 8].hex()))


if __name__ == "__main__":
    main()
