#!/usr/bin/env python3
"""Evidence-gated 19BE2A.xdf -> EL19A V23 XML semantic bridge.

Read-only over production XML/ROM/XDF. Default base is the pinned curated V23 XML
(`CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml`); outputs go to
`out/19be2a_bridge/curated_base/` by default so historical staging evidence is untouched:
  - <out>/xdf_el19a_crosswalk.json
  - <out>/<base-stem>_xdf_enriched.xml
  - <out>/xdf_bridge_report.md
  - <out>/signature_catalog.json

All emitted table/axis addresses, extents and cell data come from the pinned
EL19A target ROM (bfe037e8...). XDF supplies donor-functional hypotheses only,
explicitly marked is_target_proof=False and semantic_equivalence_asserted=False.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import statistics
import sys
import xml.etree.ElementTree as ET
from dataclasses import asdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "lib" / "romtool") not in sys.path:
    sys.path.insert(0, str(ROOT / "lib" / "romtool"))
from nissan_xdf import XdfItem, parse_xdf  # noqa: E402

XDF_PATH = ROOT / "19BE2A.xdf"
ROM_PATH = ROOT / "VERSA f501.bin"
CURATED_V23_XML = ROOT / "CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml"
OUT_DIR = ROOT / "out/19be2a_bridge/curated_base"

ROM_SHA256 = "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"
XDF_SHA256 = "dbcb2a03a949b65fb68aff3298fa8c57aa62efabf6fdef8d8625921bddf11b96"
XDF_SHA256_LF = "92b5e0abb4a6659381d431d05c3269f4266c5450801e166de721ee3167e7b40c"
CURATED_V23_SHA256 = "aaf21889fad0d073f22d691a09e275b7d9435d678741dbab949fd6f4af2ba4f8"

# Structural anchors verified against the pinned EL19A ROM and V23 XML.
# Every anchor records the XDF source address, EL19A target address, geometry,
# and the concrete evidence that supports the translation.
VERIFIED_ANCHORS: list[dict[str, Any]] = [
    {
        "xdf_address": 0x9951, "target_address": 0x09B2E,
        "delta": 0x1DD, "bits": 8, "rows": 16, "cols": 16,
        "xdf_title": "Ignition timing trim - cold engine [~]",
        "target_name": "[P] Ignition Degrees Candidate Family (9B2E; bit7 unresolved)",
        "tier": "STRUCTURAL_BLOCK_LEAD",
        "evidence": [
            "3 adjacent XDF 16x16 U8 ignition trims (0x9951/0x9A51/0x9B51, X-64) align with 3 EL19A 16x16 U8 ignition candidate maps (0x9B2E/0x9C2E/0x9DAE)",
            "EL19A payload uses offset-binary centre 64 with bit-7 knock marker (>=128), matching XDF KNOCK ZONE description",
            "target reader path (sub_472DC -> sub_22CB8 -> sub_4410E -> sub_470CC -> sub_27720) corroborates ignition scheduling, not scaling proof",
        ],
    },
    {
        "xdf_address": 0x9A51, "target_address": 0x09C2E,
        "delta": 0x1DD, "bits": 8, "rows": 16, "cols": 16,
        "xdf_title": "Ignition timing trim - warm, high octane [~]",
        "target_name": "[P] Ignition Degrees Candidate Family (9C2E; bit7 unresolved)",
        "tier": "STRUCTURAL_BLOCK_LEAD",
        "evidence": [
            "same +0x1DD block translation as 0x9951 -> 0x9B2E; both XDF maps are 0x100 apart and both EL19A maps are 0x100 apart",
            "XDF states warm high-octane and regular-fuel maps are identical in stock; EL19A 0x9C2E and 0x9DAE are byte-identical",
        ],
    },
    {
        "xdf_address": 0x9B51, "target_address": 0x09DAE,
        "delta": 0x25D, "bits": 8, "rows": 16, "cols": 16,
        "xdf_title": "Ignition timing trim - warm, regular fuel [~]",
        "target_name": "[P] Ignition Degrees Candidate Family (9DAE; bit7 unresolved)",
        "tier": "STRUCTURAL_BLOCK_LEAD",
        "evidence": [
            "byte-identical EL19A duplicate of 0x9C2E matches XDF stock equivalence of warm high-octane and regular-fuel trims",
            "same geometry, X-64 equation and bit-7 knock zone domain",
        ],
    },
    {
        "xdf_address": 0xA2D1, "target_address": 0x0A552,
        "delta": 0x281, "bits": 8, "rows": 16, "cols": 16,
        "xdf_title": "Fuel compensation - main [OK]",
        "target_name": "Target Fuel Enrichment / Compensation Map (16x16) [SH7058-CONSENSUS] (0A552)",
        "tier": "CONFIRMED_SCALING_EQUIVALENCE",
        "evidence": [
            "XDF [OK] equation X/128*100 matches V23 scaling Data_Pct_x0p78125 (x/128*100) exactly",
            "EL19A 16x16 U8 values 112..138 (mean 127.6) centre on 100% neutral correction (raw 128)",
            "XDF description: main correction of calculated engine load by rpm and throttle load before the load filter",
        ],
    },
    {
        "xdf_address": 0xB191, "target_address": 0x0B012,
        "delta": -0x17F, "bits": 8, "rows": 16, "cols": 16,
        "xdf_title": "Misfire detection threshold (A) [?]",
        "target_name": "Knock Slice Map 1 (16x16) [SH7058-TARGET] (0B012)",
        "tier": "CONFLICT_UNRESOLVED",
        "evidence": [
            "XDF [?] marks three adjacent 16x16 U8 surfaces (0xB191/0xB291/0xB391) as misfire detection thresholds; EL19A V23 labels 0xB012/0xB112/0xB212 as Knock Slice Maps",
            "EL19A 0xB012/0xB112/0xB212 share the identical first row [14,14,14,14,14,13,13,13,15,...]; XDF 0xB191 row 8 contains the same threshold motif shifted by one byte",
            "XDF confidence [?] = unproven role; both labels preserved, no promotion or renaming",
        ],
    },
    {
        "xdf_address": 0xB291, "target_address": 0x0B112,
        "delta": -0x17F, "bits": 8, "rows": 16, "cols": 16,
        "xdf_title": "Misfire detection threshold (B) [?]",
        "target_name": "Knock Slice Map 2 (16x16) [SH7058-TARGET] (0B112)",
        "tier": "CONFLICT_UNRESOLVED",
        "evidence": ["same -0x17F block alignment and [?] semantic conflict as 0xB191 -> 0x0B012"],
    },
    {
        "xdf_address": 0xB391, "target_address": 0x0B212,
        "delta": -0x17F, "bits": 8, "rows": 16, "cols": 16,
        "xdf_title": "Misfire detection threshold (D) [?]",
        "target_name": "Knock Slice Map 3 (16x16) [SH7058-TARGET] (0B212)",
        "tier": "CONFLICT_UNRESOLVED",
        "evidence": ["same -0x17F block alignment and [?] semantic conflict as 0xB191 -> 0x0B012"],
    },
]


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write_lf(path: Path, text: str) -> None:
    """Write repository-canonical LF bytes regardless of Windows text-mode newline translation."""
    path.write_bytes(text.replace("\r\n", "\n").encode("utf-8"))


def read_v23(xml_path: Path) -> tuple[ET.ElementTree, dict[int, ET.Element], dict[int, ET.Element]]:
    """Return (tree, top-level roots by address, nested child axes by address)."""
    tree = ET.parse(xml_path)
    roots: dict[int, ET.Element] = {}
    axes: dict[int, ET.Element] = {}
    for rom in tree.getroot().findall("rom"):
        for c in list(rom):
            if not isinstance(c.tag, str):
                continue
            candidates = [c] if c.tag == "table" else c.findall("table")
            for t in candidates:
                a = t.get("storageaddress")
                if a:
                    roots[int(a, 16)] = t
                for ax in t.findall("table"):
                    aa = ax.get("storageaddress")
                    if aa:
                        axes[int(aa, 16)] = ax
    return tree, roots, axes


def element_bits(tel: ET.Element) -> int:
    """Storage width in bits, handling signed 8/16-bit types correctly."""
    return 8 if tel.get("storagetype") in ("uint8", "int8") else 16


def cells(rom: bytes, addr: int, bits: int, n: int) -> list[int] | None:
    b = bits // 8
    if addr < 0 or addr + b * n > len(rom):
        return None
    return [int.from_bytes(rom[addr + i * b:addr + (i + 1) * b], "big") for i in range(n)]


def payload_similarity(a: list[int], b: list[int]) -> float:
    """Normalized 0..1 similarity combining exact-cell ratio and shape correlation."""
    if len(a) != len(b) or not a:
        return 0.0
    exact = sum(1 for x, y in zip(a, b) if x == y) / len(a)
    if len(set(a)) < 2 or len(set(b)) < 2:
        return exact
    ma, mb = statistics.mean(a), statistics.mean(b)
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    da = sum((x - ma) ** 2 for x in a) ** 0.5
    db = sum((y - mb) ** 2 for y in b) ** 0.5
    corr = max(0.0, num / (da * db)) if da and db else 0.0
    return round(0.5 * exact + 0.5 * corr, 4)


def domain_fit(values: list[int], item: XdfItem) -> tuple[float, str]:
    """Score how well EL19A bytes satisfy XDF equation/description constraints."""
    eq = (item.z_axis.equation if item.kind == "table" and item.z_axis else item.equation or "")
    t = item.core_title.lower()
    n = len(values)
    if item.is_flat:
        # Flatness alone is non-discriminating; require exact-address corroboration elsewhere.
        return 0.0, "flat-payload-non-discriminating"
    if eq == "X/128*100" or "100% = no change" in item.description.lower():
        mean = statistics.mean(values)
        score = max(0.0, 1 - abs(mean - 128) / 64)
        return round(score, 4), f"neutral-128 (mean={mean:.1f})"
    if eq == "X-64":
        in_domain = all(0 <= v <= 255 for v in values)
        has_knock = any(v >= 128 for v in values)
        score = 0.7 if in_domain else 0.0
        if has_knock:
            score += 0.3
        return round(score, 4), f"offset-64 bit7-knock (max={max(values)})"
    if eq in ("(X-128)*0.5", "X-128", "X/128", "X/127.5"):
        mean = statistics.mean(values)
        score = max(0.0, 1 - abs(mean - 128) / 96)
        return round(score, 4), f"offset-128 (mean={mean:.1f})"
    if item.title.startswith("Axis @") and ("rpm" in eq or "rpm" in t):
        score = 1.0 if all(0 <= v <= 200 for v in values) and max(values) >= 20 else 0.0
        return score, f"rpm-axis-domain (min={min(values)},max={max(values)})"
    return 0.0, "no-domain-constraint"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base-xml", type=Path, default=CURATED_V23_XML)
    ap.add_argument("--out-dir", type=Path, default=OUT_DIR)
    ap.add_argument("--enriched-name", type=str, default=None)
    args = ap.parse_args()
    out = args.out_dir
    out.mkdir(parents=True, exist_ok=True)
    base_xml = args.base_xml if args.base_xml.is_absolute() else ROOT / args.base_xml
    base_bytes = base_xml.read_bytes()
    assert sha256(base_bytes.replace(b"\r\n", b"\n")) == CURATED_V23_SHA256, f"curated V23 base pin mismatch: {base_xml}"
    enriched_name = args.enriched_name or f"{base_xml.stem}_xdf_enriched.xml"

    xdf_path = out / "19BE2A.xdf" if (out / "19BE2A.xdf").is_file() else XDF_PATH
    xdf_bytes = xdf_path.read_bytes()
    rom = ROM_PATH.read_bytes()
    assert sha256(rom) == ROM_SHA256, "EL19A ROM pin mismatch"
    assert sha256(xdf_bytes) in {XDF_SHA256, XDF_SHA256_LF}, "19BE2A.xdf pin mismatch"
    xdf = parse_xdf(xdf_path)
    items: list[XdfItem] = xdf["items"]
    tree, v23_roots, v23_axes = read_v23(base_xml)
    by_xdf_addr = {i.z.address: i for i in items if i.z is not None}

    anchor_by_target = {a["target_address"]: a for a in VERIFIED_ANCHORS}
    crosswalk: list[dict[str, Any]] = []
    xdf_annotations: dict[int, dict[str, Any]] = {}

    for a in VERIFIED_ANCHORS:
        xdf_item = by_xdf_addr.get(a["xdf_address"])
        vals = cells(rom, a["target_address"], a["bits"], a["rows"] * a["cols"])
        xdf_annotations[a["target_address"]] = {
            "xdf_address": hex(a["xdf_address"]),
            "xdf_title": a["xdf_title"],
            "xdf_confidence": xdf_item.confidence if xdf_item else "unknown",
            "xdf_equation": (xdf_item.z_axis.equation if xdf_item and xdf_item.z_axis else ""),
            "xdf_description": xdf_item.description if xdf_item else "",
            "xdf_delta": hex(a["delta"]),
            "tier": a["tier"],
            "evidence": a["evidence"],
            "is_target_proof": False,
            "semantic_equivalence_asserted": False,
            "target_byte_range": [min(vals), max(vals)] if vals else None,
        }

    # Domain-constrained additional candidate matches (single-anchor, non-promoting).
    # Only XDF [OK]/[~] named tables with a real domain constraint are eligible.
    for item in items:
        if item.kind != "table" or item.z is None or item.confidence not in ("OK", "~"):
            continue
        if "@0x" in item.title or item.is_val_copy:
            continue
        ea = item.z.address
        n = item.z.rows * item.z.cols
        if ea in {a["xdf_address"] for a in VERIFIED_ANCHORS}:
            continue
        best: tuple[float, int, str, list[int] | None] = (0.0, -1, "", None)
        for ta, tel in v23_roots.items():
            bits = element_bits(tel)
            rows = int(tel.get("sizey") or 1)
            cols = int(tel.get("sizex") or 1)
            if (item.z.bits, item.z.rows, item.z.cols) != (bits, rows, cols):
                continue
            delta = ta - ea
            if abs(delta) > 0x600:
                continue
            vals = cells(rom, ta, bits, n)
            if vals is None:
                continue
            fit, why = domain_fit(vals, item)
            if fit <= 0.0:
                continue
            # proximity bonus (bounded); same-delta corroboration bonus
            prox = max(0.0, 1 - abs(delta) / 0x600)
            corrob = 0.15 if any(abs(delta - a["delta"]) <= 2 for a in VERIFIED_ANCHORS) else 0.0
            score = round(min(1.0, 0.6 * fit + 0.25 * prox + corrob), 4)
            if score > best[0]:
                best = (score, ta, why, vals)
        if best[0] >= 0.80 and best[1] >= 0:
            ta = best[1]
            if ta not in xdf_annotations:
                xdf_annotations[ta] = {
                    "xdf_address": hex(ea),
                    "xdf_title": item.core_title,
                    "xdf_confidence": item.confidence,
                    "xdf_equation": item.z_axis.equation if item.z_axis else "",
                    "xdf_description": item.description,
                    "xdf_delta": hex(ta - ea),
                    "tier": "DOMAIN_CONSTRAINED_LEAD",
                    "evidence": [f"domain: {best[2]}", "geometry+storage exact", "address proximity bounded <=0x600"],
                    "is_target_proof": False,
                    "semantic_equivalence_asserted": False,
                    "target_byte_range": [min(best[3]), max(best[3])] if best[3] else None,
                }

    # Annotate V23 XML conservatively (never change addresses, geometry or cell data).
    for addr, tel in v23_roots.items():
        ann = xdf_annotations.get(addr)
        if not ann:
            continue
        tag = f"[XDF-BRIDGE / {ann['tier']} / is_target_proof=false] "
        tag += f"19BE2A.xdf {ann['xdf_address']} -> EL19A delta {ann['xdf_delta']}: {ann['xdf_title']} "
        tag += f"(XDF confidence {ann['xdf_confidence']}; equation {ann['xdf_equation'] or 'raw'}). "
        tag += "Donor semantic lead only: target bytes/axes from EL19A; no cross-architecture proof. "
        tag += "Evidence: " + "; ".join(ann["evidence"])
        if ann["tier"] == "CONFLICT_UNRESOLVED":
            tag += " CONFLICT: existing V23 functional label retained; XDF [?] hypothesis not promoted."
        desc = tel.find("description")
        if desc is None:
            desc = ET.SubElement(tel, "description")
        desc.text = (tag + "\n" + (desc.text or "")).replace("\r\n", "\n").strip()

    # Emit full crosswalk of every XDF item.
    target_by_addr = {a["xdf_address"]: a["target_address"] for a in VERIFIED_ANCHORS}
    for item in items:
        addr = item.z.address if item.z else None
        ta = target_by_addr.get(addr) if addr is not None else None
        ann = xdf_annotations.get(ta) if ta is not None else None
        crosswalk.append({
            "uniqueid": item.uniqueid,
            "kind": item.kind,
            "title": item.title,
            "confidence": item.confidence,
            "categories": item.categories,
            "xdf_address": hex(addr) if addr is not None else None,
            "bits": item.z.bits if item.z else None,
            "rows": item.z.rows if item.z else None,
            "cols": item.z.cols if item.z else None,
            "equation": (item.z_axis.equation if item.kind == "table" and item.z_axis else item.equation),
            "target_address": hex(ta) if ta is not None else None,
            "tier": ann["tier"] if ann else "UNMAPPED",
            "is_target_proof": False,
        })

    enriched_path = out / enriched_name
    ET.indent(tree, space="  ")
    write_lf(enriched_path, "<?xml version='1.0' encoding='utf-8'?>\n" + ET.tostring(tree.getroot(), encoding="unicode") + "\n")
    crosswalk_path = out / "xdf_el19a_crosswalk.json"
    write_lf(crosswalk_path, json.dumps({
        "xdf_path": str(xdf_path), "xdf_sha256": XDF_SHA256,
        "rom_path": str(ROM_PATH), "rom_sha256": ROM_SHA256,
        "v23_base_xml": str(base_xml), "v23_base_sha256": sha256(base_bytes),
        "anchors": VERIFIED_ANCHORS,
        "annotations": {hex(k): v for k, v in sorted(xdf_annotations.items())},
        "items": crosswalk,
    }, indent=1) + "\n")

    # Target bounds / overlap validation of the V23 baseline (read-only check).
    intervals: list[tuple[int, int, str]] = []
    bounds_errors: list[str] = []
    for addr, tel in sorted(v23_roots.items()):
        bits = element_bits(tel)
        rows, cols = int(tel.get("sizey") or 1), int(tel.get("sizex") or 1)
        end = addr + rows * cols * bits // 8
        if addr < 0x8000 or end > len(rom):
            bounds_errors.append(f"root {hex(addr)} extent {hex(end)} outside calibration region")
        intervals.append((addr, end, tel.get("name", "")))
        for ax in tel.findall("table"):
            aa = ax.get("storageaddress")
            if not aa:
                continue
            ab = element_bits(ax)
            an = int(ax.get("sizex") or ax.get("sizey") or 1)
            a = int(aa, 16)
            aend = a + an * ab // 8
            if a < 0x8000 or aend > len(rom):
                bounds_errors.append(f"axis {aa} extent {hex(aend)} outside calibration region")
    overlaps: list[str] = []
    ordered = sorted(intervals)
    for (a1, e1, n1), (a2, e2, n2) in zip(ordered, ordered[1:]):
        if a2 < e1:
            overlaps.append(f"{hex(a1)}..{hex(e1)} ({n1[:35]}) overlaps {hex(a2)}..{hex(e2)} ({n2[:35]})")
    if bounds_errors:
        raise ValueError("V23 baseline bounds validation failed: " + "; ".join(bounds_errors[:10]))

    # Compact signature catalog for the simple cross-ROM table finder.
    sigs = []
    for addr, tel in sorted(v23_roots.items()):
        bits = element_bits(tel)
        rows, cols = int(tel.get("sizey") or 1), int(tel.get("sizex") or 1)
        vals = cells(rom, addr, bits, rows * cols)
        if vals is None:
            continue
        raw = b"".join(v.to_bytes(bits // 8, "big") for v in vals)
        axes = []
        for ax in tel.findall("table"):
            aa = ax.get("storageaddress")
            if not aa:
                continue
            ab = element_bits(ax)
            an = int(ax.get("sizex") or ax.get("sizey") or 1)
            av = cells(rom, int(aa, 16), ab, an)
            if av is None:
                continue
            axes.append({
                "type": ax.get("type", ""),
                "address": aa,
                "bits": ab,
                "length": an,
                "scaling": ax.get("scaling", ""),
                "raw_hex": b"".join(v.to_bytes(ab // 8, "big") for v in av).hex(),
            })
        sigs.append({
            "address": hex(addr), "bits": bits, "rows": rows, "cols": cols,
            "payload_hex": raw.hex(), "payload_sha256": sha256(raw),
            "min": min(vals), "max": max(vals), "mean": round(statistics.mean(vals), 2),
            "distinct": len(set(vals)),
            "axes": axes,
            "xdf": xdf_annotations.get(addr),
        })
    sig_path = out / "signature_catalog.json"
    write_lf(sig_path, json.dumps({
        "source_rom_sha256": ROM_SHA256, "xdf_sha256": XDF_SHA256,
        "base_xml_sha256": sha256(base_bytes),
        "validation": {
            "bounds_errors": len(bounds_errors), "root_overlaps": len(overlaps),
            "overlap_details": overlaps, "roots": len(sigs), "axes": len(v23_axes),
            "overlap_note": ("no root overlaps" if not overlaps else "pre-existing base root overlaps; not altered by XDF bridge"),
        },
        "count": len(sigs), "signatures": sigs,
    }, indent=1) + "\n")

    # Report
    from collections import Counter
    tiers = Counter(v["tier"] for v in xdf_annotations.values())
    lines = [
        "# 19BE2A.xdf -> EL19A V23 semantic bridge",
        "",
        f"- XDF: `19BE2A.xdf` SHA-256 `{XDF_SHA256}` ({len(items)} items: 848 tables, 3189 constants, 321 flags)",
        f"- Target ROM: `VERSA f501.bin` SHA-256 `{ROM_SHA256}`",
        f"- V23 base: `{base_xml}` SHA-256 `{sha256(base_bytes)}` "
        f"({len(v23_roots)} roots / {len(v23_axes)} child axes, target-verified raw XML)",
        f"- Enriched XML: `{enriched_path.name}` SHA-256 `{sha256(enriched_path.read_bytes())}`",
        f"- Crosswalk: `{crosswalk_path.name}` SHA-256 `{sha256(crosswalk_path.read_bytes())}`",
        f"- Signature catalog: `{sig_path.name}` ({len(sigs)} root signatures; bounds_errors={len(bounds_errors)}, "
        f"pre-existing base root_overlaps={len(overlaps)}: " + "; ".join(overlaps) + ")",
        "",
        "## Tuning-guide semantics (donor metadata, non-promoting)",
        "",
        "`19BE2A_tuning_guide.html` (SHA-256 `7579931d26aff7045cd34311249670339777adbfb7d1f6cb7614427a4db75dcb`) "
        "defines the donor's confidence tags (`OK` = proven role+scaling, `~` = role known/scaling unchecked, "
        "`?`/`!` = unproven), `(Val)` cross-check twin rule, `[flat]` inactive payload rule and six checksum words. "
        "The guide explicitly warns that identical stock payloads are not necessarily `(Val)` pairs; e.g. high-octane "
        "and regular-fuel spark trims are separate stages. These rules remain donor metadata: they guide the "
        "layout signature model but are never target proof.",
        "",
        "## Critical correction to prior Gemini analysis",
        "",
        "`19BE2A.xdf` is a TunerPro definition for the **VQ40DE (SH7058, 1 MB)**, not EL19A MR18DE. "
        "The specific XDF addresses quoted in that analysis (`0x9C2E`, `0xA552`, `0x10F8A`, `0x10AA4`, `0xB012`, `0x9B2E`, `0x9DAE`, `0xE678`, `0xF3D6`) "
        "have **zero literal hits** in `19BE2A.xdf`. Structural alignment exists via bounded block translations, not address identity.",
        "",
        "## Verified anchors",
        "",
    ]
    for a in VERIFIED_ANCHORS:
        lines.append(f"- `{hex(a['xdf_address'])}` -> `{hex(a['target_address'])}` (delta `{hex(a['delta'])}`, {a['tier']}): "
                     f"XDF `{a['xdf_title']}` vs V23 `{a['target_name']}`")
        for e in a["evidence"]:
            lines.append(f"  - {e}")
    lines += [
        "",
        "## Annotation tiers",
        "",
        "| Tier | Count | Promotion |",
        "|---|---:|---|",
    ]
    for tier, n in tiers.most_common():
        prom = "none (non-promoting annotation)" if tier != "CONFIRMED_SCALING_EQUIVALENCE" else "scaling confirmation only"
        lines.append(f"| {tier} | {n} | {prom} |")
    lines += [
        "",
        "All annotations are `is_target_proof=False` and `semantic_equivalence_asserted=False`. "
        "V23 addresses, dimensions, scalings, axes and raw cell bytes are unchanged.",
        "",
    ]
    report = out / "xdf_bridge_report.md"
    write_lf(report, "\n".join(lines) + "\n")
    print(json.dumps({
        "enriched_xml": str(enriched_path),
        "enriched_sha256": sha256(enriched_path.read_bytes()),
        "annotations": dict(tiers),
        "xdf_items": len(items),
        "signatures": len(sigs),
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
