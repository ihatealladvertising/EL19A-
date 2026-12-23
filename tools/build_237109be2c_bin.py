#!/usr/bin/env python3
"""One-off verified extraction of 237109BE2C.dat to a flat 1 MiB SH7058 BIN.

This uses the repository's Hitachi ECM-CAN DAT framing and Feistel cipher,
but resolves the known multi-key ambiguity against the software ID embedded
in the A1 header at its independently observed plaintext location.
"""
from __future__ import annotations

import argparse
import binascii
import hashlib
import json
from collections import Counter
from pathlib import Path


HEADER_LEN = 37
PART_LEN = 15
TRAILER_LEN = 4
IDENTIFIER_PROBE_OFFSET = 0x224B0


def f1(r_word: int, k_hi: int) -> int:
    a2 = (r_word + k_hi) & 0xFFFF
    a1 = a2 << 2
    return ((a1 >> 16) + a1 + a2 - 1) & 0xFFFF


def f2(r_word: int, k_lo: int) -> int:
    r5 = (r_word + k_lo) & 0xFFFF
    r6 = r5 << 1
    r1 = ((r6 >> 16) + r6 + r5 - 1) & 0xFFFF
    r2 = r1 << 4
    r5b = ((r2 >> 16) + r2) & 0xFFFF
    return (r1 ^ r5b) & 0xFFFF


def decrypt_word(word: int, key: int) -> int:
    k_hi, k_lo = (key >> 16) & 0xFFFF, key & 0xFFFF
    left, right = (word >> 16) & 0xFFFF, word & 0xFFFF
    left ^= f2(right, k_lo)
    left, right = right, left
    left ^= f1(right, k_hi)
    return (left << 16) | right


def decrypt_bytes(payload: bytes, key: int) -> bytes:
    if len(payload) % 4:
        raise ValueError("Encrypted payload is not 32-bit aligned")
    out = bytearray(len(payload))
    for off in range(0, len(payload), 4):
        word = int.from_bytes(payload[off:off + 4], "big")
        out[off:off + 4] = decrypt_word(word, key).to_bytes(4, "big")
    return bytes(out)


def crc16_x25(data: bytes) -> int:
    crc = 0xFFFF
    for value in data:
        crc ^= value
        for _ in range(8):
            crc = ((crc >> 1) ^ 0x8408) if crc & 1 else (crc >> 1)
    return (crc ^ 0xFFFF) & 0xFFFF


def recover_key_candidates(frames: list[dict]) -> tuple[list[int], int, int]:
    ordered = sorted(frames, key=lambda row: row["address"])
    word_counts: Counter[int] = Counter()
    for frame in ordered[-32:]:
        payload = frame["payload"]
        for off in range(0, len(payload), 4):
            word_counts[int.from_bytes(payload[off:off + 4], "big")] += 1
    if not word_counts:
        raise ValueError("No encrypted tail words available")
    erased_cipher, erased_count = word_counts.most_common(1)[0]
    if erased_count < 4:
        raise ValueError(f"Repeated tail word has insufficient support: {erased_count}")

    enc_left = (erased_cipher >> 16) & 0xFFFF
    enc_right = erased_cipher & 0xFFFF
    low_candidates = [
        key_lo for key_lo in range(0x10000)
        if (enc_left ^ f2(enc_right, key_lo)) == 0xFFFF
    ]
    target_f1 = enc_right ^ 0xFFFF
    high_candidates = [
        key_hi for key_hi in range(0x10000)
        if f1(0xFFFF, key_hi) == target_f1
    ]
    candidates = [(hi << 16) | lo for hi in high_candidates for lo in low_candidates]
    if not candidates:
        raise ValueError("No Feistel keys map repeated tail word to erased 0xFFFFFFFF")
    return candidates, erased_cipher, erased_count


