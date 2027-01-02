"""ROM image validation, identity, integrity and comparison for EL19A f501.

Target identification is kept separate from whole-file integrity:

* Identity uses only established fields observed in the WO90386 live read:
  FID ASCII at 0x13A98 (expected ``8CMCKRN5``), part number ASCII at 0x8204
  (22 bytes = two copies of ``1EL19A00000``), chip marker ASCII at 0x4FD2
  (``SH705822N``), and readable reset SP/PC at 0x0000 (SH big-endian).
  These are IMAGE fields, not a hardware signature. Unverified criteria are
  listed in ``UNVERIFIED_IDENTITY_CRITERIA``.
* Integrity uses the exact 1 MiB size and the checksum fields checked by the
  WO90386 reader: cal16 @0x8200, main16 @0x20000, and the EL19A 32-bit XOR/ADD
  pair @0x99DC/@0x99E4. A tuned image changes the whole-file SHA-256 and MD5;
  those hashes are metadata only and never reject a modified image.
"""

import hashlib

F501_SIZE = 0x100000

FID_ADDR = 0x13A98
FID_LEN = 8
EXPECTED_FID = "8CMCKRN5"

PART_NUMBER_ADDR = 0x8204
PART_NUMBER_LEN = 11
EXPECTED_PART_NUMBER = "1EL19A00000"

CHIP_MARKER_ADDR = 0x4FD2
EXPECTED_CHIP_MARKER = "SH705822N"

CAL16_ADDR = 0x8200
MAIN16_ADDR = 0x20000
EL19A_XOR_ADDR = 0x099DC
EL19A_ADD_ADDR = 0x099E4
EL19A_RANGE_START = 0x08200
EL19A_SKIP = {0x08200, 0x099DC, 0x099E4, 0x20000}

# Criteria that are NOT verified and were not invented as signatures.
UNVERIFIED_IDENTITY_CRITERIA = [
    "No per-image signature or CVN check is implemented.",
    "Chip marker is an ASCII string inside the image, not a hardware ID readback.",
    "Other ECU identity fields beyond FID, part number, chip marker and reset vector are not established.",
    "No check that the image came from this specific vehicle or VIN.",
]


def _u16(data, off):
    return int.from_bytes(data[off:off + 2], "big")


def _ascii_field(data, off, length):
    raw = bytes(data[off:off + length])
    return raw.split(b"\x00", 1)[0].decode("ascii", "replace").strip()


def _hashes(data):
    return {
        "sha256": hashlib.sha256(data).hexdigest(),
        "md5": hashlib.md5(data).hexdigest(),
    }


def checksum_report(image):
    """Recompute the WO90386 checksum fields. Returns per-check dicts."""
    raw = bytes(image)
    report = {}
    if len(raw) < F501_SIZE:
        return {"error": "image too small for checksum checks: %d" % len(raw)}
    split = MAIN16_ADDR

    stored = _u16(raw, CAL16_ADDR)
    calc = sum(int.from_bytes(raw[o:o + 2], "big") for o in range(0x8202, split, 2)) & 0xFFFF
    report["cal16"] = {"addr": hex(CAL16_ADDR), "stored": stored, "calc": calc,
                       "ok": stored == calc}

    stored = _u16(raw, split)
    calc = sum(int.from_bytes(raw[o:o + 2], "big") for o in range(split + 2, len(raw), 2)) & 0xFFFF
    report["main16"] = {"addr": hex(MAIN16_ADDR), "stored": stored, "calc": calc,
                        "ok": stored == calc}

    stored_xor = int.from_bytes(raw[EL19A_XOR_ADDR:EL19A_XOR_ADDR + 4], "big")
    stored_add = int.from_bytes(raw[EL19A_ADD_ADDR:EL19A_ADD_ADDR + 4], "big")
    calc_xor = 0
    calc_add = 0
    for off in range(EL19A_RANGE_START, len(raw), 4):
        if off in EL19A_SKIP:
            continue
        word = int.from_bytes(raw[off:off + 4], "big")
        calc_xor ^= word
        calc_add = (calc_add + word) & 0xFFFFFFFF
    report["el19a_xor_add"] = {
        "stored_xor": stored_xor, "calc_xor": calc_xor, "xor_ok": stored_xor == calc_xor,
        "stored_add": stored_add, "calc_add": calc_add, "add_ok": stored_add == calc_add,
    }
    return report


