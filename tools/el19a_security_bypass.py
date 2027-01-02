#!/usr/bin/env python3
"""EL19A (SH7058) security analysis -> bypass tool.

Static-analysis facts used here (EL19A listing, VERSA f501.bin, ROM base):

  0x27 / 0x01  sub_2FC6C builds seed = U32[FFFFB2E0+0x30] = (old << 16) + low16(U32[FFFFF430])
               and stores the expected key at FFFF8448 via sub_31382.
  sub_31382    key = mess2(seedL, mess1(seedH, seedL, 0xC6E1), 0x9CF0) << 16
                     | mess1(seedH, seedL, 0xC6E1)
               == NcsCoDec.encode(seed, 0xC6E19CF0)  (unlock key, keyset index 39)
  0x27 / 0x02  reads key from FFFF8005..FFFF8008 (4 bytes, big-endian), compares at 0x2FDF0.
               Fail path increments U32[FFFF844C]; >= 2 gives NRC 0x36. State 7 -> sub_31354 halt.
  sub_313D4    NcsCoDec.decode of 8 big-endian words (32 B, loop bound r10=0x20 at 0x313F0)
               read from FFFF8008..FFFF8027, code=0x685BFBBA (stub key), writes 32 B to r4.
  sub_1C5C     0x34/0x80 RAM write: frame 34 80 d2 d1 d0 len payload; dest=FF<<24|d2<<16|d1<<8|d0,
               dest>=FFFF8500, dest+len<=FFFFBD00. Reply checks CRC16 residue 0xF0B8.
  sub_30B2C    0x34 state handler: 0x34 0x80 sets FFFF8444 bit 0x80, state 3, calls sub_31070.
  sub_31070    Clears RAM windows (0x34 non-0x83), builds context at FFFF8000..800B
               (flag word, 0x0020, SCode 0x124DCA1B as two words, pointer FFFFF75E) and if
               U8[FFFF82E0] bit1 is set calls U32[0x13B00]=FFFF8478 directly (jsr @r4, 0x31196).
  sub_31354    Hard halt trap (SR mask + bra self); caller 0x2B726 for state 7 (sub_2B4A4).
  0x165F0      CAN service descriptor LUT0 (SID 0x00..0x3F), base 0x163A4; LUT1 0x16630 (0x80..0xBF).
  0xFFFF827D   GBR+0x0F state byte in sub_3A0. == 1 enters RIPEMD-160 check over FFFF8500
               (length from FFFF8500..8503) against FFFF827E..8291. Mismatch sets byte to 8.
  0xFFFFB14C   Not referenced: no code xref in the listing, no 32-bit literal in the ROM.
               No override can be built for it from this binary.

Commands:
  selftest                         check codec, firmware models, ROM constants
  key --seed <hex>                 seed -> 4-byte 0x27/02 key
  chain --seed <hex>               printable 0x27 -> 0x34 -> SCode sequence
  scode [--rom ROM] [--scode K] (encode|decode|show) in out
  stub-decode in out               sub_313D4 (32 B block) with stub key
  stage-kernel [options]           build FFFF1800..FFFF1848 staging image with trampolines
  chain-test                       run offline key/SCode/transfer/kernel-staging checks
  patch --out FILE [--patches ...] write a patched copy (never edits the source)
  gates                            print the gate/address table
"""

import argparse
import hashlib
import os
import struct
import sys

UNLOCK_KEY = 0xC6E19CF0
STUB_KEY = 0x685BFBBA
ROM_KEY = 0x124DCA1B
SCode_OFF = 0x5FE0
SCode_COPY_OFF = 0x311B0

HERE = os.path.dirname(os.path.abspath(__file__))
WORKTREE = os.path.dirname(HERE)
DEFAULT_ROM = os.path.join(WORKTREE, "VERSA f501.bin")
EXPECTED_ROM_SHA256 = "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"

# (offset, original bytes, patched bytes, description)
PATCHES = {
    "key-bypass": (
        0x2FDF2, bytes.fromhex("890F"), bytes.fromhex("A00F"),
        "0x27/02: bt loc_2FE14 -> bra loc_2FE14 (accept any 4-byte key)",
    ),
    "digest-force-pass": (
        0x44A, bytes.fromhex("EE08"), bytes.fromhex("0009"),
        "sub_3A0: mov #8,r14 -> nop (RIPEMD mismatch no longer sets FFFF827D=8)",
    ),
    "digest-off": (
        0x404, bytes.fromhex("8B2C"), bytes.fromhex("A02C"),
        "sub_3A0: bf loc_460 -> bra loc_460 (FFFF827D==1 never runs digest)",
    ),
    "no-halt": (
        0x2B724, bytes.fromhex("D22D420B"), bytes.fromhex("00090009"),
        "sub_2B4A4: mov.l off_2B7DC,r2; jsr @r2 -> nops (state 7 skips sub_31354 halt)",
    ),
}