def parse_dat(raw: bytes) -> tuple[str, list[str], list[dict], dict]:
    if len(raw) < HEADER_LEN + TRAILER_LEN or raw[:2] != b"\xA1\x15":
        raise ValueError("Expected modern Hitachi ECM-CAN DAT with A1 15 header")
    header = raw[:HEADER_LEN]
    if (sum(header[:-1]) & 0xFF) != header[-1]:
        raise ValueError("A1 header Sum8 mismatch")

    software_id = header[12:24].split(b"\x00", 1)[0].decode("ascii", errors="strict").strip()
    limit = len(raw) - TRAILER_LEN
    frames: list[dict] = []
    part_numbers: list[str] = []
    pos = HEADER_LEN

    while pos < limit:
        tag = raw[pos]
        if tag == 0x8B:
            if pos + PART_LEN > limit or raw[pos + 1] != 0x15:
                raise ValueError(f"Invalid part record at file offset 0x{pos:X}")
            record = raw[pos:pos + PART_LEN]
            if (sum(record[:-1]) & 0xFF) != record[-1]:
                raise ValueError(f"Part-record Sum8 mismatch at 0x{pos:X}")
            pn = record[3:14].split(b"\x00", 1)[0].decode("ascii", errors="strict").strip()
            if pn:
                part_numbers.append(pn)
            pos += PART_LEN
            continue

        if tag == 0x80:
            if pos + 13 > limit or raw[pos + 1:pos + 6] != b"\x15\xFC\x88\x34\x82":
                raise ValueError(f"Unsupported frame prefix at 0x{pos:X}")
            address = int.from_bytes(raw[pos + 6:pos + 9], "big")
            payload_len = raw[pos + 9]
            frame_len = 10 + payload_len + 3
            if payload_len == 0 or payload_len % 4 or pos + frame_len > limit:
                raise ValueError(f"Invalid frame payload length {payload_len} at 0x{pos:X}")
            frame = raw[pos:pos + frame_len]
            stored_crc = frame[-3] | (frame[-2] << 8)
            calculated_crc = crc16_x25(frame[4:-3])
            if stored_crc != calculated_crc:
                raise ValueError(f"Frame CRC-16/X.25 mismatch at 0x{pos:X}")
            if (sum(frame[:-1]) & 0xFF) != frame[-1]:
                raise ValueError(f"Frame Sum8 mismatch at 0x{pos:X}")
            frames.append({
                "address": address,
                "payload": frame[10:10 + payload_len],
                "payload_len": payload_len,
                "file_offset": pos,
            })
            pos += frame_len
            continue

        raise ValueError(f"Unexpected record tag 0x{tag:02X} at 0x{pos:X}")

    if pos != limit or raw[limit:limit + 2] != b"\x00\x00":
        raise ValueError("Invalid DAT trailer position/prefix")
    stored_file_crc = int.from_bytes(raw[-2:], "big")
    calculated_file_crc = binascii.crc_hqx(raw[:-2], 0)
    if stored_file_crc != calculated_file_crc:
        raise ValueError(
            f"File CRC-16/XMODEM mismatch: stored 0x{stored_file_crc:04X}, "
            f"calculated 0x{calculated_file_crc:04X}"
        )
    if not frames:
        raise ValueError("No application data frames found")

    ordered = sorted(frames, key=lambda row: row["address"])
    cursor = ordered[0]["address"]
    start = cursor
    for row in ordered:
        addr = row["address"]
        end = addr + row["payload_len"]
        if addr != cursor:
            kind = "gap" if addr > cursor else "overlap"
            raise ValueError(f"Application payload {kind} at 0x{cursor:X} / 0x{addr:X}")
        cursor = end
    summary = {
        "frame_count": len(frames),
        "payload_bytes": sum(row["payload_len"] for row in frames),
        "first_payload_address": start,
        "last_payload_end_exclusive": cursor,
        "stored_file_crc16_xmodem": f"0x{stored_file_crc:04X}",
        "calculated_file_crc16_xmodem": f"0x{calculated_file_crc:04X}",
        "file_crc16_xmodem_valid": True,
    }
    return software_id, part_numbers, ordered, summary


