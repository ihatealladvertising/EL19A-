#!/usr/bin/env python3
"""Shared read-only helpers for JD60B Phase 2.

Every script imports this module, so every script walks the same record chain
with the same rule and checks the same input hashes. Nothing here writes to the
input file.
"""
import hashlib
import json
import math
import zipfile
from pathlib import Path

ROM_PATH = Path("E:/Nissan Consult/ReproProgramming/23701JD60B.bin")
ZIP_PATH = Path("dat - Copy.zip")
EXPECTED = {
    "size": 1277906,
    "sha256": "c3157a90658d04e7ca21210155a9dc99b9879a8e53b1fe716b431ceb2b272c14",
    "md5": "c9998f6d39ca1e40ec9e76209d0986b4",
}
PAYLOAD_OFFSET = 5   # length byte + 4 field bytes
FIELD_HEX_BODY = "15f13482"


def hashes(b):
    return {
        "size": len(b),
        "sha256": hashlib.sha256(b).hexdigest(),
        "md5": hashlib.md5(b).hexdigest(),
    }


def load_rom():
    b = ROM_PATH.read_bytes()
    got = hashes(b)
    if got != EXPECTED:
        raise SystemExit("input hash mismatch: %r" % (got,))
    return b


def walk(rom):
    """Walk the record chain on the length rule only. Returns [(offset, length)]."""
    recs = []
    off = 0
    n = len(rom)
    while off < n:
        ln = (rom[off] & 0x3F) + 4
        if off + ln > n:
            break
        recs.append((off, ln))
        off += ln
    return recs


def payload(rom, off, ln):
    return rom[off + PAYLOAD_OFFSET:off + ln - 1]


def checksum_ok(rom, off, ln):
    return (sum(rom[off:off + ln - 1]) & 0xFF) == rom[off + ln - 1]


def load_dats():
    out = {}
    with zipfile.ZipFile(ZIP_PATH) as z:
        for info in z.infolist():
            if info.is_dir():
                continue
            out[info.filename] = z.read(info)
    return out


def outdir():
    d = Path(__file__).resolve().parent
    (d / "raw").mkdir(parents=True, exist_ok=True)
    return d


def dump(path, obj):
    Path(path).write_text(json.dumps(obj, indent=1) + "\n", encoding="utf-8")


def entropy(counts, total):
    if not total:
        return 0.0
    return -sum((c / total) * math.log2(c / total) for c in counts.values() if c)


def entropy_bytes(b):
    from collections import Counter
    return round(entropy(Counter(b), len(b)), 4)


def printable(b):
    return "".join(chr(x) if 32 <= x < 127 else "." for x in b)


def record_class(index, length):
    if index == 0:
        return "record0_identifier"
    if length != 60:
        return "short_record"
    return "body_60"


def fmt(b):
    return " ".join("%02X" % x for x in b)


def rate(hits, total):
    return round(100.0 * hits / total, 4) if total else 0.0
