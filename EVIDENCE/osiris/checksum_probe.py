"""Task 6 - exact reproduction of NissanChecksum from the IL.

Implements setStyle / Checksum ctor / FindChecksums / VerifyChecksums /
FixChecksums literally, then reports the storage offsets found on both
decrypted images.  Read-only: nothing is written back to the ROMs.
"""
import os
import struct

_HERE = os.path.dirname(os.path.abspath(__file__))
STOCK = os.path.join(_HERE, "EM43A Back To Stock.OsirisROM.romdata.bin")
TUNED = os.path.join(_HERE, "EM43A.OsirisROM.romdata.bin")
M32 = 0xFFFFFFFF


def be16(d, o):
    return struct.unpack_from(">H", d, o)[0]


def be32(d, o):
    return struct.unpack_from(">I", d, o)[0]


def set_style(d):
    """Literal transcription of NissanChecksum.setStyle (rid 185).

    The IL is a chain of heuristics; several branches share blocks.
    """
    n = len(d)
    if n > 0x100000:
        if n == 0x140000:
            if be32(d, 0x30008) == 0xFFF8FFFC and be32(d, 0x30010) == be32(d, 0x30008):
                return 2
        elif n == 0x180000:
            if be32(d, 0x20008) == 0xFFFF7FFC and be32(d, 0x20010) == be32(d, 0x20008):
                return 1
            if be32(d, 4) == 0xFFFF7FFC and be32(d, 12) == be32(d, 4):
                return 0
        elif n == 0x200000:
            if be32(d, 0x80008) == 0xFFF9FFFC and be32(d, 0x80010) == be32(d, 0x80008):
                return 3
            if be32(d, 0x70008) == 0xFFF9FFFC and be32(d, 0x70010) == be32(d, 0x70008):
                return 4
            if be32(d, 0x70008) == 0xFFF9FFFC:
                return 5
        return 6
    if n == 0x80000:
        return 0
    if n == 0x100000:
        if be32(d, 0x20008) == 0xFFFF7FFC and be32(d, 0x20010) == be32(d, 0x20008):
            return 1
        if be32(d, 4) == 0xFFFF7FFC and be32(d, 12) == be32(d, 4):
            return 0
        return 6
    return 6


class Checksum:
    """TypeDef 21, ctor rid 288 rva 0x629c."""

    def __init__(self, d):
        self.check1 = be16(d, 66560)          # 0x10400
        self.style = set_style(d)
        self.start = 0
        self.startOffset = 0
        self.check2 = 0
        self.secondaryStartOffset = 0
        self.mainSum = 0
        self.secondarySum = 0
        self.sum = 0
        self.xorsum = 0
        st = self.style
        if st == 0:
            self.start = 131072                 # 0x20000
        elif st == 1:
            self.startOffset = 33284            # 0x8204
            self.start = 131072
        elif st == 2:
            self.startOffset = 50180            # 0xC404
            self.start = 196608                 # 0x30000
        elif st == 3:
            self.start = 524288                 # 0x80000
            self.check2 = be16(d, self.start)
            self.startOffset = 66564            # 0x10404
            self.secondaryStartOffset = 524292  # 0x80004
            self.mainSum = get_sum(self.startOffset, self.start, d)
            self.secondarySum = get_sum(self.secondaryStartOffset, 0x200000, d)
        elif st in (4, 5):
            self.start = 458752                 # 0x70000
            self.check2 = be16(d, self.start)
            self.startOffset = 66564
            self.secondaryStartOffset = 458756  # 0x70004
            self.mainSum = get_sum(self.startOffset, self.start, d)
            self.secondarySum = get_sum(self.secondaryStartOffset, 0x200000, d)


def get_sum(start, end, d):
    s = 0
    for i in range(start, end, 2):
        s = (s + be16(d, i)) & 0xFFFF
    return s


def find_checksums(d):
    """rid 187 rva 0x47c4 -> (ok, sumOff, xorOff, ck)."""
    ck = Checksum(d)
    i = ck.startOffset
    while i < len(d):
        accumulate = True
        if i == ck.start and ck.style != 6 and ck.style != 0:
            accumulate = False
        if accumulate and i + 4 <= len(d):
            v = be32(d, i)
            ck.sum = (ck.sum + v) & M32
            ck.xorsum ^= v
        i += 4
    i2 = 16
    while i2 < len(d):
        v = be32(d, i2)
        if (ck.xorsum ^ v) == 0:
            j = 4
            while j < 256:
                if i2 - j >= 0:
                    v6 = be32(d, i2 - j)
                    if ((ck.sum - v6 - v) & M32) == v:
                        if ck.style in (3, 4, 5):
                            if ((ck.secondarySum - 1) & M32) != ck.check2:
                                j += 4
                                continue
                            if ((ck.mainSum - 1) & M32) != ck.check1:
                                j += 4
                                continue
                        return True, i2, i2 - j, ck
                j += 4
        i2 += 4
    return False, None, None, ck


def verify_checksums(d, sum_off, xor_off):
    """rid 188 rva 0x48e4."""
    ck = Checksum(d)
    found = found_xor = 0
    i = ck.startOffset
    while i < ck.start:
        if i + 4 <= len(d):
            v = be32(d, i)
            if i == sum_off:
                found = v
            if i == xor_off:
                found_xor = v
            ck.sum = (ck.sum + v) & M32
            ck.xorsum ^= v
        i += 4
    return ck.sum == found and ck.xorsum == found_xor, ck, found, found_xor


for path in (STOCK, TUNED):
    d = open(path, "rb").read()
    print("=" * 74)
    print(path)
    ck0 = Checksum(d)
    print("  style=%d start=%#x startOffset=%#x check1=%#06x check2=%#06x" %
          (ck0.style, ck0.start, ck0.startOffset, ck0.check1, ck0.check2))
    if ck0.style in (3, 4, 5):
        print("  mainSum=%#06x secondarySum=%#06x" % (ck0.mainSum, ck0.secondarySum))
    ok, so, xo, ck = find_checksums(d)
    print("  FindChecksums -> %s" % ok)
    if ok:
        print("    accumulator: sum=%#010x xorsum=%#010x over [%#x,%#x) (style %d)" %
              (ck.sum, ck.xorsum, ck.startOffset, len(d), ck.style))
        print("    sum word at      %#x = %#010x" % (so, be32(d, so)))
        print("    xorsum word at   %#x = %#010x  (delta %#x)" % (xo, be32(d, xo), so - xo))
        v, ck2, f, fx = verify_checksums(d, so, xo)
        print("    VerifyChecksums(%#x,%#x) -> %s (computed sum=%#010x xorsum=%#010x,"
              " stored %#010x / %#010x)" % (so, xo, v, ck2.sum, ck2.xorsum, f, fx))
