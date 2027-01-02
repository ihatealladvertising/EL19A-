"""RomRaider TestJ2534NCS reference transfer-block dialect.

Source reference
----------------
https://github.com/RomRaider/RomRaider/blob/master/src/main/java/com/romraider/
io/j2534/api/TestJ2534NCS.java (Copyright (C) 2006-2022 RomRaider.com,
GPL-2.0-or-later). The layout below is taken from the ``uds34``/``uds3483``
and ``P`` programming path of that file.

Scope boundary
--------------
This module builds the ROMRAIDER REFERENCE transfer dialect only. It is NOT
f501-compatible and must not be sent to an ECU until an f501 handler for this
format is established. f501 evidence has not shown a 0x34 0x82 path.

Verified reference layout (from source, not from a summary)
-----------------------------------------------------------
Transfer block (``uds34`` path, 136 bytes for a full block):

    offset  size  field
    0       1     0x34 (SID)
    1..4    4     block address, 32-bit big-endian
    5       1     data length, 0x80 (128) for every block
    6..133  128   plaintext block encoded with NCS using the SCode
    134..135 2    ~CRC16, low byte first (little-endian), computed over
                  bytes 0..133

  Note: the Java code first writes short 0x3482 at offset 0 and then calls
  ``putInt(1, idx)``. That overwrite makes byte 1 the address MSB, so the
  on-wire frame is ``34 <addr32 BE> <len> <data> <crc>``. For address
  0x00008200 the first bytes are ``34 00 00 82 00 80``, not ``34 82``.

* Data starts at address 0x008200 and advances by 0x80 per block.
* Source file bytes before 0x8200 are skipped (``skip = idx / size``).
* SCode for the reference path is read from the image at 0x5FE0
  (``inChunks.get(191).getInt(96)`` = 191*128 + 96 = 0x5FE0).
* File length must be an exact multiple of 0x80; the Java code pads/accepts
  only complete chunks and rejects a file whose length differs from
  chunks*size. There is NO final partial-block transfer in this dialect.

Finalize block (``uds3483`` path, 56 bytes):

    0       1     0x34
    1       1     0x83
    2..5    4     0x00000030 (48)
    6..53   48    finalize data (Java default: 48 bytes of 0xFF)
    54..55  2     ~CRC16 little-endian over bytes 0..53
"""

from . import ncs_codec

SID_TRANSFER = 0x34
SID_FINALIZE = 0x34
FINALIZE_SUBFUNCTION = 0x83
DATA_START = 0x008200
BLOCK_SIZE = 0x80
TRANSFER_HEADER_SIZE = 6
TRANSFER_FRAME_SIZE = 136
TRANSFER_PLAINTEXT_PAD_TO = BLOCK_SIZE
SCODE_OFFSET = 0x5FE0
SCODE_CHUNK_INDEX = SCODE_OFFSET // BLOCK_SIZE   # 191
SCODE_CHUNK_OFFSET = SCODE_OFFSET % BLOCK_SIZE   # 96
FINALIZE_DATA_SIZE = 0x30
FINALIZE_DEFAULT_DATA = b"\xFF" * FINALIZE_DATA_SIZE
FINALIZE_FRAME_SIZE = 56


class TransferFormatError(ValueError):
    """Raised when input does not fit the RomRaider reference dialect."""


def scode_from_image(image, offset=SCODE_OFFSET):
    """Read the 32-bit big-endian SCode word from an image (explicit offset)."""
    if offset < 0 or offset + 4 > len(image):
        raise TransferFormatError("image too small for SCode at 0x%X" % offset)
    return int.from_bytes(image[offset:offset + 4], "big")


def build_transfer_block(address, plaintext_block, scode):
    """Build one 136-byte RomRaider reference 0x34 transfer block."""
    if not (0 <= address <= 0xFFFFFFFF):
        raise TransferFormatError("address must be 32-bit")
    raw = bytes(plaintext_block)
    if len(raw) != BLOCK_SIZE:
        raise TransferFormatError(
            "reference dialect needs exactly %d bytes; no partial block support, got %d"
            % (BLOCK_SIZE, len(raw)))
    encoded = ncs_codec.nis_encode(raw, scode)
    header = bytes((SID_TRANSFER,)) + address.to_bytes(4, "big") + bytes((BLOCK_SIZE,))
    body = header + encoded
    frame = ncs_codec.with_crc_footer(body)
    if len(frame) != TRANSFER_FRAME_SIZE:
        raise AssertionError("unexpected transfer frame size %d" % len(frame))
    return frame


def build_transfer_sequence(image, scode=None, start=DATA_START):
    """Build (address, frame) pairs for the reference programming range.

    ``scode`` is explicit; if omitted it is read from the image at 0x5FE0.
    The image length must be a multiple of 0x80 and ``start`` must be aligned.
    """
    raw = bytes(image)
    if len(raw) % BLOCK_SIZE:
        raise TransferFormatError(
            "image length %d is not a multiple of 0x%X; reference dialect has no "
            "partial final block" % (len(raw), BLOCK_SIZE))
    if start % BLOCK_SIZE:
        raise TransferFormatError("start address 0x%X is not aligned to 0x%X" % (start, BLOCK_SIZE))
    if start < DATA_START:
        raise TransferFormatError("start address 0x%X is below reference start 0x%X" % (start, DATA_START))
    if start >= len(raw):
        raise TransferFormatError("start address 0x%X is outside the image" % start)
    if scode is None:
        scode = scode_from_image(raw)
    out = []
    for address in range(start, len(raw), BLOCK_SIZE):
        out.append((address, build_transfer_block(address, raw[address:address + BLOCK_SIZE], scode)))
    return out


def build_finalize_block(data=FINALIZE_DEFAULT_DATA):
    """Build the 56-byte RomRaider reference 0x34 0x83 finalize block."""
    raw = bytes(data)
    if len(raw) != FINALIZE_DATA_SIZE:
        raise TransferFormatError(
            "finalize data must be %d bytes, got %d" % (FINALIZE_DATA_SIZE, len(raw)))
    body = bytes((SID_TRANSFER, FINALIZE_SUBFUNCTION)) + FINALIZE_DATA_SIZE.to_bytes(4, "big") + raw
    frame = ncs_codec.with_crc_footer(body)
    if len(frame) != FINALIZE_FRAME_SIZE:
        raise AssertionError("unexpected finalize frame size %d" % len(frame))
    return frame
