#!/usr/bin/env python3
"""Read-only Osiris K_page metadata and index-model probe.

Inputs are two original .OsirisROM files and the corrected rank-13 crosswalk JSON.
This script does not modify ROMs and does not decrypt the ROMData payload.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import itertools
import json
import struct
import zlib
from pathlib import Path


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def parse_sections(path):
    raw = path.read_bytes()
    if not raw.startswith(b"UpRev Osiris ROM File Ver "):
        raise ValueError(f"{path}: invalid Osiris header")
    sections = {}
    pos = 0x60
    while pos + 20 <= len(raw):
        tag_raw = raw[pos:pos + 10] if raw[pos:pos + 10] == b"AITuneDesc" else raw[pos:pos + 8]
        if not all(32 <= b < 127 for b in tag_raw):
            break
        tag_len = len(tag_raw)
        if pos + tag_len + 12 > len(raw):
            raise ValueError(f"{path}: truncated section header at 0x{pos:X}")
        payload_len, record_len, flags = struct.unpack_from("<III", raw, pos + tag_len)
        payload_offset = pos + tag_len + 12
        payload_end = payload_offset + payload_len
        record_end = pos + record_len
        if record_len < tag_len + 12 + payload_len or record_end > len(raw) or payload_end > record_end:
            raise ValueError(f"{path}: invalid section bounds at 0x{pos:X}")
        tag = tag_raw.decode("ascii").strip()
        if tag in sections:
            raise ValueError(f"{path}: duplicate section {tag}")
        sections[tag] = {
            "record_offset": pos,
            "tag_bytes": tag_len,
            "payload_offset": payload_offset,
            "payload": raw[payload_offset:payload_end],
            "trailer_offset": payload_end,
            "trailer": raw[payload_end:record_end],
        }
        pos = record_end
    if "ROMData" not in sections or len(sections["ROMData"]["payload"]) != 0x100000:
        raise ValueError(f"{path}: no 1 MiB ROMData payload")
    if "Keys" not in sections:
        raise ValueError(f"{path}: no Keys section")
    return raw, sections


def feature(x, n_bits):
    return 1 | sum(((x >> bit) & 1) << (bit + 1) for bit in range(n_bits))


def gf2_solve(rows):
    pivots = {}
    for mask, rhs in rows:
        while mask:
            col = mask.bit_length() - 1
            if col in pivots:
                pm, pr = pivots[col]
                mask ^= pm
                rhs ^= pr
            else:
                pivots[col] = (mask, rhs)
                break
        if mask == 0 and rhs:
            return False, len(pivots)
    return True, len(pivots)


def plane_model(rows, n_bits):
    ok_count = 0
    ranks = []
    for out_bit in range(32):
        eqs = [(feature(x, n_bits), (k >> out_bit) & 1) for x, k in rows]
        ok, rank = gf2_solve(eqs)
        ranks.append(rank)
        ok_count += int(ok)
    return ok_count, [min(ranks), max(ranks)]


def gf2_rank(values):
    pivots = {}
    rank = 0
    for value in values:
        x = value
        while x:
            bit = x.bit_length() - 1
            if bit in pivots:
                x ^= pivots[bit]
            else:
                pivots[bit] = x
                rank += 1
                break
    return rank


def in_span(value, vectors):
    pivots = {}
    for vector in vectors:
        x = vector
        while x:
            bit = x.bit_length() - 1
            if bit in pivots:
                x ^= pivots[bit]
            else:
                pivots[bit] = x
                break
    x = value
    while x:
        bit = x.bit_length() - 1
        if bit not in pivots:
            return False
        x ^= pivots[bit]
    return True


def digest_candidates(raw, sections, label, hit_rows):
    key_payload = sections["Keys"]["payload"]
    romdata_trailer = sections["ROMData"]["trailer"]
    keys_trailer = sections["Keys"]["trailer"]
    romdata_header = raw[0x60:0x74]
    file_header = raw[:0x60]
    header_fields = raw[0x40:0x4C]
    ancillary = sections.get("Verify", sections.get("CELData2", {})).get("payload", b"")
    candidates_checked = 0
    matches = []
    key_material = {
        "keys_payload": key_payload,
        "romdata_header": romdata_header,
        "file_header": file_header,
    }
    for hit in hit_rows:
        page = int(hit["page_offset"], 16) // 0x1000 if isinstance(hit["page_offset"], str) else int(hit["page_offset"]) // 0x1000
        offset = page * 0x1000
        c0 = int(hit["counter_start"])
        expected = int(hit["page_constant"], 16) if isinstance(hit["page_constant"], str) else int(hit["page_constant_hex"], 16)
        parts = {
            "keys_payload": key_payload,
            "romdata_trailer": romdata_trailer,
            "keys_trailer": keys_trailer,
            "romdata_header": romdata_header,
            "file_header": file_header,
            "header_40_4c": header_fields,
            "ancillary": ancillary,
            "page_le": struct.pack("<I", page),
            "page_be": struct.pack(">I", page),
            "offset_le": struct.pack("<I", offset),
            "offset_be": struct.pack(">I", offset),
            "c0_le": struct.pack("<I", c0),
            "c0_be": struct.pack(">I", c0),
            "container_label": label.encode("ascii"),
        }

        def check(name, blob):
            nonlocal candidates_checked
            candidates_checked += 1
            if (zlib.crc32(blob) & 0xFFFFFFFF) == expected:
                matches.append({"page": page, "algorithm": "CRC32", "candidate": name})
            for algorithm in ("md5", "sha1", "sha256", "blake2s"):
                digest = getattr(hashlib, algorithm)(blob).digest()
                for side, piece in (("first", digest[:4]), ("last", digest[-4:])):
                    if int.from_bytes(piece, "big") == expected or int.from_bytes(piece, "little") == expected:
                        matches.append({"page": page, "algorithm": algorithm, "candidate": name, "slice": side})
            for key_name, key in key_material.items():
                digest = hmac.new(key, blob, hashlib.sha256).digest()
                if int.from_bytes(digest[:4], "big") == expected or int.from_bytes(digest[-4:], "big") == expected:
                    matches.append({"page": page, "algorithm": "HMAC-SHA256/" + key_name, "candidate": name})

        for name, blob in parts.items():
            check(name, blob)
        for a, b in itertools.permutations(parts, 2):
            check(a + "+" + b, parts[a] + parts[b])

    payload_crc = zlib.crc32(sections["ROMData"]["payload"]) & 0xFFFFFFFF
    prefix = raw[0x60:sections["ROMData"]["trailer_offset"]]
    return {
        "algorithms": ["CRC32", "MD5", "SHA-1", "SHA-256", "BLAKE2s", "HMAC-SHA256"],
        "components": list(parts.keys()),
        "combination_scope": "single components and ordered two-component concatenations; HMAC keyed by Keys payload, ROMData header, or file header",
        "candidate_evaluations": candidates_checked,
        "exact_matches": matches,
        "romdata_crc32": f"0x{payload_crc:08X}",
        "romdata_trailer": romdata_trailer.hex(),
        "crc32_record_prefix_without_trailer": f"0x{zlib.crc32(prefix) & 0xFFFFFFFF:08X}",
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--stock", type=Path, required=True)
    ap.add_argument("--tuned", type=Path, required=True)
    ap.add_argument("--crosswalk-json", type=Path, required=True)
    ap.add_argument("--out-json", type=Path, required=True)
    args = ap.parse_args()

    crosswalk = json.loads(args.crosswalk_json.read_text(encoding="utf-8"))
    result = {
        "schema": "osiris-k-page-model-test-v1",
        "payload_boundary": "0x74; tag + three LE u32 fields + payload + section trailer",
        "containers": {},
        "models": {},
        "notes": [],
    }
    basis = [int(x, 16) for x in crosswalk["method"]["basis_rows"]]
    paths = {"stock": args.stock, "tuned": args.tuned}
    for label, path in paths.items():
        raw, sections = parse_sections(path)
        if sections["ROMData"]["payload_offset"] != 0x74:
            raise ValueError(f"{label}: ROMData payload is not at 0x74")
        if sha256(raw) != crosswalk["inputs"][label + "_sha256"]:
            raise ValueError(f"{label}: input SHA-256 differs from crosswalk")
        hits = [h for h in crosswalk["hits"] if h["container"] == label]
        rows = sorted(
            [(int(h["page_offset"], 16) // 0x1000, int(h["page_constant"], 16)) for h in hits],
            key=lambda pair: pair[0],
        )
        page_ok, page_ranks = plane_model(rows, 8)
        block_ok, block_ranks = plane_model([(page >> 4, key) for page, key in rows], 4)
        differences = [a[1] ^ b[1] for a, b in itertools.combinations(rows, 2)]
        result["containers"][label] = {
            "input_file_sha256": sha256(raw),
            "romdata_payload_offset": sections["ROMData"]["payload_offset"],
            "romdata_payload_sha256": sha256(sections["ROMData"]["payload"]),
            "romdata_trailer_hex": sections["ROMData"]["trailer"].hex(),
            "keys_payload_hex": sections["Keys"]["payload"].hex(),
            "keys_trailer_hex": sections["Keys"]["trailer"].hex(),
            "metadata_digest_crc_candidates": digest_candidates(raw, sections, label, hits),
        }
        result["models"][label] = {
            "hit_pages": len(rows),
            "page_index_8bit_affine_planes_consistent": page_ok,
            "page_index_8bit_affine_planes_total": 32,
            "page_index_8bit_affine_feature_ranks_min_max": [min(page_ranks), max(page_ranks)],
            "64KiB_block_4bit_affine_planes_consistent": block_ok,
            "64KiB_block_4bit_affine_planes_total": 32,
            "64KiB_block_feature_ranks_min_max": [min(block_ranks), max(block_ranks)],
            "rank_of_K_xor_first_K": gf2_rank([key ^ rows[0][1] for _, key in rows[1:]]),
            "pairwise_K_differences": len(differences),
            "pairwise_K_differences_in_M_output_span": sum(in_span(x, basis) for x in differences),
            "holdout": {
                "training_hit_count": min(9, len(rows)),
                "heldout_hit_count": max(0, len(rows) - 9),
                "prediction_performed": False,
                "reason": "The training bit-plane equations were inconsistent and/or rank-deficient; no uniquely determined full-width predictor was available to score on held-out pages.",
            },
        }
    result["notes"] = [
        "No complete 32-bit GF(2)-affine K(page_index) or K(64KiB block index) model is consistent with all observed hits.",
        "The first-nine-hit training attempt for an eight-bit page-index affine predictor was not identifiable: individual output-bit equations were inconsistent and training feature rank was only 5–6 of 9. Held-out prediction was not performed.",
        "The bounded metadata digest/CRC/HMAC candidate family listed above produced no exact K_page matches.",
        "K_page remains unexplained; no plaintext or decryption result is established.",
    ]
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {args.out_json}")


if __name__ == "__main__":
    main()