def probe_plaintext_at(frames: list[dict], key: int, address: int, length: int) -> bytes:
    for row in frames:
        start = row["address"]
        end = start + row["payload_len"]
        if start <= address and address + length <= end:
            plain = decrypt_bytes(row["payload"], key)
            off = address - start
            return plain[off:off + length]
    raise ValueError(f"Identifier probe range 0x{address:X}..0x{address + length:X} is not transported")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--metadata", type=Path, required=True)
    args = parser.parse_args()

    raw = args.input.read_bytes()
    software_id, part_numbers, frames, frame_summary = parse_dat(raw)
    candidates, erased_cipher, erased_count = recover_key_candidates(frames)
    id_bytes = software_id.encode("ascii")
    matches = [
        key for key in candidates
        if probe_plaintext_at(frames, key, IDENTIFIER_PROBE_OFFSET, len(id_bytes)) == id_bytes
    ]
    if len(matches) != 1:
        raise ValueError(
            f"Software-ID discriminator is not unique: {len(matches)} keys match "
            f"{software_id!r} at 0x{IDENTIFIER_PROBE_OFFSET:X} out of {len(candidates)} candidates"
        )
    key = matches[0]

    image_len = frame_summary["last_payload_end_exclusive"]
    if image_len != 0x100000 or frame_summary["first_payload_address"] != 0x8200:
        raise ValueError(
            f"Unexpected SH7058 application extent: "
            f"0x{frame_summary['first_payload_address']:X}..0x{image_len:X}"
        )
    image = bytearray(b"\xFF" * image_len)
    for row in frames:
        plain = decrypt_bytes(row["payload"], key)
        start = row["address"]
        image[start:start + len(plain)] = plain
    image_bytes = bytes(image)

    required_markers = {
        "software_id": id_bytes,
        "database": b"DATABASE",
        "cpu": b"SH7058",
    }
    marker_offsets = {}
    for name, marker in required_markers.items():
        found = image_bytes.find(marker)
        if found < 0:
            raise ValueError(f"Selected-key image lacks required marker {name}: {marker!r}")
        marker_offsets[name] = f"0x{found:X}"

    part_matches = [pn for pn in part_numbers if pn.encode("ascii") in image_bytes]
    if not part_matches:
        raise ValueError("Decrypted image contains neither of the container's part-number identifiers")
    if image_bytes[:0x8200] != b"\xFF" * 0x8200:
        raise ValueError("Lower untransported flash region is not consistently padded with 0xFF")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.metadata.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(image_bytes)
    metadata = {
        "source_file": args.input.name,
        "source_size_bytes": len(raw),
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "container_format": "Hitachi ECM-CAN A1 15",
        "software_id_from_header": software_id,
        "part_numbers_from_records": part_numbers,
        "part_numbers_found_in_plaintext": part_matches,
        "key_candidate_count": len(candidates),
        "key_matches_exact_software_id_at_probe": len(matches),
        "selected_key": f"0x{key:08X}",
        "software_id_probe_offset": f"0x{IDENTIFIER_PROBE_OFFSET:X}",
        "erased_cipher_word": f"0x{erased_cipher:08X}",
        "erased_cipher_word_occurrences_in_last_32_frames": erased_count,
        **frame_summary,
        "plaintext_size_bytes": len(image_bytes),
        "plaintext_sha256": hashlib.sha256(image_bytes).hexdigest(),
        "plaintext_md5": __import__("hashlib").md5(image_bytes).hexdigest(),
        "plaintext_marker_offsets": marker_offsets,
        "bootloader_transported": False,
        "lower_flash_interpretation": "0x00000..0x081FF padded with FF; DAT contains application region beginning at 0x08200",
    }
    args.metadata.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