# ----------------------------------------------------------------------------
# NcsCoDec (matches RomRaider NcsCoDec.java and the firmware mess1/mess2)
# ----------------------------------------------------------------------------
def mess1(a, b, x):
    v0 = (x + b) & 0xFFFF
    v1 = v0 << 2
    v2 = v1 >> 16
    v3 = v2 + v0 + v1 - 1
    return (v3 ^ a) & 0xFFFF


def mess2(a, b, x):
    v0 = (x + b) & 0xFFFF
    v1 = v0 << 1
    v2 = ((v1 >> 16) + v0 + v1 - 1) & 0xFFFF
    v3 = v2 << 4
    v4 = v3 + (v3 >> 16)
    return (a ^ v4 ^ v2) & 0xFFFF


def nis_encode_word(data, code):
    dH, dL = (data >> 16) & 0xFFFF, data & 0xFFFF
    cH, cL = (code >> 16) & 0xFFFF, code & 0xFFFF
    kL = mess1(dH, dL, cH)
    kH = mess2(dL, kL, cL)
    return ((kH << 16) | kL) & 0xFFFFFFFF


def nis_decode_word(data, code):
    dH, dL = (data >> 16) & 0xFFFF, data & 0xFFFF
    cH, cL = (code >> 16) & 0xFFFF, code & 0xFFFF
    kL = mess2(dH, dL, cL)
    kH = mess1(dL, kL, cH)
    return ((kH << 16) | kL) & 0xFFFFFFFF


def _check_aligned(data):
    if len(data) % 4:
        raise ValueError("data length must be a multiple of 4, got %d" % len(data))


def nis_encode(data, code):
    _check_aligned(data)
    out = bytearray()
    for (w,) in struct.iter_unpack(">I", bytes(data)):
        out += struct.pack(">I", nis_encode_word(w, code))
    return bytes(out)


def nis_decode(data, code):
    _check_aligned(data)
    out = bytearray()
    for (w,) in struct.iter_unpack(">I", bytes(data)):
        out += struct.pack(">I", nis_decode_word(w, code))
    return bytes(out)


def nis_crc16(data):
    crc = 0xFFFF
    for b in data:
        b &= 0xFF
        for _ in range(8):
            r6 = crc & 1
            crc >>= 1
            if r6 != (b & 1):
                crc ^= 0x8408
            b >>= 1
    return crc & 0xFFFF


# ----------------------------------------------------------------------------
# Firmware-exact models of sub_31382 and sub_313D4
# ----------------------------------------------------------------------------
def fw_sub_31382(seed):
    """Model of sub_31382. Input: U32 at FFFF8448+... source U32[FFFFB2E0+0x30]."""
    seed &= 0xFFFFFFFF
    x = 0xC6E19CF0
    seed_h, seed_l = (seed >> 16) & 0xFFFF, seed & 0xFFFF
    x_h, x_l = (x >> 16) & 0xFFFF, x & 0xFFFF
    # stack0 = seedH, stack4 = seedL
    stack0 = mess1(seed_h, seed_l, x_h)                  # sub_3146C -> kL
    stack4 = seed_l
    stack0, stack4 = stack4, stack0                      # sub_3148E swap
    stack0 = mess2(stack0, stack4, x_l)                  # sub_31498 -> kH
    return ((stack0 << 16) | stack4) & 0xFFFFFFFF        # (kH << 16) | kL


def fw_sub_313D4(block):
    """Model of sub_313D4: 8 x 4-byte words (32 B) from FFFF8008..FFFF8027 to r4.

    Loop: r13 starts 0, step 4, limit r10=0x20 (0x313F0, 0x31408, 0x3144A).
    """
    if len(block) != 32:
        raise ValueError("sub_313D4 needs 32 bytes (8 words), got %d" % len(block))
    code = (0x685B << 16) | 0xFBBA
    out = bytearray()
    for i in range(0, 32, 4):
        w = struct.unpack(">I", block[i:i + 4])[0]
        dH, dL = (w >> 16) & 0xFFFF, w & 0xFFFF
        cH, cL = (code >> 16) & 0xFFFF, code & 0xFFFF
        kL = mess2(dH, dL, cL)
        kH = mess1(dL, kL, cH)
        out += struct.pack(">I", ((kH << 16) | kL) & 0xFFFFFFFF)
    return bytes(out)


# ----------------------------------------------------------------------------
# Transfer frames and RAM-kernel staging (static layout from f501 listing)
# ----------------------------------------------------------------------------
STAGE_BASE = 0xFFFF1800
STAGE_SIZE = 0x48  # FFFF1800..FFFF1847, block ends at FFFF1848
ENTRY_1810_OFF = 0x10
ENTRY_1820_OFF = 0x20
HANDSHAKE_OFF = 0x00
WRITE_RAM_LO = 0xFFFF8500
WRITE_RAM_HI = 0xFFFFBD00
DECODE_BUF_LO = 0xFFFF8478
DECODE_BUF_HI = 0xFFFFB614
KERNEL_ENTRY = 0xFFFF8478  # U32[0x13B00], jsr target in sub_31070 at 0x31196


