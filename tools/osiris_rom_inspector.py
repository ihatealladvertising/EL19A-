#!/usr/bin/env python3
"""
UpRev OsirisROM Container Parser & Payload Structural Profiler (`tools/osiris_rom_inspector.py`)

Companion module for `tools/sh705x_rom_loader.py` and `tools/nissan_sh705x_workbench.py`.
Strictly isolates container framing (`UpRev Osiris ROM File Ver ...`, `ROMData`, trailer TLV
sections) from flat ROM calibration scanners, and provides deterministic payload diagnostics
(entropy, adjacent u32_be XOR periodicity, `k % 64` 8-byte pair lattice profiling, and donor
`.bin` differential checks).
"""
from __future__ import annotations

import hashlib
import json
import math
import struct
import zipfile
import zlib
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


OSIRIS_MAGIC_PREFIX = b"UpRev Osiris ROM File Ver "
DEFAULT_SECTION_TABLE_OFFSET = 0x60
EXPECTED_ROMDATA_BYTES = 0x100000  # 1,048,576 bytes
_M32 = 0xFFFFFFFF
_M16 = 0xFFFF


@dataclass(frozen=True)
class OsirisSection:
    """Single TLV-like tagged block inside an UpRev `.OsirisROM` container."""
    tag: str
    offset: int
    tag_bytes: int
    payload_len: int
    total_record_len: int
    flags: int
    data_offset: int
    trailer_offset: int
    trailer_len: int
    trailer_hex: str
    data_sha256: str


@dataclass
class OsirisContainerInfo:
    """Parsed structural view of an UpRev `.OsirisROM` container."""
    source_name: str
    file_size: int
    file_sha256: str
    version_banner: str
    header_prefix_hex: str
    sections: List[OsirisSection] = field(default_factory=list)
    romdata_offset: Optional[int] = None
    romdata_size: Optional[int] = None
    romdata_sha256: Optional[str] = None
    is_encrypted_or_obfuscated: bool = True
    trailing_unparsed_bytes: int = 0


@dataclass
class BlockProfile:
    """64 KB payload slice diagnostics."""
    offset: int
    size: int
    shannon_entropy: float
    unique_u32_be: int
    unique_adj_xor: int


@dataclass
class PairLatticeProfile:
    """Diagnostics for 8-byte (even/odd u32_be) pair XOR periodicity in 0x0C0000..0x100000."""
    region_offset: int
    region_size: int
    total_pairs: int
    unique_pair_xors: int
    modulus_pairs: int
    pure_residue_classes: int
    deviating_pairs: int
    deviating_residues: List[int]
    top_pair_xors: List[Tuple[str, int]]


@dataclass
class OsirisPayloadProfile:
    """Full structural & statistical profile of an extracted `ROMData` payload."""
    romdata_size: int
    romdata_sha256: str
    overall_entropy: float
    block_profiles: List[BlockProfile]
    upper_quarter_lattice: Optional[PairLatticeProfile] = None


def _shannon_entropy(buf: bytes) -> float:
    if not buf:
        return 0.0
    freq = [0] * 256
    for b in buf:
        freq[b] += 1
    n = len(buf)
    return -sum((c / n) * math.log2(c / n) for c in freq if c)


def is_osiris_rom(raw: bytes) -> bool:
    """Return True if buffer starts with the UpRev Osiris container banner."""
    return raw.startswith(OSIRIS_MAGIC_PREFIX)


# ---------------------------------------------------------------------------
# Verified UpRev OsirisROM Chunk Unmasker & 2-Round 16-bit ARX ROM Cipher
# ---------------------------------------------------------------------------


