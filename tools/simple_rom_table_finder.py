#!/usr/bin/env python3
"""Super-simple generic ROM table finder driven by the verified XDF/V23 layout catalog.

No ROM disassembly, no donor byte copying, no semantic promotion. Given ANY ROM
binary and the signature catalog derived from the pinned EL19A V23 XML + 19BE2A.xdf
bridge, it reports:

  1. EXACT_PAYLOAD      - byte-identical catalog payload at a target address
  2. AXIS_ANCHORED_NEAR - exact catalog axis vector, with a nearby same-geometry
                          table body whose value domain/pattern is plausible

Every hit carries exact target bytes read from the input ROM, its geometry,
payload SHA-256, match class, score and non-promotion flags.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CATALOG = ROOT / "out/19be2a_bridge/signature_catalog.json"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_cells(rom: bytes, addr: int, bits: int, n: int) -> list[int] | None:
    b = bits // 8
    if addr < 0 or addr + b * n > len(rom):
        return None
    return [int.from_bytes(rom[addr + i * b:addr + (i + 1) * b], "big") for i in range(n)]


def find_all(data: bytes, blob: bytes, lo: int, hi: int) -> list[int]:
    if not blob:
        return []
    out: list[int] = []
    start = lo
    while True:
        idx = data.find(blob, start, hi)
        if idx < 0:
            break
        out.append(idx)
        start = idx + 1
    return out


def pattern_score(a: list[int], b: list[int]) -> float:
    """0..1 similarity of decoded target cells to catalog cells (shape + central tendency)."""
    if len(a) != len(b) or not a:
        return 0.0
    exact = sum(1 for x, y in zip(a, b) if x == y) / len(a)
    if len(set(a)) < 2 or len(set(b)) < 2:
        return round(exact, 4)
    ma, mb = statistics.mean(a), statistics.mean(b)
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    da = sum((x - ma) ** 2 for x in a) ** 0.5
    db = sum((y - mb) ** 2 for y in b) ** 0.5
    corr = max(0.0, num / (da * db)) if da and db else 0.0
    spread = 1 - min(1.0, abs(ma - mb) / max(1.0, max(b) - min(b) + 1))
    return round(0.5 * exact + 0.3 * corr + 0.2 * spread, 4)


def plausible(vals: list[int], sig: dict[str, Any]) -> bool:
    """Reject flat/all-zero/sentinel noise and wild out-of-domain bodies."""
    if not vals:
        return False
    distinct = len(set(vals))
    if distinct == 1:
        return distinct == sig["distinct"] and vals[0] != 0 and vals[0] != 255
    if distinct < 2:
        return False
    lo, hi = sig["min"], sig["max"]
    pad = max(48, (hi - lo) // 2)
    return min(vals) >= max(0, lo - pad) and max(vals) <= min(255 if sig["bits"] == 8 else 65535, hi + pad)


def discover_axes(rom: bytes, lo: int, hi: int, max_report: int = 2000) -> dict[str, Any]:
    """Catalog-independent XDF-axis-domain scan on any ROM (non-promoting leads)."""
    try:
        import numpy as np  # type: ignore
    except ModuleNotFoundError:
        np = None

    # XDF-derived axis equations and their raw integer domains.
    domains = [
        ("X*0.78125 (load %)", 0, 128),
        ("X*50 (rpm)", 4, 200),
        ("X-50 (degC)", 0, 240),
        ("X*12.5 (rpm, u16)", 40, 800),
        ("X*25 (rpm, u16)", 40, 800),
        ("X*102.4 (load/pressure)", 0, 640),
    ]
    found: list[dict[str, Any]] = []
    slice_bytes = rom[lo:hi]
    for bits, dtype in ((8, ">u1"), (16, ">u2")):
        step_bytes = bits // 8
        if np is not None:
            arr = np.frombuffer(slice_bytes, dtype=dtype)
            for length in (8, 16):
                if len(arr) < length:
                    continue
                win = np.lib.stride_tricks.sliding_window_view(arr, length).astype(np.int64)
                dif = np.diff(win, axis=1)
                # Strictly increasing with consistent calibration-axis spacing (no random ramp noise).
                mask = np.all(dif > 0, axis=1) & ((np.max(dif, axis=1) - np.min(dif, axis=1)) <= 1)
                for i in np.flatnonzero(mask):
                    vals = [int(x) for x in win[i]]
                    tags = [name for name, dlo, dhi in domains
                            if dlo <= vals[0] and vals[-1] <= dhi and (bits == 16 or "u16" not in name)]
                    if not tags:
                        continue
                    addr = lo + int(i) * step_bytes
                    found.append({
                        "address": hex(addr), "bits": bits, "length": length,
                        "raw": vals, "axis_domains": tags,
                        "is_target_proof": False, "semantic_equivalence_asserted": False,
                    })
        else:
            if bits == 8:
                seq = list(slice_bytes)
            else:
                usable = len(slice_bytes) - (len(slice_bytes) % 2)
                seq = [int.from_bytes(slice_bytes[i:i + 2], "big") for i in range(0, usable, 2)]
            for length in (8, 16):
                if len(seq) < length:
                    continue
                for i in range(len(seq) - length + 1):
                    vals = seq[i:i + length]
                    diffs = [vals[j + 1] - vals[j] for j in range(length - 1)]
                    if min(diffs) <= 0 or (max(diffs) - min(diffs)) > 1:
                        continue
                    tags = [name for name, dlo, dhi in domains
                            if dlo <= vals[0] and vals[-1] <= dhi and (bits == 16 or "u16" not in name)]
                    if not tags:
                        continue
                    addr = lo + i * step_bytes
                    found.append({
                        "address": hex(addr), "bits": bits, "length": length,
                        "raw": vals, "axis_domains": tags,
                        "is_target_proof": False, "semantic_equivalence_asserted": False,
                    })
    # Collapse shorter windows fully contained inside a longer accepted axis of the same width/step.
    found.sort(key=lambda r: (-r["length"], int(r["address"], 16)))
    kept: list[dict[str, Any]] = []
    for r in found:
        a, b = int(r["address"], 16), int(r["address"], 16) + r["length"] * (r["bits"] // 8)
        step = r["raw"][1] - r["raw"][0]
        if any(k["bits"] == r["bits"] and k["raw"][1] - k["raw"][0] == step
               and int(k["address"], 16) <= a and b <= int(k["address"], 16) + k["length"] * (k["bits"] // 8)
               for k in kept):
            continue
        kept.append(r)
    kept.sort(key=lambda r: int(r["address"], 16))
    return {
        "count": len(kept), "truncated": len(kept) > max_report,
        "candidates": kept[:max_report],
        "note": "strictly increasing, constant-step sequences matching XDF axis-domain bounds; "
                "contained windows collapsed; ambiguous domains preserved",
    }


def find_tables(rom: bytes, catalog: dict[str, Any], lo: int = 0x8000, hi: int | None = None,
                discover_axis_leads: bool = True) -> dict[str, Any]:
    hi = hi if hi is not None else min(len(rom), 0x20000)
    hits: dict[int, dict[str, Any]] = {}
    skipped_small = 0
    skipped_common = 0
    MAX_EXACT_OCCURRENCES = 32
    MAX_AXIS_OCCURRENCES = 16

    for sig in catalog["signatures"]:
        bits, rows, cols = sig["bits"], sig["rows"], sig["cols"]
        n = rows * cols
        b = bits // 8
        size = n * b
        sig_bytes = bytes.fromhex(sig.get("payload_hex", ""))
        ref = sig

        def add(addr: int, cls: str, score: float, why: str, vals: list[int]) -> None:
            raw = b"".join(v.to_bytes(b, "big") for v in vals)
            rec = {
                "address": hex(addr), "end": hex(addr + size),
                "bits": bits, "rows": rows, "cols": cols,
                "payload_sha256": sha256(raw),
                "min": min(vals), "max": max(vals), "distinct": len(set(vals)),
                "match_class": cls, "score": score, "evidence": why,
                "catalog_address": sig["address"],
                "catalog_payload_sha256": sig["payload_sha256"],
                "xdf": sig.get("xdf"),
                "is_target_proof": False,
                "semantic_equivalence_asserted": False,
            }
            prev = hits.get(addr)
            if prev is None or (prev["match_class"] != "EXACT_PAYLOAD" and cls == "EXACT_PAYLOAD") or (
                prev["match_class"] == cls and score > prev["score"]
            ):
                hits[addr] = rec

        if size < 4 or sig["distinct"] < 2:
            skipped_small += 1
            continue  # 1-byte/2-byte or flat constants are not locatable by payload alone
        if sig_bytes and len(sig_bytes) == size:
            exact_hits = find_all(rom, sig_bytes, lo, hi - size + 1)
            if len(exact_hits) > MAX_EXACT_OCCURRENCES:
                skipped_common += 1
            else:
                for addr in exact_hits:
                    vals = read_cells(rom, addr, bits, n)
                    if vals is not None:
                        add(addr, "EXACT_PAYLOAD", 1.0, "byte-identical catalog payload", vals)

        # Axis-anchored near-match: exact axis vector, then bounded body search.
        for ax in sig.get("axes", []):
            abits = ax["bits"]
            ab = abits // 8
            an = ax["length"]
            ax_blob = bytes.fromhex(ax["raw_hex"])
            if an < 8 or len(set(int.from_bytes(ax_blob[i * ab:(i + 1) * ab], "big") for i in range(an))) < 4:
                continue  # non-discriminating axis
            cat_body = int(sig["address"], 16)
            cat_axis = int(ax["address"], 16)
            delta = cat_body - cat_axis
            axis_hits = find_all(rom, ax_blob, lo, hi - an * ab + 1)
            if len(axis_hits) > MAX_AXIS_OCCURRENCES:
                continue  # common axis vector, not discriminating
            ref_vals = [int.from_bytes(sig_bytes[i * b:(i + 1) * b], "big") for i in range(n)] if sig_bytes and len(sig_bytes) == size else None
            for axis_hit in axis_hits:
                base = axis_hit + delta
                for cand in range(max(lo, base - 4), min(hi - size, base + 4) + 1):
                    vals = read_cells(rom, cand, bits, n)
                    if vals is None or not plausible(vals, ref):
                        continue
                    sim = pattern_score(vals, ref_vals) if ref_vals else 0.0
                    if sim < 0.75:
                        continue
                    score = round(0.5 + 0.5 * sim, 4)
                    add(cand, "AXIS_ANCHORED_NEAR", score,
                        f"exact axis vector {ax['address']} ({ax['scaling']}) at {hex(axis_hit)}; "
                        f"same geometry/bits, pattern similarity {sim}", vals)

    ordered = [hits[k] for k in sorted(hits)]
    by_class = Counter(h["match_class"] for h in ordered)
    axes = discover_axes(rom, lo, hi) if discover_axis_leads else None
    return {
        "rom_size": len(rom), "scan_region": [hex(lo), hex(hi)],
        "catalog_signatures": len(catalog["signatures"]),
        "catalog_source_rom_sha256": catalog.get("source_rom_sha256"),
        "catalog_xdf_sha256": catalog.get("xdf_sha256"),
        "hit_count": len(ordered),
        "by_class": dict(by_class),
        "skipped_small_or_flat_signatures": skipped_small,
        "skipped_common_payload_signatures": skipped_common,
        "axis_leads": axes,
        "hits": ordered,
        "non_promotion_policy": "is_target_proof=False; semantic_equivalence_asserted=False; all bytes read from input ROM",
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rom", type=Path, required=True)
    ap.add_argument("--catalog", type=Path, default=DEFAULT_CATALOG)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--lo", type=lambda s: int(s, 16), default=0x8000)
    ap.add_argument("--hi", type=lambda s: int(s, 16))
    ap.add_argument("--no-axis-leads", action="store_true")
    args = ap.parse_args()

    rom = args.rom.read_bytes()
    catalog = json.loads(args.catalog.read_text(encoding="utf-8"))
    result = find_tables(rom, catalog, args.lo, args.hi, not args.no_axis_leads)
    result["rom"] = str(args.rom)
    result["rom_sha256"] = sha256(rom)
    result["catalog"] = str(args.catalog)
    payload = json.dumps(result, indent=1)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_bytes((payload + "\n").replace("\r\n", "\n").encode("utf-8"))
    print(json.dumps({
        "rom": str(args.rom), "rom_sha256": result["rom_sha256"],
        "hit_count": result["hit_count"], "by_class": result["by_class"],
        "axis_lead_count": result["axis_leads"]["count"] if result["axis_leads"] else None,
        "out": str(args.out) if args.out else None,
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
