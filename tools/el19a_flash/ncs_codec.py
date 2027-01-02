"""NCS word codec and CRC16 - RomRaider reference implementation.

Source attribution and license
------------------------------
Ported from RomRaider ``NcsCoDec.java``
(https://github.com/RomRaider/RomRaider/blob/master/src/main/java/com/romraider/
maps/checksum/NcsCoDec.java), Copyright (C) 2006-2021 RomRaider.com, licensed
under the GNU General Public License version 2 or later (GPL-2.0-or-later).
RomRaider in turn credits https://github.com/fenugrec/nissutils
(cli_utils/nislib.c) for the mess1/mess2/enc1/dec1 routines.

This Python port is distributed under the same GPL-2.0-or-later terms.

Compatibility boundary
----------------------
This module reproduces RomRaider's codec behavior only. It does NOT establish
that f501 uses this codec or this SCode interpretation. Treat it as the
RomRaider reference implementation until target compatibility is demonstrated.

Byte order and word boundaries
------------------------------
* Data is a sequence of 4-byte BIG-ENDIAN words (Java ByteBuffer BIG_ENDIAN).
* Input length must be a multiple of 4 bytes; no padding is added.
* SCode is an explicit 32-bit integer argument. It is never embedded here and
  no default donor value is supplied.
* CRC16 is the reflected polynomial 0x8408 starting from 0xFFFF over bytes in
  transmission order (same as RomRaider calcCrc / firmware sub_15CC).
"""

MASK16 = 0xFFFF
MASK32 = 0xFFFFFFFF


def _require_code(code):
    if isinstance(code, bool) or not isinstance(code, int):
        raise TypeError("SCode must be an explicit 32-bit integer")
    return code & MASK32


def _require_words(data):
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError("data must be bytes")
    if len(data) % 4:
        raise ValueError("data length must be a multiple of 4 bytes, got %d" % len(data))
    return bytes(data)


def mess1(a, b, x):
    """RomRaider mess1(a, b, x): 16-bit mixing step."""
    v0 = (x + b) & MASK16
    v1 = (v0 << 2) & MASK32
    v2 = v1 >> 16
    v3 = v2 + v0 + v1 - 1
    return (v3 ^ a) & MASK16


def mess2(a, b, x):
    """RomRaider mess2(a, b, x): 16-bit mixing step."""
    v0 = (x + b) & MASK16
    v1 = (v0 << 1) & MASK32
    v2 = ((v1 >> 16) + v0 + v1 - 1) & MASK16
    v3 = (v2 << 4) & MASK32
    v4 = v3 + (v3 >> 16)
    return (a ^ v4 ^ v2) & MASK16


def encode_word(data, code):
    """Encode one 32-bit big-endian word with the supplied SCode."""
    code = _require_code(code)
    data &= MASK32
    d_h, d_l = (data >> 16) & MASK16, data & MASK16
    c_h, c_l = (code >> 16) & MASK16, code & MASK16
    k_l = mess1(d_h, d_l, c_h)
    k_h = mess2(d_l, k_l, c_l)
    return ((k_h << 16) | k_l) & MASK32


def decode_word(data, code):
    """Decode one 32-bit big-endian word with the supplied SCode."""
    code = _require_code(code)
    data &= MASK32
    d_h, d_l = (data >> 16) & MASK16, data & MASK16
    c_h, c_l = (code >> 16) & MASK16, code & MASK16
    k_l = mess2(d_h, d_l, c_l)
    k_h = mess1(d_l, k_l, c_h)
    return ((k_h << 16) | k_l) & MASK32


def nis_encode(data, code):
    """Encode 4-byte big-endian words. ``code`` (SCode) is required."""
    raw = _require_words(data)
    code = _require_code(code)
    out = bytearray()
    for i in range(0, len(raw), 4):
        word = int.from_bytes(raw[i:i + 4], "big")
        out += encode_word(word, code).to_bytes(4, "big")
    return bytes(out)


def nis_decode(data, code):
    """Decode 4-byte big-endian words. ``code`` (SCode) is required."""
    raw = _require_words(data)
    code = _require_code(code)
    out = bytearray()
    for i in range(0, len(raw), 4):
        word = int.from_bytes(raw[i:i + 4], "big")
        out += decode_word(word, code).to_bytes(4, "big")
    return bytes(out)


def calc_crc(data):
    """RomRaider calcCrc: 16-bit reflected CRC, poly 0x8408, init 0xFFFF."""
    crc = 0xFFFF
    for value in bytes(data):
        r5 = value
        for _ in range(8):
            r6 = crc & 1
            crc >>= 1
            if r6 != (r5 & 1):
                crc ^= 0x8408
            r5 >>= 1
    return crc & MASK16


def crc_footer(data):
    """Two-byte CRC footer as RomRaider appends it: little-endian ~CRC16."""
    return int((~calc_crc(data)) & MASK16).to_bytes(2, "little")


def with_crc_footer(data):
    """Return data + 2-byte ~CRC16 footer (residue check is 0xF0B8)."""
    raw = bytes(data)
    return raw + crc_footer(raw)