def identify(image):
    """Return target identification from established image fields."""
    raw = bytes(image)
    info = {"size": len(raw), "checks": {}, "unverified_criteria": list(UNVERIFIED_IDENTITY_CRITERIA)}
    checks = info["checks"]
    if len(raw) < CHIP_MARKER_ADDR + 16:
        info.update({"fid": None, "part_number": None, "chip_marker": None,
                     "reset_sp": None, "reset_pc": None, "target_match": False})
        return info
    fid = _ascii_field(raw, FID_ADDR, FID_LEN)
    pn_raw = bytes(raw[PART_NUMBER_ADDR:PART_NUMBER_ADDR + PART_NUMBER_LEN * 2])
    pn_a = _ascii_field(pn_raw, 0, PART_NUMBER_LEN)
    pn_b = _ascii_field(pn_raw, PART_NUMBER_LEN, PART_NUMBER_LEN)
    chip = _ascii_field(raw, CHIP_MARKER_ADDR, 16)
    reset_sp = int.from_bytes(raw[0:4], "big")
    reset_pc = int.from_bytes(raw[4:8], "big")
    checks["fid_matches"] = fid == EXPECTED_FID
    checks["part_number_matches"] = pn_a == EXPECTED_PART_NUMBER and pn_b == EXPECTED_PART_NUMBER
    checks["chip_marker_contains_sh7058"] = "SH7058" in chip
    checks["reset_vector_readable"] = len(raw) >= 8 and reset_pc != 0
    info.update({
        "fid": fid, "part_number": pn_a, "part_number_copy_matches": pn_a == pn_b,
        "chip_marker": chip, "reset_sp": "0x%08X" % reset_sp,
        "reset_pc": "0x%08X" % reset_pc,
        "target_match": all(checks.values()),
    })
    return info


def validate_image(image, path=None):
    """Return a full non-destructive validation report."""
    raw = bytes(image)
    ident = identify(raw)
    ck = checksum_report(raw)
    checksums_ok = None
    if "error" not in ck:
        checksums_ok = (ck["cal16"]["ok"] and ck["main16"]["ok"] and
                        ck["el19a_xor_add"]["xor_ok"] and ck["el19a_xor_add"]["add_ok"])
    report = {
        "path": str(path) if path else None,
        "size": len(raw),
        "size_1mib_ok": len(raw) == F501_SIZE,
        "hashes": _hashes(raw),
        "identity": ident,
        "target_match": bool(ident["target_match"]),
        "checksums": ck,
        "checksums_ok": checksums_ok,
        "complete": len(raw) == F501_SIZE,
        "integrity_ok": len(raw) == F501_SIZE and bool(checksums_ok),
        "notes": [
            "Whole-file SHA-256/MD5 are metadata only; a tuned image has a different hash.",
            "Target identification and checksum integrity are checked separately.",
            "Checksum fields are the WO90386/writer layout; a valid modified image must have updated checksum fields.",
        ],
    }
    if len(raw) != F501_SIZE:
        report["notes"].append("Image is incomplete or wrong size (expected %d bytes)." % F501_SIZE)
    return report


def _changed_ranges(a, b, limit_len=None):
    n = min(len(a), len(b), limit_len if limit_len is not None else min(len(a), len(b)))
    ranges = []
    i = 0
    while i < n:
        if a[i] != b[i]:
            start = i
            while i < n and a[i] != b[i]:
                i += 1
            ranges.append({"start": "0x%06X" % start, "end": "0x%06X" % (i - 1), "length": i - start})
        else:
            i += 1
    return ranges


def compare_images(reference, candidate):
    """Compare a candidate image against a reference (stock or fresh read)."""
    ref = bytes(reference)
    cand = bytes(candidate)
    if len(ref) != len(cand):
        return {
            "same_size": False, "identical": False,
            "incomplete": len(ref) != F501_SIZE or len(cand) != F501_SIZE,
            "reference_size": len(ref), "candidate_size": len(cand),
            "changed_byte_count": None, "changed_ranges": [],
            "note": "size mismatch; cannot do a byte-for-byte comparison",
        }
    ranges = _changed_ranges(ref, cand)
    return {
        "same_size": True,
        "size": len(ref),
        "incomplete": len(ref) != F501_SIZE,
        "identical": not ranges,
        "changed_byte_count": sum(r["length"] for r in ranges),
        "changed_range_count": len(ranges),
        "changed_ranges": ranges,
        "reference_sha256": hashlib.sha256(ref).hexdigest(),
        "candidate_sha256": hashlib.sha256(cand).hexdigest(),
    }


def verify_readback(intended, readback):
    """Verify a fresh read-back against the intended image."""
    rep = compare_images(intended, readback)
    rep["verified"] = bool(rep.get("same_size") and rep.get("identical") and not rep.get("incomplete"))
    if not rep["verified"]:
        rep["mismatch"] = ("incomplete/size mismatch" if not rep.get("same_size")
                           else "bytes differ from intended image")
    return rep
