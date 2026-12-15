"""Task 1 - freeze the OsirisROM decoder.

Two independent implementations of the two stream transforms are used:

  * the previous `osiris_decode` helpers (UnlockClone / UnlockInvClone),
  * the literal transcription below (`enc_word` / `dec_word`) written
    directly from the recovered equations,

and they must agree bit-for-bit.  Round trip is then checked on the real
1 MiB payloads in both directions.

Usage: python verify_roundtrip.py [--json out.json]
"""
import hashlib
import json
import os
import struct
import sys
import zlib

import osiris_decode as od

M32 = 0xFFFFFFFF
M16 = 0xFFFF

_HERE = os.path.dirname(os.path.abspath(__file__))
FILES = [
    os.path.join(_HERE, "EM43A.OsirisROM"),
    os.path.join(_HERE, "EM43A Back To Stock.OsirisROM"),
]

# --------------------------------------------------------------------------
# Explicit ARX transcription (all arithmetic mod 2**16)
# --------------------------------------------------------------------------
def rotl16(v, n):
    """NissanUtils.RotateLeft(ushort v, int n) exactly as in IL."""
    n &= 31
    v &= M16
    return (((v << n) & M16) | (v >> ((16 - n) & 31))) & M16


def enc_word(w, k1, k2):
    """UnlockClone: plaintext word -> ciphertext word.

        lo = w & 0xFFFF ; hi = w >> 16
        a  = lo + k1
        b  = (rotl16(a,2) + a - 1) ^ hi
        c  = k2 + b
        v  = (c + (rotl16(c,1) - 1))
        d  = v ^ rotl16(v,4) ^ lo
        out = (d << 16) | b
    """
    lo = w & M16
    hi = (w >> 16) & M16
    a = (lo + k1) & M16
    b = (((a + ((rotl16(a, 2) - 1) & M16)) & M16) ^ hi) & M16
    c = (k2 + b) & M16
    v = (c + ((rotl16(c, 1) - 1) & M16)) & M16
    d = (v ^ rotl16(v, 4) ^ lo) & M16
    return ((d << 16) | b) & M32


def dec_word(w, k1, k2):
    """UnlockInvClone: ciphertext word -> plaintext word.

        b  = w & 0xFFFF ; d = w >> 16
        c  = k2 + b
        v  = c + (rotl16(c,1) - 1)
        lo = v ^ rotl16(v,4) ^ d
        a  = lo + k1
        t  = a + (rotl16(a,2) - 1)
        hi = t ^ b
        out = (hi << 16) | lo
    """
    b = w & M16
    d = (w >> 16) & M16
    c = (k2 + b) & M16
    v = (c + ((rotl16(c, 1) - 1) & M16)) & M16
    lo = (v ^ rotl16(v, 4) ^ d) & M16
    a = (lo + k1) & M16
    t = (a + ((rotl16(a, 2) - 1) & M16)) & M16
    hi = (t ^ b) & M16
    return ((hi << 16) | lo) & M32


def apply_stream(data, fn, k1, k2):
    """Per 4-byte group, big-endian word in / big-endian word out."""
    out = bytearray(data)
    n = len(out) & ~3
    for i in range(0, n, 4):
        w = struct.unpack_from(">I", out, i)[0]
        struct.pack_into(">I", out, i, fn(w, k1, k2))
    return bytes(out)


# --------------------------------------------------------------------------
def sha(b):
    return hashlib.sha256(b).hexdigest()