def mong_data(seed: int, length: int) -> bytes:
    """Deterministic `FileChunk.getMongData(seed, length)` XOR keystream using CRC32."""
    out = bytearray(length)
    crc32 = zlib.crc32
    pack_into = struct.pack_into
    for i in range(0, length, 4):
        s = (seed + (i // 4) * 5) & _M32
        blk = struct.pack(">4I", s, s, s, s)
        c = crc32(blk) & _M32
        rem = length - i
        if rem >= 4:
            pack_into(">I", out, i, c)
        else:
            out[i:length] = c.to_bytes(4, "big")[:rem]
    return bytes(out)


def _xor_bytes(data: bytes, keystream: bytes) -> bytes:
    if not data:
        return b""
    a = int.from_bytes(data, "big")
    b = int.from_bytes(keystream[: len(data)], "big")
    return (a ^ b).to_bytes(len(data), "big")


def rol16(v: int, n: int) -> int:
    """16-bit left rotation matching `NissanUtils.RotateLeft(ushort, int)`."""
    n &= 31
    v &= _M16
    return (((v << n) & _M16) | (v >> ((16 - n) & 31))) & _M16


def unlock_clone(word: int, k1: int, k2: int) -> int:
    """Encrypt one 32-bit big-endian plaintext word with `(k1, k2)`."""
    lo = word & _M16
    hi = (word >> 16) & _M16
    a = (lo + (k1 & _M16)) & _M16
    b = ((rol16(a, 2) + a - 1) & _M16) ^ hi
    c = ((k2 & _M16) + b) & _M16
    v = (rol16(c, 1) + c - 1) & _M16
    d = (v ^ rol16(v, 4) ^ lo) & _M16
    return ((d << 16) | b) & _M32


def unlock_inv_clone(word: int, k1: int, k2: int) -> int:
    """Decrypt one 32-bit big-endian ciphertext word with `(k1, k2)`."""
    hi = (word >> 16) & _M16
    lo = word & _M16
    c = ((k2 & _M16) + lo) & _M16
    v = (c + ((rol16(c, 1) - 1) & _M16)) & _M16
    p_lo = (v ^ rol16(v, 4) ^ hi) & _M16
    a = (p_lo + (k1 & _M16)) & _M16
    t = (a + ((rol16(a, 2) - 1) & _M16)) & _M16
    p_hi = (t ^ lo) & _M16
    return ((p_hi << 16) | p_lo) & _M32


def decrypt_osiris_array(data: bytes, k1: int, k2: int) -> bytes:
    """Apply `UnlockInvClone` across big-endian 32-bit words of an unmasked `ROMData` chunk."""
    out = bytearray(data)
    n = len(out) & ~3
    unpack_from = struct.unpack_from
    pack_into = struct.pack_into
    k1m = k1 & _M16
    k2m = k2 & _M16
    for i in range(0, n, 4):
        w = unpack_from(">I", out, i)[0]
        hi = (w >> 16) & _M16
        lo = w & _M16
        c = (k2m + lo) & _M16
        r1 = ((c << 1) & _M16) | (c >> 15)
        v = (c + ((r1 - 1) & _M16)) & _M16
        r4 = ((v << 4) & _M16) | (v >> 12)
        p_lo = (v ^ r4 ^ hi) & _M16
        a = (p_lo + k1m) & _M16
        r2 = ((a << 2) & _M16) | (a >> 14)
        t = (a + ((r2 - 1) & _M16)) & _M16
        p_hi = (t ^ lo) & _M16
        pack_into(">I", out, i, (p_hi << 16) | p_lo)
    return bytes(out)


def encrypt_osiris_array(data: bytes, k1: int, k2: int) -> bytes:
    """Apply `UnlockClone` across big-endian 32-bit words (exact inverse of `decrypt_osiris_array`)."""
    out = bytearray(data)
    n = len(out) & ~3
    unpack_from = struct.unpack_from
    pack_into = struct.pack_into
    k1m = k1 & _M16
    k2m = k2 & _M16
    for i in range(0, n, 4):
        w = unpack_from(">I", out, i)[0]
        lo = w & _M16
        hi = (w >> 16) & _M16
        a = (lo + k1m) & _M16
        r2 = ((a << 2) & _M16) | (a >> 14)
        b = (((r2 + a - 1) & _M16) ^ hi) & _M16
        c = (k2m + b) & _M16
        r1 = ((c << 1) & _M16) | (c >> 15)
        v = (r1 + c - 1) & _M16
        r4 = ((v << 4) & _M16) | (v >> 12)
        d = (v ^ r4 ^ lo) & _M16
        pack_into(">I", out, i, (d << 16) | b)
    return bytes(out)


def parse_osiris_chunks_v2(raw: bytes, source_name: str = "<memory>") -> Dict[str, Any]:
    """
    Parse real 24-byte-header UpRev `.OsirisROM` chunks (`8B tag + <IIII(payload_len, total_len, flag, crc)`),
    unmask `flag == 1` chunks via `mong_data(crc, payload_len)`, and validate stored CRC32 values.
    """
    if not is_osiris_rom(raw):
        raise ValueError(f"{source_name}: missing UpRev Osiris magic header")
    if len(raw) < DEFAULT_SECTION_TABLE_OFFSET + 24:
        raise ValueError(f"{source_name}: truncated UpRev Osiris header")

    ver_line = raw[:64].split(b"\r", 1)[0].split(b"\n", 1)[0].split(b"\x1a", 1)[0]
    version_banner = ver_line.decode("ascii", errors="replace").strip()
    uid = struct.unpack_from("<I", raw, 64)[0]
    vmaj = raw[68] * 256 + raw[69]
    vmin = raw[70] * 256 + raw[71]

    pos = DEFAULT_SECTION_TABLE_OFFSET
    chunks: List[Dict[str, Any]] = []
    while pos + 24 <= len(raw):
        tag_raw = raw[pos : pos + 8]
        if not all(0x20 <= b <= 0x7E for b in tag_raw):
            break
        payload_len, total_rec_len, flag, stored_crc = struct.unpack_from("<IIII", raw, pos + 8)
        if payload_len == 0 and total_rec_len == 0:
            break
        if pos + 24 + payload_len > len(raw):
            raise ValueError(
                f"{source_name}: truncated chunk {tag_raw.decode('ascii', errors='replace').strip()!r} at 0x{pos:X}"
            )
        chunk_raw = raw[pos + 24 : pos + 24 + payload_len]
        if flag == 1:
            ks = mong_data(stored_crc, payload_len)
            plain = _xor_bytes(chunk_raw, ks)
        elif flag == 0:
            plain = chunk_raw
        else:
            raise ValueError(f"{source_name}: unsupported obfuscation flag {flag} in chunk {tag_raw!r}")

        computed_crc = zlib.crc32(plain) & _M32
        crc_ok = computed_crc == stored_crc
        tag_name = tag_raw.decode("ascii").strip()
        chunks.append(
            {
                "tag": tag_name,
                "offset": pos,
                "payload_len": payload_len,
                "total_rec_len": total_rec_len,
                "flag": flag,
                "stored_crc": stored_crc,
                "computed_crc": computed_crc,
                "crc_ok": crc_ok,
                "unmasked_data": plain,
            }
        )
        step = total_rec_len if total_rec_len >= 24 + payload_len else (24 + payload_len)
        pos += step

    if not chunks:
        raise ValueError(f"{source_name}: no valid 24-byte-header chunks found at 0x{DEFAULT_SECTION_TABLE_OFFSET:X}")

    return {
        "source_name": source_name,
        "version_banner": version_banner,
        "uid": uid,
        "version": f"{vmaj}.{vmin}",
        "consumed_bytes": pos,
        "trailing_bytes": max(0, len(raw) - pos),
        "chunks": chunks,
    }


def decrypt_osiris_rom(
    raw: bytes,
    source_name: str = "<memory>",
    *,
    verify_roundtrip: bool = True,
) -> Tuple[bytes, Dict[str, Any]]:
    """
    Validate, unmask, and ARX-decrypt an UpRev `.OsirisROM` container to flat SH705x ROM bytes.

    Raises `ValueError` if chunk CRCs fail, `Keys` is missing, or `ROMKey == 0`.
    """
    parsed = parse_osiris_chunks_v2(raw, source_name=source_name)
    chunks = parsed["chunks"]
    bad_crcs = [c["tag"] for c in chunks if not c["crc_ok"]]
    if bad_crcs:
        raise ValueError(f"{source_name}: Osiris chunk CRC mismatch in {bad_crcs}")

    keys_chunk = next((c for c in chunks if c["tag"] == "Keys"), None)
    if keys_chunk is None or len(keys_chunk["unmasked_data"]) < 12:
        raise ValueError(f"{source_name}: container lacks a valid Keys chunk; cannot decrypt")

    unlock_key, stub_key, rom_key = struct.unpack_from(">III", keys_chunk["unmasked_data"], 0)
    if rom_key == 0:
        raise ValueError(f"{source_name}: Keys chunk declares rom_key=0x00000000")

    rom_chunk = next((c for c in chunks if c["tag"] == "ROMData"), None)
    if rom_chunk is None:
        raise ValueError(f"{source_name}: container lacks a ROMData chunk")
    cipher_romdata = rom_chunk["unmasked_data"]
    if len(cipher_romdata) % 4 != 0:
        raise ValueError(f"{source_name}: ROMData payload length {len(cipher_romdata)} is not 4-byte aligned")

    k1 = (rom_key >> 16) & _M16
    k2 = rom_key & _M16
    plaintext_rom = decrypt_osiris_array(cipher_romdata, k1, k2)
    roundtrip_ok = True
    if verify_roundtrip:
        re_enc = encrypt_osiris_array(plaintext_rom, k1, k2)
        roundtrip_ok = re_enc == cipher_romdata
        if not roundtrip_ok:
            raise ValueError(f"{source_name}: ARX encrypt(decrypt(ROMData)) round-trip verification failed")

    text_chunks: Dict[str, str] = {}
    for c in chunks:
        if c["tag"] in ("TuneDesc", "TuneVer", "AITuneDesc"):
            txt = c["unmasked_data"].rstrip(b"\x00").decode("ascii", errors="replace").strip()
            if txt:
                text_chunks[c["tag"]] = txt

    meta = {
        "decryptable": True,
        "version_banner": parsed["version_banner"],
        "uid_hex": f"0x{parsed['uid']:08X}",
        "version": parsed["version"],
        "container_consumed": parsed["consumed_bytes"] == len(raw),
        "chunk_crc_all_ok": True,
        "unlock_key_hex": f"0x{unlock_key:08X}",
        "stub_key_hex": f"0x{stub_key:08X}",
        "rom_key_hex": f"0x{rom_key:08X}",
        "k1_hex": f"0x{k1:04X}",
        "k2_hex": f"0x{k2:04X}",
        "romdata_size": len(plaintext_rom),
        "romdata_cipher_sha256": hashlib.sha256(cipher_romdata).hexdigest(),
        "plaintext_sha256": hashlib.sha256(plaintext_rom).hexdigest(),
        "roundtrip_verified": roundtrip_ok if verify_roundtrip else None,
        "text_chunks": text_chunks,
        "chunks": [
            {
                "tag": c["tag"],
                "offset": f"0x{c['offset']:X}",
                "payload_len": c["payload_len"],
                "flag": c["flag"],
                "crc_hex": f"0x{c['stored_crc']:08X}",
                "crc_ok": c["crc_ok"],
            }
            for c in chunks
        ],
    }
    return plaintext_rom, meta


def parse_osiris_container(raw: bytes, source_name: str = "<memory>") -> OsirisContainerInfo:
    """
    Parse UpRev `.OsirisROM` header, `ROMData` slice bounds, and trailer tag sections.

    Uses the verified 24-byte chunk header (`8B tag + <IIII(payload_len, total_len, flag, crc)`)
    when all chunk CRC32 checksums validate, with fallback to legacy 20-byte `<III` framing.
    Raises ValueError if the buffer is not a valid UpRev Osiris container.
    """
    if not is_osiris_rom(raw):
        raise ValueError(f"{source_name}: missing UpRev Osiris magic header")

    try:
        v2 = parse_osiris_chunks_v2(raw, source_name=source_name)
    except ValueError:
        v2 = None

    if v2 is not None and all(c["crc_ok"] for c in v2["chunks"]):
        sections_v2: List[OsirisSection] = []
        r_off: Optional[int] = None
        r_size: Optional[int] = None
        r_sha: Optional[str] = None
        for c in v2["chunks"]:
            pos = int(c["offset"])
            plen = int(c["payload_len"])
            tlen_rec = int(c["total_rec_len"])
            doff = pos + 24
            pend = doff + plen
            step = tlen_rec if tlen_rec >= 24 + plen else (24 + plen)
            eoff = min(len(raw), pos + step)
            trailer = raw[pend:eoff] if eoff > pend else b""
            sec_bytes = raw[doff:pend]
            sec_hash = hashlib.sha256(sec_bytes).hexdigest()
            sections_v2.append(
                OsirisSection(
                    tag=c["tag"],
                    offset=pos,
                    tag_bytes=8,
                    payload_len=plen,
                    total_record_len=tlen_rec,
                    flags=int(c["flag"]),
                    data_offset=doff,
                    trailer_offset=pend,
                    trailer_len=len(trailer),
                    trailer_hex=trailer.hex(),
                    data_sha256=sec_hash,
                )
            )
            if c["tag"] == "ROMData":
                r_off = doff
                r_size = plen
                r_sha = sec_hash
        return OsirisContainerInfo(
            source_name=source_name,
            file_size=len(raw),
            file_sha256=hashlib.sha256(raw).hexdigest(),
            version_banner=v2["version_banner"],
            header_prefix_hex=raw[0x40:0x60].hex(),
            sections=sections_v2,
            romdata_offset=r_off,
            romdata_size=r_size,
            romdata_sha256=r_sha,
            is_encrypted_or_obfuscated=True,
            trailing_unparsed_bytes=int(v2["trailing_bytes"]),
        )

    ver_line = raw[:48].split(b"\r\n", 1)[0].split(b"\x1a", 1)[0]
    version_banner = ver_line.decode("ascii", errors="replace").strip()

    sections: List[OsirisSection] = []
    pos = DEFAULT_SECTION_TABLE_OFFSET
    romdata_offset: Optional[int] = None
    romdata_size: Optional[int] = None
    romdata_sha256: Optional[str] = None

    while pos + 20 <= len(raw):
        if raw[pos : pos + 10] == b"AITuneDesc":
            tag_raw = raw[pos : pos + 10]
            tlen = 10
        elif all(32 <= b < 127 for b in raw[pos : pos + 8]):
            tag_raw = raw[pos : pos + 8]
            tlen = 8
        else:
            break

        # Record layout: tag + three LE u32 fields + payload + optional trailer.
        # The record length includes both payload and the trailing bytes.
        if pos + tlen + 12 > len(raw):
            break

        payload_len, total_rec_len, flags = struct.unpack_from("<III", raw, pos + tlen)
        data_offset = pos + tlen + 12
        payload_end = data_offset + payload_len
        end_offset = pos + total_rec_len

        if (
            total_rec_len < tlen + 12 + payload_len
            or end_offset > len(raw)
            or payload_end > end_offset
        ):
            break

        trailer = raw[payload_end:end_offset]
        tag_name = tag_raw.decode("ascii").strip()
        sec_bytes = raw[data_offset:payload_end]
        sec_hash = hashlib.sha256(sec_bytes).hexdigest()

        sections.append(
            OsirisSection(
                tag=tag_name,
                offset=pos,
                tag_bytes=tlen,
                payload_len=payload_len,
                total_record_len=total_rec_len,
                flags=flags,
                data_offset=data_offset,
                trailer_offset=payload_end,
                trailer_len=len(trailer),
                trailer_hex=trailer.hex(),
                data_sha256=sec_hash,
            )
        )

        if tag_name == "ROMData":
            romdata_offset = data_offset
            romdata_size = payload_len
            romdata_sha256 = sec_hash

        pos = end_offset

    if not sections:
        raise ValueError(
            f"{source_name}: UpRev header matched, but no valid section records found at 0x{DEFAULT_SECTION_TABLE_OFFSET:X}"
        )

    return OsirisContainerInfo(
        source_name=source_name,
        file_size=len(raw),
        file_sha256=hashlib.sha256(raw).hexdigest(),
        version_banner=version_banner,
        header_prefix_hex=raw[0x40:0x60].hex(),
        sections=sections,
        romdata_offset=romdata_offset,
        romdata_size=romdata_size,
        romdata_sha256=romdata_sha256,
        is_encrypted_or_obfuscated=True,
        trailing_unparsed_bytes=max(0, len(raw) - pos),
    )


def extract_romdata_slice(raw: bytes, source_name: str = "<memory>") -> Tuple[OsirisContainerInfo, bytes]:
    """
    Validate container framing and return `(container_info, raw_romdata_bytes)`.

    NOTE: The returned `raw_romdata_bytes` buffer is still obfuscated/encrypted and must NOT
    be passed directly into flat SH705x table/axis scanners without verified decryption.
    """
    info = parse_osiris_container(raw, source_name=source_name)
    if info.romdata_offset is None or info.romdata_size is None:
        raise ValueError(f"{source_name}: container lacks a valid ROMData section")
    payload = raw[info.romdata_offset : info.romdata_offset + info.romdata_size]
    return info, payload


def profile_romdata_payload(payload: bytes, block_size: int = 0x10000) -> OsirisPayloadProfile:
    """
    Compute structural diagnostics across the extracted `ROMData` payload, including
    64 KB entropy / adjacent-word XOR metrics and the `k % 64` 8-byte pair lattice check
    in `0x0C0000..0x100000`.
    """
    blocks: List[BlockProfile] = []
    for off in range(0, len(payload), block_size):
        chunk = payload[off : off + block_size]
        n_words = len(chunk) // 4
        if n_words >= 2:
            words = struct.unpack(f">{n_words}I", chunk[: n_words * 4])
            adj_xor = [words[i] ^ words[i + 1] for i in range(n_words - 1)]
            uniq_w = len(set(words))
            uniq_ax = len(set(adj_xor))
        else:
            uniq_w = 0
            uniq_ax = 0

        blocks.append(
            BlockProfile(
                offset=off,
                size=len(chunk),
                shannon_entropy=round(_shannon_entropy(chunk), 6),
                unique_u32_be=uniq_w,
                unique_adj_xor=uniq_ax,
            )
        )

    lattice: Optional[PairLatticeProfile] = None
    if len(payload) >= 0x100000:
        region_off = 0x0C0000
        region = payload[region_off:0x100000]
        w_reg = struct.unpack(f">{len(region) // 4}I", region)
        pair_xor = [w_reg[2 * k] ^ w_reg[2 * k + 1] for k in range(len(w_reg) // 2)]

        mod = 64  # 64 pairs = 512 bytes
        buckets: Dict[int, Counter] = defaultdict(Counter)
        for k, val in enumerate(pair_xor):
            buckets[k % mod][val] += 1

        pure_classes = sum(1 for r in range(mod) if len(buckets[r]) == 1)
        deviating_residues = sorted(r for r in range(mod) if len(buckets[r]) > 1)
        deviating_pairs = sum(
            1
            for k, val in enumerate(pair_xor)
            if val != buckets[k % mod].most_common(1)[0][0]
        )
        top_xors = [(f"0x{val:08X}", cnt) for val, cnt in Counter(pair_xor).most_common(8)]

        lattice = PairLatticeProfile(
            region_offset=region_off,
            region_size=len(region),
            total_pairs=len(pair_xor),
            unique_pair_xors=len(set(pair_xor)),
            modulus_pairs=mod,
            pure_residue_classes=pure_classes,
            deviating_pairs=deviating_pairs,
            deviating_residues=deviating_residues,
            top_pair_xors=top_xors,
        )

    return OsirisPayloadProfile(
        romdata_size=len(payload),
        romdata_sha256=hashlib.sha256(payload).hexdigest(),
        overall_entropy=round(_shannon_entropy(payload), 6),
        block_profiles=blocks,
        upper_quarter_lattice=lattice,
    )


def compare_against_donor(payload: bytes, donor_rom: bytes, block_size: int = 0x10000) -> Dict[str, object]:
    """
    Compare an extracted `ROMData` slice against a candidate flat stock donor ROM.
    Useful for testing candidate unmasking transforms or verifying non-identity.
    """
    cmp_len = min(len(payload), len(donor_rom))
    block_diffs = []
    for off in range(0, cmp_len, block_size):
        end = min(off + block_size, cmp_len)
        diffs = sum(1 for a, b in zip(payload[off:end], donor_rom[off:end]) if a != b)
        block_diffs.append({"offset": f"0x{off:06X}", "size": end - off, "byte_diffs": diffs})

    total_diffs = sum(b["byte_diffs"] for b in block_diffs)
    return {
        "payload_size": len(payload),
        "donor_size": len(donor_rom),
        "compared_bytes": cmp_len,
        "exact_match": (len(payload) == len(donor_rom) and total_diffs == 0),
        "total_byte_diffs": total_diffs,
        "mismatch_ratio": round(total_diffs / cmp_len, 6) if cmp_len else 1.0,
        "block_diffs": block_diffs,
    }


def _read_path_or_zip(path_or_spec: "Path | str") -> Tuple[bytes, str]:
    s = str(path_or_spec)
    if "!" in s:
        outer_s, member = s.split("!", 1)
        if outer_s.lower().endswith(".zip") and member and Path(outer_s).exists():
            with zipfile.ZipFile(outer_s) as zf:
                return zf.read(member), Path(member).name
    p = Path(path_or_spec)
    return p.read_bytes(), p.name


def inspect_osiris_file(
    path: "Path | str",
    donor_path: Optional["Path | str"] = None,
    *,
    decrypt_out: Optional[Path] = None,
) -> Dict[str, object]:
    """High-level entry point returning a JSON-serializable inspection report."""
    raw, src_name = _read_path_or_zip(path)
    info, payload = extract_romdata_slice(raw, source_name=src_name)
    prof = profile_romdata_payload(payload)
    donor_bytes: Optional[bytes] = None
    if donor_path is not None:
        donor_bytes, _ = _read_path_or_zip(donor_path)
    try:
        plaintext_rom, dec_meta = decrypt_osiris_rom(raw, source_name=src_name, verify_roundtrip=True)
        if decrypt_out is not None:
            decrypt_out.parent.mkdir(parents=True, exist_ok=True)
            decrypt_out.write_bytes(plaintext_rom)
            dec_meta["decrypt_out"] = str(decrypt_out)
        if donor_bytes is not None:
            dec_meta["plaintext_donor_comparison"] = compare_against_donor(
                plaintext_rom, donor_bytes
            )
    except ValueError as exc:
        dec_meta = {"decryptable": False, "reason": str(exc)}

    report: Dict[str, object] = {
        "container": asdict(info),
        "payload_profile": asdict(prof),
        "decoder": dec_meta,
    }
    if donor_bytes is not None:
        report["donor_comparison"] = compare_against_donor(payload, donor_bytes)
    return report


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Inspect and optionally decrypt UpRev .OsirisROM containers.")
    parser.add_argument("osiris_file", type=Path, help="Path to .OsirisROM file")
    parser.add_argument("--donor", type=Path, default=None, help="Optional flat donor .bin file to diff against")
    parser.add_argument("--decrypt-out", type=Path, default=None, help="Optional path to write verified plaintext SH705x .bin")
    parser.add_argument("--json", action="store_true", help="Emit full JSON report")
    args = parser.parse_args()

    rep = inspect_osiris_file(args.osiris_file, donor_path=args.donor, decrypt_out=args.decrypt_out)
    if args.json:
        print(json.dumps(rep, indent=2))
    else:
        c = rep["container"]
        p = rep["payload_profile"]
        dec = rep.get("decoder", {})
        print(f"File: {c['source_name']} ({c['file_size']} bytes) | Banner: {c['version_banner']}")
        print(f"ROMData: offset=0x{c['romdata_offset']:X}, size=0x{c['romdata_size']:X}, sha256={c['romdata_sha256'][:16]}...")
        print("Sections:", ", ".join(f"{s['tag']}({s['payload_len']}B @ 0x{s['offset']:X})" for s in c["sections"]))
        print(f"Overall entropy: {p['overall_entropy']} bits/byte | Unparsed trailing bytes: {c['trailing_unparsed_bytes']}")
        if dec.get("decryptable"):
            print(
                f"Decoder: DECRYPTABLE | rom_key={dec['rom_key_hex']} "
                f"| plaintext_sha256={dec['plaintext_sha256'][:16]}... "
                f"| roundtrip={dec['roundtrip_verified']}"
            )
            if args.decrypt_out:
                print(f"Decrypted image written to: {args.decrypt_out}")
        else:
            print(f"Decoder: NOT DECRYPTABLE ({dec.get('reason', 'unknown')})")
        lat = p.get("upper_quarter_lattice")
        if lat:
            print(
                f"Upper-quarter pair lattice (0x{lat['region_offset']:06X}..0x100000): "
                f"{lat['pure_residue_classes']}/{lat['modulus_pairs']} pure (k % 64) classes, "
                f"{lat['deviating_pairs']}/{lat['total_pairs']} deviating pairs (residues={lat['deviating_residues']})"
            )
        if "donor_comparison" in rep:
            dc = rep["donor_comparison"]
            print(
                f"Donor diff ({args.donor.name}): {dc['total_byte_diffs']}/{dc['compared_bytes']} bytes differ "
                f"({dc['mismatch_ratio']*100:.2f}%)"
            )