def sh_trampoline(target):
    """12-byte SH-2 trampoline: mov.l @(4,pc),r0; jmp @r0; nop; .long target.

    Valid at 4-byte aligned addresses (target at addr+8 is 4-byte aligned).
    """
    if target & 1 or not (0 <= target <= 0xFFFFFFFF):
        raise ValueError("SH target must be even")
    return struct.pack(">HHHHI", 0xD001, 0x402B, 0x0009, 0x0000, target)


def build_stage_image(entry_1810=0xFFFF8500, entry_1820=0xFFFF8500):
    """Build the required bytes for FFFF1800..FFFF1848.

    FFFF1800 : handshake byte 0xFF, written by 0x4B34 (0x4B60) before FFFF1820 call.
    FFFF1810 : direct entry called by 0x4C62 routine with r4=FFFF8328, r5=arg (0x4C74).
    FFFF1820 : direct entry called by 0x4B34 routine with r4=0xFA0, r5=0 (0x4BB0).
    Both calls are `jsr @rN` with rN loaded from a ROM literal (not a pointer slot),
    so executable code must sit at FFFF1810 and FFFF1820.
    """
    for name, addr in (("entry_1810", entry_1810), ("entry_1820", entry_1820)):
        if not (DECODE_BUF_LO <= addr < WRITE_RAM_HI):
            raise ValueError("%s 0x%08X outside RAM buffer/write area 0xFFFF8478..0xFFFFBCFF" % (name, addr))
        if addr & 3:
            raise ValueError("%s 0x%08X must be 4-byte aligned for the staging contract" % (name, addr))
    img = bytearray(STAGE_SIZE)
    img[HANDSHAKE_OFF] = 0xFF
    img[ENTRY_1810_OFF:ENTRY_1810_OFF + 12] = sh_trampoline(entry_1810)
    img[ENTRY_1820_OFF:ENTRY_1820_OFF + 12] = sh_trampoline(entry_1820)
    return bytes(img)


def build_34_80_frame(dest, payload):
    """0x34 0x80 RAM write frame handled by loc_1D64 -> sub_1C5C.

    P[0]=0x34, P[1]=0x80, P[2..4]=dest low 24 bits (big-endian), P[5]=len, P[6..]=data.
    sub_1C5C validates dest >= FFFF8500 and dest+len <= FFFFBD00.
    """
    dest &= 0xFFFFFF
    if len(payload) > 255:
        raise ValueError("34 80 payload max 255 bytes (1-byte length field)")
    full = 0xFF000000 | dest
    if not (WRITE_RAM_LO <= full and full + len(payload) <= WRITE_RAM_HI):
        raise ValueError("34 80 dest/len outside FFFF8500..FFFFBD00")
    return bytes((0x34, 0x80, dest >> 16, (dest >> 8) & 0xFF, dest & 0xFF, len(payload))) + bytes(payload)


def build_34_80_frames(dest, payload, chunk=32):
    frames = []
    for off in range(0, len(payload), chunk):
        frames.append(build_34_80_frame(dest + off, payload[off:off + chunk]))
    return frames


def build_36_blocks(plaintext, block_index=0, code=None):
    """Build 0x36 block frames: 2-byte big-endian index at FFFF8005..8006,
    encoded 32-byte block at FFFF8008..8027, decoded by sub_313D4 with stub key.
    """
    code = STUB_KEY if code is None else code
    if len(plaintext) % 32:
        raise ValueError("0x36 block data must be a multiple of 32 bytes")
    frames = []
    for i in range(0, len(plaintext), 32):
        idx = block_index + i // 32
        enc = nis_encode(plaintext[i:i + 32], code)
        frames.append((idx, enc))
    return frames


# ----------------------------------------------------------------------------
# High-level helpers
# ----------------------------------------------------------------------------
def key_for_seed(seed):
    """Return (key_int, key_bytes). key_bytes go into FFFF8005..FFFF8008."""
    seed &= 0xFFFFFFFF
    k = fw_sub_31382(seed)
    return k, struct.pack(">I", k)


def parse_seed(text):
    t = text.strip().replace(" ", "").replace("_", "")
    if t.lower().startswith("0x"):
        t = t[2:]
    if len(t) == 12 and t[:4].upper() == "6701":
        t = t[4:]  # accept a full 0x67 01 <4 seed bytes> response
    if not t or len(t) > 8:
        raise ValueError("seed must be 1..8 hex digits (or a 6701xxxxxxxx response)")
    return int(t, 16)