def analyse(path):
    buf = open(path, "rb").read()
    info = od.parse(buf, verbose=False)
    keys = next(c for c in info["chunks"] if c["id"] == "Keys    ")["data"]
    uk, sk, rk = struct.unpack_from(">III", keys, 0)
    k1, k2 = (rk >> 16) & M16, rk & M16
    ch = next(c for c in info["chunks"] if c["id"].startswith("ROMData"))
    cipher = ch["data"]

    dec = apply_stream(cipher, dec_word, k1, k2)
    # independent implementation cross-check
    dec_ref = od.decrypt_array(cipher, k1, k2)
    enc = apply_stream(dec, enc_word, k1, k2)
    enc_ref = od.encrypt_array(dec, k1, k2)

    # random-data direction checks (both directions, both impls)
    import random
    random.seed(0xC0FFEE)
    rnd = bytes(random.getrandbits(8) for _ in range(4096))
    rt1 = apply_stream(apply_stream(rnd, enc_word, k1, k2), dec_word, k1, k2)
    rt2 = apply_stream(apply_stream(rnd, dec_word, k1, k2), enc_word, k1, k2)

    res = {
        "file": os.path.basename(path),
        "container_bytes": len(buf),
        "container_sha256": sha(buf),
        "chunks": [{"id": c["id"].rstrip(), "len": c["a"],
                    "stored_crc": hex(c["crc"]),
                    "crc_ok": c["crc_ok"]} for c in info["chunks"]],
        "container_fully_consumed": info["end"] == len(buf),
        "keys_bigendian": {"unlock": hex(uk), "stub": hex(sk), "rom": hex(rk)},
        "k1": hex(k1), "k2": hex(k2),
        "payload_len": len(cipher),
        "payload_sha256_cipher": sha(cipher),
        "payload_sha256_plain": sha(dec),
        # the chunk CRC is stored over the *masked* payload (i.e. the ciphertext),
        # not over the plaintext - checked here explicitly so the report cannot
        # confuse the two.
        "crc_cipher_matches_stored": od.crc32(cipher) == ch["crc"],
        "crc_plain_equals_stored": od.crc32(dec) == ch["crc"],
        "impl_agree_decrypt": dec == dec_ref,
        "impl_agree_encrypt": enc == enc_ref,
        "roundtrip_dec_then_enc_identical": enc == cipher,
        "roundtrip_random_enc_dec": rt1 == rnd,
        "roundtrip_random_dec_enc": rt2 == rnd,
        "tail_bytes_not_word_aligned": len(cipher) & 3,
    }
    res["all_checks_pass"] = all([
        res["container_fully_consumed"],
        res["crc_cipher_matches_stored"],
        not res["crc_plain_equals_stored"],
        res["impl_agree_decrypt"],
        res["impl_agree_encrypt"],
        res["roundtrip_dec_then_enc_identical"],
        res["roundtrip_random_enc_dec"],
        res["roundtrip_random_dec_enc"],
        all(c["crc_ok"] for c in info["chunks"]),
    ])
    return res, dec


def main():
    out = {}
    plains = {}
    ok = True
    for p in FILES:
        r, dec = analyse(p)
        plains[r["file"]] = dec
        out[r["file"]] = r
        ok &= r["all_checks_pass"]
        print("=" * 72)
        print(r["file"])
        for k, v in r.items():
            if k in ("chunks",):
                for c in v:
                    print("   chunk %-8s len=%-8d crc=%s ok=%s" %
                          (c["id"], c["len"], c["stored_crc"], c["crc_ok"]))
            else:
                print("  %-38s %s" % (k, v))
        print()
    # cross-image check: round-trip both to ciphertext again (already done),
    # and confirm the two plaintexts' common prefix property
    a, b = list(plains.values())
    diff = sum(1 for x, y in zip(a, b) if x != y)
    print("cross-image: %d/%d bytes differ (%.2f%%)" %
          (diff, min(len(a), len(b)), 100.0 * diff / len(a)))
    out["_decoder_ok"] = ok
    if "--json" in sys.argv:
        p = sys.argv[sys.argv.index("--json") + 1]
        json.dump(out, open(p, "w"), indent=2)
        print("wrote", p)
    print("\nDECODER FROZEN: %s" % ("YES - all checks pass" if ok else "NO"))


if __name__ == "__main__":
    main()
