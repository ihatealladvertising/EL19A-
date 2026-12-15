#!/usr/bin/env python3
"""Reproduce the Osiris rank-13 page-pattern / MR18 known-padding comparison.

This is read-only. It does not decrypt, modify, or export any ROM image.
The Osiris parser follows the observed record layout:
  tag + three LE u32 fields + payload + trailing section bytes.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import struct
from pathlib import Path
from typing import Dict, List, Tuple

PAGE_BYTES = 0x1000
ROM_BYTES = 0x100000
WORD_BYTES = 4
WORD_COUNT = PAGE_BYTES // WORD_BYTES
COUNTER_BITS = 13
COUNTER_MASK = (1 << COUNTER_BITS) - 1
DELTA = 5
REFERENCE_PAGE = 0x0C2000
REFERENCE_COUNTER = 1944
PREFIX_TRANSITIONS = 128


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_osiris(path: Path) -> Tuple[bytes, Dict[str, object], List[Dict[str, object]]]:
    raw = path.read_bytes()
    magic = b"UpRev Osiris ROM File Ver "
    if not raw.startswith(magic):
        raise ValueError(f"{path}: missing UpRev Osiris banner")

    pos = 0x60
    sections: List[Dict[str, object]] = []
    romdata = None
    while pos + 24 <= len(raw):
        if raw[pos : pos + 10] == b"AITuneDesc":
            tag_raw = raw[pos : pos + 10]
        else:
            tag_raw = raw[pos : pos + 8]
        if not all(32 <= b < 127 for b in tag_raw):
            break

        tag_len = len(tag_raw)
        if pos + tag_len + 12 > len(raw):
            raise ValueError(f"{path}: truncated section header at 0x{pos:X}")
        payload_len, record_len, flags = struct.unpack_from("<III", raw, pos + tag_len)
        payload_offset = pos + tag_len + 12
        payload_end = payload_offset + payload_len
        record_end = pos + record_len
        if (
            record_len < tag_len + 12 + payload_len
            or record_end > len(raw)
            or payload_end > record_end
        ):
            raise ValueError(f"{path}: invalid section bounds at 0x{pos:X}")

        tag = tag_raw.decode("ascii").strip()
        payload = raw[payload_offset:payload_end]
        trailer = raw[payload_end:record_end]
        record = {
            "tag": tag,
            "record_offset": pos,
            "tag_bytes": tag_len,
            "payload_len": payload_len,
            "record_len": record_len,
            "flags": flags,
            "payload_offset": payload_offset,
            "trailer_offset": payload_end,
            "trailer_len": len(trailer),
            "trailer_hex": trailer.hex(),
            "payload_sha256": sha256(payload),
        }
        sections.append(record)
        if tag == "ROMData":
            if romdata is not None:
                raise ValueError(f"{path}: multiple ROMData sections")
            romdata = payload
        pos = record_end

    if romdata is None or len(romdata) != ROM_BYTES:
        raise ValueError(f"{path}: missing 1 MiB ROMData section")
    info = {
        "path": str(path),
        "file_size": len(raw),
        "file_sha256": sha256(raw),
        "romdata_offset": sections[0]["payload_offset"],
        "romdata_size": len(romdata),
        "romdata_sha256": sha256(romdata),
    }
    return romdata, info, sections


def derive_basis(payload: bytes) -> Tuple[List[int], int, int, int]:
    """Solve w[i] = K XOR M((C0 + 5*i) mod 8192) on the reference page."""
    start = REFERENCE_PAGE
    words = struct.unpack(">1024I", payload[start : start + PAGE_BYTES])
    counters = [((REFERENCE_COUNTER + DELTA * i) & COUNTER_MASK) for i in range(WORD_COUNT)]
    x_values = [counters[i] ^ counters[i + 1] for i in range(WORD_COUNT - 1)]
    y_values = [words[i] ^ words[i + 1] for i in range(WORD_COUNT - 1)]

    pivots: Dict[int, Tuple[int, int]] = {}
    consistent = True
    for x, y in zip(x_values, y_values):
        mask, rhs = x, y
        while mask:
            pivot = mask.bit_length() - 1
            if pivot in pivots:
                prior_mask, prior_rhs = pivots[pivot]
                mask ^= prior_mask
                rhs ^= prior_rhs
            else:
                pivots[pivot] = (mask, rhs)
                break
        if mask == 0 and rhs:
            consistent = False
            break
    if not consistent:
        raise ValueError("reference-page GF(2) system is inconsistent")

    rows = [0] * COUNTER_BITS
    for col in sorted(pivots):
        mask, rhs = pivots[col]
        value = rhs
        remaining = mask & ~(1 << col)
        while remaining:
            bit = remaining & -remaining
            idx = bit.bit_length() - 1
            value ^= rows[idx]
            remaining ^= bit
        rows[col] = value

    def apply(value: int) -> int:
        out = 0
        bit = 0
        while value:
            if value & 1:
                out ^= rows[bit]
            value >>= 1
            bit += 1
        return out

    rank = len(pivots)
    key = words[0] ^ apply(counters[0])
    transition_matches = sum(
        1
        for i in range(WORD_COUNT - 1)
        if apply(x_values[i]) == y_values[i]
    )
    word_matches = sum(
        1
        for i in range(WORD_COUNT)
        if (key ^ apply(counters[i])) == words[i]
    )
    if rank != 13 or transition_matches != WORD_COUNT - 1 or word_matches != WORD_COUNT:
        raise ValueError(
            f"reference-page gate failed: rank={rank}, transitions={transition_matches}, words={word_matches}"
        )
    return rows, rank, key, transition_matches


def apply_basis(value: int, basis: List[int]) -> int:
    out = 0
    bit = 0
    while value:
        if value & 1:
            out ^= basis[bit]
        value >>= 1
        bit += 1
    return out


def build_phase_index(basis: List[int]) -> Dict[Tuple[int, ...], List[int]]:
    index: Dict[Tuple[int, ...], List[int]] = {}
    for c0 in range(1 << COUNTER_BITS):
        signature = []
        c = c0
        for _ in range(PREFIX_TRANSITIONS):
            nxt = (c + DELTA) & COUNTER_MASK
            signature.append(apply_basis(c ^ nxt, basis))
            c = nxt
        index.setdefault(tuple(signature), []).append(c0)
    return index


def scan_aligned_pages(payload: bytes, label: str, basis: List[int], phase_index) -> List[Dict[str, object]]:
    words = struct.unpack(f">{ROM_BYTES // 4}I", payload)
    hits: List[Dict[str, object]] = []
    for page_offset in range(0, ROM_BYTES, PAGE_BYTES):
        first = page_offset // WORD_BYTES
        page_words = words[first : first + WORD_COUNT]
        observed_prefix = tuple(
            page_words[i] ^ page_words[i + 1] for i in range(PREFIX_TRANSITIONS)
        )
        candidates = phase_index.get(observed_prefix, ())
        for c0 in candidates:
            key = page_words[0] ^ apply_basis(c0, basis)
            exact = all(
                (page_words[i] ^ key)
                == apply_basis((c0 + DELTA * i) & COUNTER_MASK, basis)
                for i in range(WORD_COUNT)
            )
            if exact and c0 < (1 << (COUNTER_BITS - 1)):
                hits.append(
                    {
                        "container": label,
                        "page_offset": page_offset,
                        "counter_start": c0,
                        "page_constant": key,
                        "word_matches": WORD_COUNT,
                        "transition_matches": WORD_COUNT - 1,
                    }
                )
    return hits


def scan_with_phase_schedule(payload: bytes, label: str, basis: List[int], intercept: int) -> List[Dict[str, object]]:
    words = struct.unpack(f">{ROM_BYTES // 4}I", payload)
    hits: List[Dict[str, object]] = []
    for page_offset in range(0, ROM_BYTES, PAGE_BYTES):
        page_index = page_offset // PAGE_BYTES
        c0 = (intercept + 1024 * page_index) & 0x0FFF
        first = page_offset // WORD_BYTES
        page_words = words[first : first + WORD_COUNT]
        key = page_words[0] ^ apply_basis(c0, basis)
        exact = all(
            (page_words[i] ^ key)
            == apply_basis((c0 + DELTA * i) & COUNTER_MASK, basis)
            for i in range(WORD_COUNT)
        )
        if exact:
            hits.append({
                "container": label,
                "page_offset": page_offset,
                "counter_start": c0,
                "page_constant": key,
                "word_matches": WORD_COUNT,
                "transition_matches": WORD_COUNT - 1,
            })
    return hits


def donor_page_state(path: Path, offset: int) -> Dict[str, object]:
    data = path.read_bytes()
    if len(data) < offset + PAGE_BYTES:
        return {"state": "OUT_OF_RANGE", "size": len(data)}
    page = data[offset : offset + PAGE_BYTES]
    return {
        "state": "ALL_FF" if page == b"\xFF" * PAGE_BYTES else "NON_FF",
        "page_sha256": sha256(page),
        "unique_bytes": len(set(page)),
        "ff_share": page.count(0xFF) / PAGE_BYTES,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--stock", type=Path, required=True)
    ap.add_argument("--tuned", type=Path, required=True)
    ap.add_argument("--el13a", type=Path, required=True)
    ap.add_argument("--8w83b", dest="w8w83b", type=Path, required=True)
    ap.add_argument("--f501", type=Path, required=True)
    ap.add_argument("--out-tsv", type=Path, required=True)
    ap.add_argument("--out-json", type=Path, required=True)
    args = ap.parse_args()

    stock_payload, stock_info, stock_sections = parse_osiris(args.stock)
    tuned_payload, tuned_info, tuned_sections = parse_osiris(args.tuned)
    basis, rank, ref_key, transition_matches = derive_basis(stock_payload)
    phase_index = build_phase_index(basis)

    stock_hits = scan_aligned_pages(stock_payload, "stock", basis, phase_index)
    tuned_hits = scan_aligned_pages(tuned_payload, "tuned", basis, phase_index)
    if not stock_hits or not tuned_hits:
        raise ValueError("expected exact affine pages were not found in both containers")

    stock_intercept = (stock_hits[0]["counter_start"] - 1024 * (stock_hits[0]["page_offset"] // PAGE_BYTES)) & 0x0FFF
    tuned_intercept = (tuned_hits[0]["counter_start"] - 1024 * (tuned_hits[0]["page_offset"] // PAGE_BYTES)) & 0x0FFF
    stock_scheduled = scan_with_phase_schedule(stock_payload, "stock", basis, stock_intercept)
    tuned_scheduled = scan_with_phase_schedule(tuned_payload, "tuned", basis, tuned_intercept)
    def hit_signature(rows):
        return {(x["page_offset"], x["counter_start"], x["page_constant"]) for x in rows}
    if hit_signature(stock_hits) != hit_signature(stock_scheduled):
        raise ValueError("stock: compact page-phase schedule does not reproduce unrestricted hits")
    if hit_signature(tuned_hits) != hit_signature(tuned_scheduled):
        raise ValueError("tuned: compact page-phase schedule does not reproduce unrestricted hits")
    hits = stock_hits + tuned_hits
    donors = {
        "EL13A": args.el13a,
        "8W83B": args.w8w83b,
        "f501": args.f501,
    }

    for hit in hits:
        states = {name: donor_page_state(path, hit["page_offset"]) for name, path in donors.items()}
        hit["donor_states"] = states
        hit["common_all_ff"] = all(v["state"] == "ALL_FF" for v in states.values())
        hit["page_offset_hex"] = f"0x{hit['page_offset']:05X}"
        hit["page_constant_hex"] = f"0x{hit['page_constant']:08X}"

    common_ff_pages = []
    donor_bytes = {name: path.read_bytes() for name, path in donors.items()}
    for offset in range(0, ROM_BYTES, PAGE_BYTES):
        if all(
            len(data) >= offset + PAGE_BYTES
            and data[offset : offset + PAGE_BYTES] == b"\xFF" * PAGE_BYTES
            for data in donor_bytes.values()
        ):
            common_ff_pages.append(offset)

    args.out_tsv.parent.mkdir(parents=True, exist_ok=True)
    with args.out_tsv.open("w", newline="", encoding="utf-8") as f:
        fields = [
            "container", "page_offset", "page_offset_hex", "counter_start",
            "page_constant", "page_constant_hex", "word_matches", "transition_matches",
            "EL13A_state", "8W83B_state", "f501_state", "common_all_ff",
            "EL13A_page_sha256", "8W83B_page_sha256", "f501_page_sha256",
        ]
        writer = csv.DictWriter(f, fieldnames=fields, delimiter="\t")
        writer.writeheader()
        for h in hits:
            writer.writerow({
                "container": h["container"],
                "page_offset": h["page_offset"],
                "page_offset_hex": h["page_offset_hex"],
                "counter_start": h["counter_start"],
                "page_constant": h["page_constant"],
                "page_constant_hex": h["page_constant_hex"],
                "word_matches": h["word_matches"],
                "transition_matches": h["transition_matches"],
                "EL13A_state": h["donor_states"]["EL13A"]["state"],
                "8W83B_state": h["donor_states"]["8W83B"]["state"],
                "f501_state": h["donor_states"]["f501"]["state"],
                "common_all_ff": str(h["common_all_ff"]).lower(),
                "EL13A_page_sha256": h["donor_states"]["EL13A"].get("page_sha256", ""),
                "8W83B_page_sha256": h["donor_states"]["8W83B"].get("page_sha256", ""),
                "f501_page_sha256": h["donor_states"]["f501"].get("page_sha256", ""),
            })

    summary = {
        "schema": "osiris-rank13-known-plaintext-probe-v1",
        "method": {
            "payload_offset": "0x78",
            "payload_size": ROM_BYTES,
            "page_size": PAGE_BYTES,
            "word_order": "big-endian u32",
            "counter_bits": COUNTER_BITS,
            "counter_delta": DELTA,
            "basis_rank": rank,
            "reference_page": f"0x{REFERENCE_PAGE:05X}",
            "reference_counter": REFERENCE_COUNTER,
            "reference_key": f"0x{ref_key:08X}",
            "reference_transitions_exact": transition_matches,
            "reference_words_exact": WORD_COUNT,
            "basis_rows": [f"0x{x:08X}" for x in basis],
            "phase_prefix_transitions": PREFIX_TRANSITIONS,
            "canonical_counter_representative": "0..4095; the c0+4096 representation is equivalent after adjusting K",
            "stock_phase_schedule": f"C0(page)=(0x{stock_intercept:03X} + 1024*page_index) mod 4096",
            "tuned_phase_schedule": f"C0(page)=(0x{tuned_intercept:03X} + 1024*page_index) mod 4096",
            "stock_schedule_exact_hit_count": len(stock_scheduled),
            "tuned_schedule_exact_hit_count": len(tuned_scheduled),
            "phase_schedule_equals_unrestricted_search": True,
        },
        "inputs": {
            "stock": stock_info,
            "tuned": tuned_info,
            "EL13A": {"path": str(args.el13a), "size": len(donor_bytes["EL13A"]), "sha256": sha256(donor_bytes["EL13A"])},
            "8W83B": {"path": str(args.w8w83b), "size": len(donor_bytes["8W83B"]), "sha256": sha256(donor_bytes["8W83B"])},
            "f501": {"path": str(args.f501), "size": len(donor_bytes["f501"]), "sha256": sha256(donor_bytes["f501"])},
        },
        "sections": {"stock": stock_sections, "tuned": tuned_sections},
        "common_all_ff_4k_pages_across_three_full_rom_donors": len(common_ff_pages),
        "common_all_ff_page_offsets": [f"0x{x:05X}" for x in common_ff_pages],
        "stock_affine_pages": len(stock_hits),
        "tuned_affine_pages": len(tuned_hits),
        "all_affine_pages": len(hits),
        "affine_pages_common_all_ff": sum(1 for h in hits if h["common_all_ff"]),
        "stock_affine_pages_common_all_ff": sum(1 for h in stock_hits if h["common_all_ff"]),
        "tuned_affine_pages_common_all_ff": sum(1 for h in tuned_hits if h["common_all_ff"]),
        "hits": hits,
        "limits": [
            "This detects an exact page-local affine pattern, not a full-rank or globally invertible cipher.",
            "A donor 0xFF page at the same offset is a known-padding positional correspondence, not proof of EM43A plaintext.",
            "The affine page constant K is free per page, so it does not independently identify the plaintext byte value.",
            "The 512 KiB EE310 image is not part of the three-donor 1 MiB common-padding comparison.",
        ],
    }
    args.out_json.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "rank": rank,
        "reference_transition_matches": transition_matches,
        "reference_words_exact": WORD_COUNT,
        "stock_affine_pages": len(stock_hits),
        "tuned_affine_pages": len(tuned_hits),
        "all_affine_pages": len(hits),
        "common_ff_affine_pages": summary["affine_pages_common_all_ff"],
        "common_all_ff_donor_pages": len(common_ff_pages),
        "tsv": str(args.out_tsv),
        "json": str(args.out_json),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