def read_scode(rom_path, override=None):
    if override is not None:
        return override & 0xFFFFFFFF
    with open(rom_path, "rb") as f:
        f.seek(0)
        rom = f.read(SCode_COPY_OFF + 4)
    if len(rom) < SCode_COPY_OFF + 4:
        raise ValueError("ROM too small to hold the SCode at 0x%X" % SCode_OFF)
    sc = struct.unpack(">I", rom[SCode_OFF:SCode_OFF + 4])[0]
    copy = struct.unpack(">I", rom[SCode_COPY_OFF:SCode_COPY_OFF + 4])[0]
    if copy != sc:
        raise ValueError("SCode copies differ: 0x5FE0=%08X 0x311B0=%08X" % (sc, copy))
    return sc


def check_rom(rom_path):
    with open(rom_path, "rb") as f:
        rom = f.read()
    info = {
        "path": rom_path,
        "size": len(rom),
        "sha256": hashlib.sha256(rom).hexdigest(),
        "known_sha256": hashlib.sha256(rom).hexdigest() == EXPECTED_ROM_SHA256,
        "scode_5fe0": struct.unpack(">I", rom[SCode_OFF:SCode_OFF + 4])[0],
        "scode_311b0": struct.unpack(">I", rom[SCode_COPY_OFF:SCode_COPY_OFF + 4])[0],
        "b14c_literal": rom.find(bytes.fromhex("FFFFB14C")),
        "patch_sites": {},
    }
    for name, (off, old, _new, _desc) in PATCHES.items():
        info["patch_sites"][name] = (off, rom[off:off + len(old)] == old,
                                     rom[off:off + len(old)].hex().upper())
    return info


