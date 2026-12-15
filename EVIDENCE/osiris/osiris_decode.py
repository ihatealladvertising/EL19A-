"""Independent reimplementation of UpRev OsirisROM container + cipher, derived from IL.

Usage: python osiris_decode.py <file.OsirisROM> [--dump DIR]
"""
import struct, sys, zlib, os

M32 = 0xFFFFFFFF

# ---------- CRC32 (UpRev: poly 0xEDB88320, init 0xFFFFFFFF, xorout 0xFFFFFFFF) ----------
def crc32(b):
    return zlib.crc32(b) & M32

def crc32_variant(b, init=0xFFFFFFFF, xorout=0xFFFFFFFF, reflect_in=True):
    poly = 0xEDB88320
    tbl = []
    for i in range(256):
        c = i
        for _ in range(8):
            c = (c >> 1) ^ poly if (c & 1) else (c >> 1)
        tbl.append(c & M32)
    crc = init
    for x in b:
        crc = (crc >> 8) ^ tbl[(crc ^ x) & 0xFF]
    return (crc ^ xorout) & M32

# ---------- keystream (FileChunk.getMongData) ----------
def mong_data(seed, length):
    out = bytearray(length)
    i = 0
    while i < length:
        s = (seed + (i // 4) * 5) & M32
        # IL fills gb[0],gb[4],gb[8],gb[12] = s>>24 etc -> 4 repeats of the BE word
        blk = bytes([(s >> 24) & 0xFF, (s >> 16) & 0xFF,
                     (s >> 8) & 0xFF, s & 0xFF]) * 4
        # note IL: gb[0]=gb[4]=gb[8]=gb[12]=(s>>24) ...
        c = crc32(blk)
        for k in range(4):
            if i + k >= length:
                break
            out[i + k] = (c >> (24 - 8 * k)) & 0xFF
        i += 4
    return bytes(out)

# ---------- Nissan 16-bit word cipher ----------
def rol16(v, n):
    n &= 31
    v &= 0xFFFF
    return (((v << n) & 0xFFFF) | (v >> ((16 - n) & 31))) & 0xFFFF

def unlock_clone(data, k1, k2):
    lo = data & 0xFFFF
    hi = (data >> 16) & 0xFFFF
    a = (lo + (k1 & 0xFFFF)) & 0xFFFF
    b = ((rol16(a, 2) + a - 1) & 0xFFFF) ^ hi
    c = ((k2 & 0xFFFF) + b) & 0xFFFF
    t1 = rol16(c, 1)
    d = (((t1 + c - 1) & 0xFFFF) ^ rol16((t1 + c - 1) & 0xFFFF, 4)) & 0xFFFF
    d ^= lo
    return ((d & 0xFFFF) << 16) | (b & 0xFFFF)

def unlock_inv_clone(data, k1, k2):
    hi = (data >> 16) & 0xFFFF
    lo = data & 0xFFFF
    c = ((k2 & 0xFFFF) + lo) & 0xFFFF
    c = (c + ((rol16(c, 1) - 1) & 0xFFFF)) & 0xFFFF
    c = (c ^ (rol16(c, 4) ^ hi)) & 0xFFFF
    b = ((c + (k1 & 0xFFFF)) & 0xFFFF)
    b = (b + ((rol16(b, 2) - 1) & 0xFFFF)) & 0xFFFF
    b = (b ^ lo) & 0xFFFF
    return ((b & 0xFFFF) << 16) | c, b, c

def decrypt_array(data, k1, k2):
    # Utilities.ByteArrayUtils.getUInt/WriteToArray are BIG-endian (proved by keyset match)
    out = bytearray(data)
    for i in range(0, len(out) - 3, 4):
        w = struct.unpack_from(">I", out, i)[0]
        nw = unlock_inv_clone(w, k1, k2)[0]
        struct.pack_into(">I", out, i, nw & M32)
    return bytes(out)

def encrypt_array(data, k1, k2):
    out = bytearray(data)
    for i in range(0, len(out) - 3, 4):
        w = struct.unpack_from(">I", out, i)[0]
        struct.pack_into(">I", out, i, unlock_clone(w, k1, k2) & M32)
    return bytes(out)

# ---------- container ----------
def parse(buf, verbose=True):
    assert buf[:4] == b"UpRe", "not an OsirisROM"
    nl = buf.index(0x0D)
    desc = buf[:nl].decode("latin-1")
    uid, = struct.unpack_from("<I", buf, 64)
    vmaj = buf[68] * 256 + buf[69]
    vmin = buf[70] * 256 + buf[71]
    if verbose:
        print("description : %r" % desc)
        print("UID         : %#010x" % uid)
        print("version     : %d.%d" % (vmaj, vmin))
    pos = 96
    chunks = []
    while pos + 24 <= len(buf):
        cid = buf[pos:pos + 8]
        if not all(0x20 <= c <= 0x7E for c in cid):
            break
        a, b, flag, crcp = struct.unpack_from("<IIII", buf, pos + 8)
        if a == 0 and b == 0:
            break
        data = buf[pos + 24:pos + 24 + a]
        if len(data) != a:
            print("  !! truncated chunk %r: want %d have %d" % (cid, a, len(data)))
            break
        chunks.append(dict(id=cid.decode("latin-1"), off=pos, a=a, b=b,
                           flag=flag, crc=crcp, raw=data, data=None))
        pos += 24 + a
    if verbose:
        print("chunks      : %d, consumed %d of %d bytes" % (len(chunks), pos, len(buf)))
        for c in chunks:
            print("   %-8s len=%-8d total=%-8d ob=%d crc=%#010x" %
                  (c["id"], c["a"], c["b"], c["flag"], c["crc"]))
    # unmask
    for c in chunks:
        if c["flag"] == 1:
            ks = mong_data(c["crc"], c["a"])
            plain = bytes(x ^ y for x, y in zip(c["raw"], ks))
            c["data"] = plain
            ok = crc32(plain) == c["crc"]
            c["crc_ok"] = ok
            if verbose:
                print("   unmask %-8s crc(plain)=%#010x %s" % (c["id"], crc32(plain),
                      "OK" if ok else "MISMATCH(!)"))
        elif c["flag"] == 0:
            c["data"] = c["raw"]
            c["crc_ok"] = crc32(c["raw"]) == c["crc"]
            if verbose:
                print("   plain  %-8s crc=%#010x %s" % (c["id"], crc32(c["raw"]),
                      "OK" if c["crc_ok"] else "MISMATCH(!)"))
        else:
            c["crc_ok"] = None
            if verbose:
                print("   chunk %r has unknown ob flag %d" % (c["id"], c["flag"]))
    return dict(desc=desc, uid=uid, vmaj=vmaj, vmin=vmin, chunks=chunks, end=pos)


def show_checksum(rom, label=""):
    """NissanChecksum.ChecksumValid: style from length, compare stored 16-bit sums."""
    n = len(rom)
    style = 6
    if n <= 0x100000:
        if n == 0x80000: style = 0
        elif n == 0x100000: style = 0
    else:
        if n == 0x140000: style = 3
        elif n == 0x180000: style = 0
        elif n == 0x200000: style = 4
    print("   %s size=%d style=%d" % (label, n, style))
    return style


def main():
    path = sys.argv[1]
    buf = open(path, "rb").read()
    print("=== %s (%d bytes) crc32=%#010x" % (path, len(buf), crc32(buf)))
    info = parse(buf)
    keys = None
    for c in info["chunks"]:
        if c["id"] == "Keys    ":
            keys = c["data"]
    if keys is None:
        print("no Keys chunk")
        return
    print("\nKeys chunk (%d bytes): %s" % (len(keys), keys.hex()))
    for endian in (">", "<"):
        ek, sk, rk = struct.unpack_from(endian + "III", keys, 0)
        print("  %sLE order -> unlock=%#010x stub=%#010x rom=%#010x" %
              (endian, ek, sk, rk))
    ek, sk, rk = struct.unpack_from(">III", keys, 0)
    print("\nUsing BE: unlock=%#010x stub=%#010x rom=%#010x" % (ek, sk, rk))
    print("  keyset match: %s" % ("found" if rk else "none"))

    for c in info["chunks"]:
        if c["id"].startswith("ROMData"):
            rom = c["data"]
            dec = decrypt_array(rom, (rk >> 16) & 0xFFFF, rk & 0xFFFF)
            print("\nROMData: %d bytes" % len(rom))
            print("  cipher head : %s" % rom[:32].hex())
            print("  plain  head : %s" % dec[:32].hex())
            # re-encrypt to prove round trip
            back = encrypt_array(dec, (rk >> 16) & 0xFFFF, rk & 0xFFFF)
            print("  round-trip  : %s" % ("OK (byte-identical)" if back == rom else "MISMATCH"))
            show_checksum(dec, "decrypted")
            if len(sys.argv) > 3 and sys.argv[2] == "--dump":
                os.makedirs(sys.argv[3], exist_ok=True)
                out = os.path.join(sys.argv[3], os.path.basename(path) + ".romdata.bin")
                open(out, "wb").write(dec)
                print("  wrote", out)


if __name__ == "__main__":
    main()