def apply_patches(rom_path, out_path, names):
    with open(rom_path, "rb") as f:
        rom = bytearray(f.read())
    if os.path.abspath(out_path) == os.path.abspath(rom_path):
        raise ValueError("refusing to overwrite the source ROM; choose another --out")
    for name in names:
        if name not in PATCHES:
            raise ValueError("unknown patch %r (choose from %s)" % (name, ", ".join(PATCHES)))
        off, old, new, _desc = PATCHES[name]
        if rom[off:off + len(old)] != old:
            raise ValueError("patch %s does not match ROM at 0x%X: found %s, want %s" % (
                name, off, rom[off:off + len(old)].hex().upper(), old.hex().upper()))
        rom[off:off + len(new)] = new
    parent = os.path.dirname(os.path.abspath(out_path))
    if parent and not os.path.isdir(parent):
        os.makedirs(parent, exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(rom)
    return bytes(rom)


GATES = [
    ("0xFFFF827D", "sub_3A0 (GBR=FFFF826E) +0x0F",
     "gate byte; ==1 runs RIPEMD-160 over FFFF8500+len vs FFFF827E..8291. "
     "Writer: sub_14DE (0x151C) sets 1. On mismatch: byte=8 (0x44A). "
     "Patches: digest-force-pass (0x44A), digest-off (0x404)."),
    ("0xFFFF8448", "sub_31382 out, 0x27/02 compare",
     "expected 0x27 key (4 B); patch key-bypass (0x2FDF2) accepts any key."),
    ("0xFFFF8440", "sub_2FC6C / sub_30B2C state",
     "0x27 state: 1 after seed request. 0x34 state machine in sub_2B4A4."),
    ("0xFFFF844C", "sub_2FC6C attempts",
     "0x27/02 fail counter; >=2 -> NRC 0x36. Success path never increments it."),
    ("0xFFFF8105", "tx index", "response byte index, GBR=FFFF8104 in 0x27 handler."),
    ("0xFFFF8005", "0x27/02 key input", "4 key bytes, big-endian."),
    ("0xFFFF8008", "sub_313D4 input", "32-byte block FFFF8008..FFFF8027, decoded with 0x685BFBBA (8 words)."),
    ("0xFFFFB2E0+0x30", "seed source", "U32 read by sub_31382; seed for 0x27 key."),
    ("0x00005FE0", "SCode in ROM", "long 0x124DCA1B; copy at 0x311B0 (read at 0x1966/0x525A)."),
    ("0x000163A4", "CAN service descriptors", "12 B header + 24 x 24 B descriptors."),
    ("0x000165F0", "LUT0", "64-byte SID map 0x00..0x3F (base+0x24C)."),
    ("0x00016630", "LUT1", "64-byte SID map 0x80..0xBF (base+0x28C)."),
    ("0x00031354", "halt trap", "SR mask + bra self; called at 0x2B726 for state 7. Patch no-halt."),
    ("0xFFFFB14C", "not referenced",
     "No code xref in el19a.lst and no FFFF B14C literal in f501.bin. "
     "No override target exists in this ROM."),
]


# ----------------------------------------------------------------------------
# Commands
# ----------------------------------------------------------------------------
JAVA_TEXT = ("FFFF22E4000115F8000116A000011724000117C80002B9C4E00180F884F820088B1B62F0E7EC"
             "9625D91426209623656062637205645C60430274901D7501655C029C760560530624D20D42"
             "0B75019013D60C029C9011A0040624E4AC644CB18BE5127F204F266EF66DF66CF66BF66AF6"
             "000B69F697B481050848035EFFFF22E4")
JAVA_ENCODED = ("118283C9B4953B9B63A23EE3EE224177089344AB4C466E96F606B2997EDEE9129E7B3774989"
                "05B95D0C75576E88B5EBCBB0065BB03DFCB5279839C252FADBD8A8C1119449FBD8C25107BC"
                "5FB5961EB1E7FA50CC2A0BF7DC5B2414339FD0B213B321AAC721891B7AB6F0A837B0D088F7"
                "B185ADF86263BC56DBAB2D6D0118283C9")
JAVA_SCODE = 0xC2C0823F


def cmd_selftest(args):
    ok = True

    def check(name, cond, extra=""):
        nonlocal ok
        ok = ok and bool(cond)
        print("[%s] %s%s" % ("PASS" if cond else "FAIL", name, (" " + extra) if extra else ""))

    data = bytes.fromhex(JAVA_TEXT)
    enc = nis_encode(data, JAVA_SCODE)
    check("NcsCoDec encode == NcsCoDecTest vector", enc.hex().upper() == JAVA_ENCODED)
    check("NcsCoDec decode roundtrip", nis_decode(enc, JAVA_SCODE) == data)
    crc = nis_crc16(enc)
    check("CRC == 0xD10D, ~CRC == 0x2EF2", crc == 0xD10D and (~crc & 0xFFFF) == 0x2EF2)
    cc = enc + struct.pack("<H", (~crc) & 0xFFFF)
    check("CRC residue == 0xF0B8", nis_crc16(cc) == 0xF0B8)

    seeds = [0, 1, 0xFFFFFFFF, 0x12345678, 0xA55A5AA5, 0x264C0000, 0x0000264C]
    seeds += [int.from_bytes(hashlib.sha256(b"el19a-%d" % i).digest()[:4], "big") for i in range(16)]
    check("sub_31382(seed) == nis_encode(seed, 0xC6E19CF0)",
          all(fw_sub_31382(s) == nis_encode_word(s, UNLOCK_KEY) for s in seeds))

    blk = bytes((i * 37 + 11) & 0xFF for i in range(32))
    check("sub_313D4(block) == nis_decode(block, 0x685BFBBA) (32 B)",
          fw_sub_313D4(blk) == nis_decode(blk, STUB_KEY))
    check("sub_313D4 on 2nd block", fw_sub_313D4(blk[::-1]) == nis_decode(blk[::-1], STUB_KEY))
    check("encode/decode inverse for all three keys",
          all(nis_decode(nis_encode(blk, k), k) == blk for k in (UNLOCK_KEY, STUB_KEY, ROM_KEY)))

    rom = args.rom
    if not os.path.isfile(rom):
        check("ROM present: %s" % rom, False)
        return 1
    info = check_rom(rom)
    check("ROM size 1 MiB", info["size"] == 0x100000, "size=%d" % info["size"])
    check("ROM SHA-256", info["known_sha256"], info["sha256"])
    check("ROM 0x5FE0 == 0x124DCA1B and copy 0x311B0 equal",
          info["scode_5fe0"] == ROM_KEY and info["scode_311b0"] == ROM_KEY,
          "%08X %08X" % (info["scode_5fe0"], info["scode_311b0"]))
    check("FFFF B14C literal absent from ROM", info["b14c_literal"] == -1)
    for name, (off, good, found) in info["patch_sites"].items():
        check("patch site %s @ 0x%X original bytes" % (name, off), good, found)
    print("\nSELFTEST %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def cmd_key(args):
    seed = parse_seed(args.seed)
    key, kb = key_for_seed(seed)
    print("seed       : %08X" % seed)
    print("unlock key : %08X" % key)
    print("0x27/02 key bytes (FFFF8005..08): %s" % kb.hex().upper())
    print("request frame: 27 02 %s" % kb.hex().upper())
    return 0


def cmd_chain(args):
    seed_text = args.seed
    seed = parse_seed(seed_text)
    key, kb = key_for_seed(seed)
    try:
        scode = read_scode(args.rom)
    except Exception as e:
        scode = None
        sc_err = str(e)
    print("EL19A 0x27 -> 0x34 circumvention chain")
    print("--------------------------------------")
    print("1) 0x27 01: ECU returns 67 01 <seed>. seed=%08X." % seed)
    print("   Example seed from a 67 01 frame: 67 01 %s" % struct.pack(">I", seed).hex().upper())
    print("2) Key = sub_31382(seed) = NcsCoDec.encode(seed, 0xC6E19CF0).")
    print("   key=%08X bytes=%s -> send 27 02 %s" % (key, kb.hex().upper(), kb.hex().upper()))
    print("3) On success ECU sets 0x27 state and does NOT increment FFFF844C (limit 2 -> NRC 36).")
    print("   Bad key twice -> NRC 0x36; transport state 7 -> sub_31354 halt trap (patch: no-halt).")
    print("4) 0x34 80 write-RAM frame (loc_1D64 -> sub_1C5C): 34 80 d2 d1 d0 len payload;")
    print("   dest = FF000000|d2d1d0, dest>=FFFF8500, dest+len<=FFFFBD00, len<=255.")
    print("   0x34 in state 2 (sub_30B2C) replies 74 80, sets FFFF8444 bit 0x80, state 3,")
    print("   and calls sub_31070.")
    print("5) 0x36 block frame (state 4/5): index at FFFF8005..8006, 32-byte encoded block at")
    print("   FFFF8008..8027, decoded by sub_313D4 with stub key 0x685BFBBA into")
    print("   FFFF8478 + index*32 (tool command: stub-decode).")
    if scode is not None:
        print("6) SCode in ROM @0x5FE0 = %08X. Payload codec = NcsCoDec with this key." % scode)
        print("   Kernel context at FFFF8000: flag word, 0x0020, 0x124D, 0xCA1B, FFFFF75E.")
        print("   Commands: scode encode|decode in out; stage-kernel; chain-test")
    else:
        print("6) SCode read failed: %s" % sc_err)
    if args.hex_payload:
        p = bytes.fromhex(args.hex_payload)
        _check_aligned(p)
        k = scode if scode is not None else read_scode(args.rom)
        print("   payload SCode-encode: %s" % nis_encode(p, k).hex().upper())
        print("   payload SCode-decode: %s" % nis_decode(p, k).hex().upper())
    print("7) Optional ROM patches (never needed when the key is computed correctly):")
    for name, (off, old, new, desc) in PATCHES.items():
        print("   %-18s @ 0x%05X  %s -> %s  %s" % (name, off, old.hex().upper(), new.hex().upper(), desc))
    print("   FFFF B14C: no reference in this ROM -> no override exists.")
    return 0


def cmd_scode(args):
    scode = read_scode(args.rom, args.scode)
    if args.action == "show":
        print("SCode @0x5FE0 = %08X" % scode)
        return 0
    with open(args.input, "rb") as f:
        data = f.read()
    if args.action == "encode":
        out = nis_encode(data, scode)
    else:
        out = nis_decode(data, scode)
    with open(args.output, "wb") as f:
        f.write(out)
    print("%s: SCode=%08X in=%d B out=%d B -> %s" % (
        args.action, scode, len(data), len(out), args.output))
    return 0


def cmd_stub_decode(args):
    with open(args.input, "rb") as f:
        data = f.read()
    if len(data) != 32:
        print("stub-decode needs exactly 32 bytes (got %d)" % len(data), file=sys.stderr)
        return 2
    out = fw_sub_313D4(data)
    with open(args.output, "wb") as f:
        f.write(out)
    print("sub_313D4 stub=%08X out=%s -> %s" % (STUB_KEY, out.hex().upper(), args.output))
    return 0


def cmd_patch(args):
    names = [n.strip() for n in args.patches.split(",") if n.strip()]
    info = check_rom(args.rom)
    if not info["known_sha256"]:
        print("note: ROM SHA-256 differs from the known f501 image: %s" % info["sha256"])
    rom = apply_patches(args.rom, args.out, names)
    print("source : %s (sha256 %s)" % (args.rom, info["sha256"]))
    for name in names:
        off, old, new, desc = PATCHES[name]
        print("patched %-18s @ 0x%05X  %s -> %s  %s" % (name, off, old.hex().upper(), new.hex().upper(), desc))
    print("output : %s (sha256 %s)" % (args.out, hashlib.sha256(rom).hexdigest()))
    return 0


def cmd_stage_kernel(args):
    a1810 = int(args.entry_1810, 16)
    a1820 = int(args.entry_1820, 16)
    img = build_stage_image(a1810, a1820)
    print("staging range : FFFF1800..FFFF1847 (%d bytes)" % len(img))
    print("FFFF1800      : handshake byte = FF")
    print("FFFF1810      : trampoline -> %08X (called via 0x4C74, r4=FFFF8328, r5=arg)" % a1810)
    print("FFFF1820      : trampoline -> %08X (called via 0x4BB0, r4=0xFA0, r5=0)" % a1820)
    print("image         : %s" % img.hex().upper())
    print("NOTE: kernel body must already be at those targets (0x36 decode buffer or 34 80 write).")
    print("NOTE: FFFF1000/FFFF1010/FFFF1020 entries are outside this staging and remain UNPROVISIONED.")
    if args.out:
        with open(args.out, "wb") as f:
            f.write(img)
        print("written       : %s" % args.out)
    return 0


# Opcode/byte anchors checked against VERSA f501.bin
ANCHORS = [
    ("sub_313D4 loop limit #0x20", 0x313F0, "EA209B70"),
    ("sub_313D4 stub key 0x685BFBBA", 0x314D4, "685BFBBA"),
    ("0x4B34 prologue (push r10..r13)", 0x4B34, "2FA62FB62FC62FD6"),
    ("literal FFFF1820 (FFFF1800 call)", 0x4D54, "FFFF1820"),
    ("literal FFFF1810 (0x4C74 call)", 0x4D64, "FFFF1810"),
    ("literal FFFF1020 (0x4C28 call)", 0x4D5C, "FFFF1020"),
    ("literal FFFF1010 (0x4CBC/4CD4 call)", 0x4D6C, "FFFF1010"),
    ("0x4BB0 jsr @r6 (FFFF1820)", 0x4BB0, "460B"),
    ("0x4C74 jsr @r6 (FFFF1810)", 0x4C74, "460B"),
    ("0x4C28 jsr @r6 (FFFF1020)", 0x4C28, "460B"),
    ("0x4CBC jsr @r5 (FFFF1010)", 0x4CBC, "450B"),
    ("sub_31070 jsr @r4 (FFFF8478)", 0x31196, "440B"),
    ("sub_31070 SCode words 124D CA1B", 0x311B0, "124DCA1B"),
    ("sub_2B4A4 call sub_31354 halt", 0x2B724, "D22D420B"),
    ("sub_30B2C entry", 0x30B2C, "96956060"),
    ("sub_30D04 entry (0x36)", 0x30D04, "4F224F13"),
    ("sub_30DAC entry (0x37)", 0x30DAC, "4F224F13"),
    ("service record base 0x4D84", 0x4D84, "50000000FF80"),
]


def cmd_chain_test(args):
    ok = True

    def check(name, cond, extra=""):
        nonlocal ok
        ok = ok and bool(cond)
        print("[%s] %s%s" % ("PASS" if cond else "FAIL", name, (" " + extra) if extra else ""))

    with open(args.rom, "rb") as f:
        rom = f.read()
    check("ROM SHA-256 f501", hashlib.sha256(rom).hexdigest() == EXPECTED_ROM_SHA256)
    check("ROM SCode 0x5FE0/0x311B0 == 0x124DCA1B",
          struct.unpack(">I", rom[SCode_OFF:SCode_OFF + 4])[0] == ROM_KEY and
          struct.unpack(">I", rom[SCode_COPY_OFF:SCode_COPY_OFF + 4])[0] == ROM_KEY)
    for name, off, hexbytes in ANCHORS:
        want = bytes.fromhex(hexbytes)
        check("anchor %s @0x%X" % (name, off), rom[off:off + len(want)] == want,
              rom[off:off + len(want)].hex().upper())

    # 0x27 key codec
    seed = 0x12345678
    key, kb = key_for_seed(seed)
    check("0x27 key = NcsCoDec.encode(seed, 0xC6E19CF0)",
          key == nis_encode_word(seed, UNLOCK_KEY), "key=%08X" % key)
    check("0x27 key frame 27 02 <4B> + 74 00 response model", len(kb) == 4)

    # Serial SID map (0x4E2C) and handler slot (record 0x4D84, stride 24, +12)
    m34 = rom[0x4E2C + 0x34]
    rec = 0x4D84 + m34 * 24
    h = struct.unpack(">I", rom[rec + 12:rec + 16])[0]
    check("SID map[0x34]==4 -> record 0x4DE4 -> handler 0x1D64",
          m34 == 4 and rec == 0x4DE4 and h == 0x1D64, "map=%d rec=0x%X h=0x%X" % (m34, rec, h))
    check("SID 0x36/0x37 absent from serial map (state-machine only)",
          rom[0x4E2C + 0x36] == 0xFF and rom[0x4E2C + 0x37] == 0xFF)
    check("SID map[0x10]==0, [0x27]==2, [0x31]==3",
          rom[0x4E2C + 0x10] == 0 and rom[0x4E2C + 0x27] == 2 and rom[0x4E2C + 0x31] == 3)

    # 0x4B34 has no ROM caller (no long literal reference)
    check("no 32-bit ROM literal 0x00004B34 (no static caller of flash routine)",
          rom.find(bytes.fromhex("00004B34")) == -1)

    # 0x36 block round-trip and 34 80 frame checks
    plain = bytes((i * 7 + 3) & 0xFF for i in range(64))
    blocks = build_36_blocks(plain, block_index=2)
    dec = b"".join(fw_sub_313D4(enc) for _idx, enc in blocks)
    check("0x36 2-block encode -> sub_313D4 decode round-trip", dec == plain,
          "blocks=%d" % len(blocks))
    fr = build_34_80_frame(0xFFFF8500, plain[:32])
    check("34 80 frame header/length/dest",
          fr[0] == 0x34 and fr[1] == 0x80 and fr[2:6] == bytes((0xFF, 0x85, 0x00, 32)) and len(fr) == 38)
    bad = False
    try:
        build_34_80_frame(0xFFFF8400, b"X")
    except ValueError:
        bad = True
    check("34 80 rejects dest below FFFF8500", bad)

    # Staging image
    img = build_stage_image(0xFFFF8500, 0xFFFF8500)
    check("staging image size 0x48 and handshake FF", len(img) == 0x48 and img[0] == 0xFF)
    check("staging FFFF1810/FFFF1820 = SH trampolines to FFFF8500",
          img[0x10:0x1C] == sh_trampoline(0xFFFF8500) and
          img[0x20:0x2C] == sh_trampoline(0xFFFF8500))
    check("staging entries do not overlap (12 B at +0x10 and +0x20)", 0x10 + 12 <= 0x20)

    print("\nStage status (static evidence only):")
    for sid, status, note in [
        ("10 85", "UNESTABLISHED", "sub_2FE6C accepts only 10/11/FE; no 0x85 handler"),
        ("31 81", "UNESTABLISHED", "no erase routine; CAN 03 31 81 01 -> fixed 03 71 81 01 00 00 00 00"),
        ("31 82", "UNESTABLISHED", "no 31 82 handler in sub_306D0; sub_312BC compare is internal, not a 0x31 service"),
        ("34 83", "PARTIAL", "sub_31070 builds context and jsr FFFF8478 if U8[FFFF82E0] bit1; clear loop skipped for 0x83; live reachability unproven"),
        ("27 01/02", "ESTABLISHED OFFLINE", "sub_31382 key 0xC6E19CF0, 2 fails -> NRC 36, state 7 -> halt"),
        ("34 80", "ESTABLISHED STATIC", "sub_1C5C write FFFF8500..FFFFBD00 (runtime sub_33FE gate)"),
        ("36 blocks", "ESTABLISHED STATIC", "sub_30D04/sub_313D4 32 B blocks -> FFFF8478+idx*32; state 4/5 only"),
        ("RAM kernel call", "PARTIAL", "sub_31070 jsr FFFF8478 if U8[FFFF82E0] bit1; provisioning UNESTABLISHED"),
    ]:
        print("  %-14s %-19s %s" % (sid, status, note))
    print("\nCHAIN-TEST %s (offline static checks only; no ECU/bench test)" % ("PASS" if ok else "FAIL"))
    print("GO/NO-GO for live programming: NO-GO (session-entry and RAM-kernel provisioning unproven)")
    return 0 if ok else 1


def cmd_gates(args):
    for addr, where, text in GATES:
        print("%-17s %-28s %s" % (addr, where, text))
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="EL19A security bypass tool")
    p.add_argument("--rom", default=DEFAULT_ROM, help="ROM path (default: VERSA f501.bin)")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("selftest", help="check codec, firmware models, ROM constants").set_defaults(fn=cmd_selftest)

    k = sub.add_parser("key", help="seed -> 0x27/02 key")
    k.add_argument("--seed", required=True, help="seed hex (e.g. 0x12345678 or 6701xxxxxxxx)")
    k.set_defaults(fn=cmd_key)

    c = sub.add_parser("chain", help="print the full circumvention chain")
    c.add_argument("--seed", required=True, help="seed hex")
    c.add_argument("--hex-payload", default="", help="optional 4-byte-aligned hex payload to SCode-code")
    c.set_defaults(fn=cmd_chain)

    s = sub.add_parser("scode", help="NcsCoDec encode/decode with the ROM SCode")
    s.add_argument("action", choices=["show", "encode", "decode"])
    s.add_argument("input", nargs="?")
    s.add_argument("output", nargs="?")
    s.add_argument("--scode", default=None, help="override SCode (hex int)")
    s.set_defaults(fn=cmd_scode)

    d = sub.add_parser("stub-decode", help="sub_313D4 decode a 32-byte block")
    d.add_argument("input")
    d.add_argument("output")
    d.set_defaults(fn=cmd_stub_decode)

    sk = sub.add_parser("stage-kernel", help="build FFFF1800..FFFF1848 staging image")
    sk.add_argument("--entry-1810", default="0xFFFF8500", help="target for FFFF1810 trampoline")
    sk.add_argument("--entry-1820", default="0xFFFF8500", help="target for FFFF1820 trampoline")
    sk.add_argument("--out", default=None, help="optional output file for the 0x48-byte image")
    sk.set_defaults(fn=cmd_stage_kernel)

    sub.add_parser("chain-test", help="run offline key/transfer/staging checks against ROM").set_defaults(fn=cmd_chain_test)

    pt = sub.add_parser("patch", help="write a patched ROM copy")
    pt.add_argument("--out", required=True)
    pt.add_argument("--patches", default="key-bypass,digest-force-pass",
                    help="comma list: " + ",".join(PATCHES))
    pt.set_defaults(fn=cmd_patch)

    sub.add_parser("gates", help="print gate table").set_defaults(fn=cmd_gates)

    args = p.parse_args(argv)
    if hasattr(args, "scode") and isinstance(getattr(args, "scode", None), str):
        args.scode = int(args.scode, 16)
    if args.cmd == "scode" and args.action != "show" and (not args.input or not args.output):
        p.error("scode encode/decode needs INPUT and OUTPUT")
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
