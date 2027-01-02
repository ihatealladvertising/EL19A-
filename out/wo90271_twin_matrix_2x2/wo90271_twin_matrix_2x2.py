#!/usr/bin/env python
"""WO90271 2x2 twin-matrix structural reconstruction (READ_ONLY / RECORD_ONLY).

Correction pass 2. Byte-pattern classes are structural signatures only. No physical
or work-order class label is assigned. The matrix reports a six-pair equality truth
table for all 109 roots (108 eligible + the 0x0AFF2 control) and 99 axes, splits the
residuals by exact equality pattern, and reconciles the 108 / 99 / 14-plus-control
populations against the earlier 114-row artifact.

No ROM, LST, A2L, XML, calibration, work order or tool source is modified.
Nothing is written outside --out-dir.

Usage:
    python wo90271_twin_matrix_2x2.py --repo-root . --out-dir .
Runtime: about 25 seconds.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import zipfile
from collections import Counter
from pathlib import Path

V22_XML = "CALIBRATIONS/EL19A_SH7058_tunable_v22.xml"
V22_JSON = "CALIBRATIONS/EL19A_SH7058_tunable_v22_reader_source.json"
DAT_ZIP = "EVIDENCE/side project/dat.zip"
IMAGES = [
    # image_id, role, source rel path, zip-member or None
    ("EL19A", "MR18_MT", "VERSA f501.bin", None),
    ("EL13A", "MR18_CVT", "EVIDENCE/23710-EL13A-08-C11-MR18DE-CVT.bin", None),
    ("BB13D", "MR20_MT", DAT_ZIP, "23710BB13D.dat"),
    ("9AH3E", "MR20_CVT", DAT_ZIP, "237109AH3E.dat"),
]
PAIRS = [
    ("EL19A_EL13A", "EL19A", "EL13A"),
    ("BB13D_9AH3E", "BB13D", "9AH3E"),
    ("EL19A_BB13D", "EL19A", "BB13D"),
    ("EL19A_9AH3E", "EL19A", "9AH3E"),
    ("EL13A_BB13D", "EL13A", "BB13D"),
    ("EL13A_9AH3E", "EL13A", "9AH3E"),
]
CORE_CELLS = [
    ("C1_MR18_WITHIN_ENGINE", "EL19A", "EL13A",
     "MR18 MT versus MR18 CVT at the same address"),
    ("C2_MR20_WITHIN_ENGINE", "BB13D", "9AH3E",
     "MR20 MT versus MR20 CVT at the same address"),
    ("C3_MT_CROSS_ENGINE", "EL19A", "BB13D",
     "MR18 MT versus MR20 MT at the same address"),
    ("C4_CVT_CROSS_ENGINE", "EL13A", "9AH3E",
     "MR18 CVT versus MR20 CVT at the same address"),
    ("X1_MR18_MT_MR20_CVT", "EL19A", "9AH3E",
     "MR18 MT versus MR20 CVT (swap check)"),
    ("X2_MR18_CVT_MR20_MT", "EL13A", "BB13D",
     "MR18 CVT versus MR20 MT (swap check)"),
]
WIDTHS = {"uint8": 1, "int8": 1, "uint16": 2, "int16": 2, "uint32": 4, "int32": 4}
CONTROL_TABLE = 0x0AFF2
# All 15 equality partitions of four images. A=EL19A, B=EL13A, C=BB13D, D=9AH3E.
SIGNATURES = [
    ("ABCD", "ALL_FOUR_EQUAL"),
    ("AB|CD", "WITHIN_ENGINE_PAIRS_EQUAL_CROSS_ENGINE_DIFFERENT"),
    ("AC|BD", "CROSS_ENGINE_EQUAL_WITHIN_ENGINE_DIFFERENT"),
    ("AD|BC", "SWAPPED_CROSS_ENGINE_EQUAL"),
    ("ABC|D", "EL19A_EL13A_BB13D_EQUAL_9AH3E_DIFFERS"),
    ("ABD|C", "EL19A_EL13A_9AH3E_EQUAL_BB13D_DIFFERS"),
    ("ACD|B", "EL19A_BB13D_9AH3E_EQUAL_EL13A_DIFFERS"),
    ("A|BCD", "EL13A_BB13D_9AH3E_EQUAL_EL19A_DIFFERS"),
    ("AB|C|D", "EL19A_EQUAL_EL13A_ONLY"),
    ("AC|B|D", "EL19A_EQUAL_BB13D_ONLY"),
    ("AD|B|C", "EL19A_EQUAL_9AH3E_ONLY"),
    ("A|BC|D", "EL13A_EQUAL_BB13D_ONLY"),
    ("A|BD|C", "EL13A_EQUAL_9AH3E_ONLY"),
    ("A|B|CD", "BB13D_EQUAL_9AH3E_ONLY"),
    ("A|B|C|D", "ALL_FOUR_DIFFERENT"),
]
SIGNATURE_ID = {sig: f"SIG_{i:02d}" for i, (sig, _name) in enumerate(SIGNATURES, start=1)}
SIGNATURE_NAME = dict(SIGNATURES)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256(path.read_bytes())


def extent_of(el) -> int:
    return WIDTHS.get(el.get("storagetype"), 1) * int(el.get("sizex") or 1) * int(el.get("sizey") or 1)


def is_raw(el) -> bool:
    scaling = el.get("scaling") or ""
    return "Raw" in scaling or scaling == "Axis_Raw"


def runs_between(a: bytes, b: bytes) -> list[tuple[int, int]]:
    out = []
    limit = min(len(a), len(b))
    start = None
    for i in range(limit):
        if a[i] != b[i]:
            if start is None:
                start = i
        elif start is not None:
            out.append((start, i))
            start = None
    if start is not None:
        out.append((start, limit))
    return out


def find_all(image: bytes, payload: bytes, limit: int = 1_000_000) -> list[int]:
    out, start = [], 0
    while len(out) < limit:
        pos = image.find(payload, start)
        if pos < 0:
            break
        out.append(pos)
        start = pos + 1
    return out


def longest_prefix(image: bytes, payload: bytes) -> int:
    """Longest prefix of payload found anywhere in the image (8-byte anchor)."""
    best = 0
    idx = image.find(payload[:8])
    while idx >= 0 and best < len(payload):
        n = 8
        while n < len(payload) and image[idx + n:idx + n + 1] == payload[n:n + 1]:
            n += 1
        best = max(best, n)
        idx = image.find(payload[:8], idx + 1)
    return best


def partition_signature(segs: dict[str, bytes]) -> tuple[str, int, int]:
    """Return (signature, group_count, present_count) for a same-address equality check."""
    groups: list[tuple[bytes, list[str]]] = []
    present = 0
    for image_id, letter in (("EL19A", "A"), ("EL13A", "B"), ("BB13D", "C"), ("9AH3E", "D")):
        seg = segs[image_id]
        if not seg:
            continue
        present += 1
        for group in groups:
            if group[0] == seg:
                group[1].append(letter)
                break
        else:
            groups.append((seg, [letter]))
    sig = "|".join("".join(sorted(letters)) for _data, letters in groups)
    return sig, len(groups), present


def load_images(repo: Path):
    sys.path.insert(0, str(repo / "tools"))
    from sh705x_rom_loader import (  # noqa: E402
        load_any_rom, load_dat_bytes, parse_nissan_metadata)

    images, manifest = {}, []
    for image_id, role, rel, member in IMAGES:
        path = repo / rel
        container = sha256_file(path)
        if rel == DAT_ZIP:
            with zipfile.ZipFile(path) as zf:
                raw = zf.read(member)
            data = load_dat_bytes(raw)
            first = next((i for i, b in enumerate(data) if b != 0xFF), 0)
            application_only = True
        else:
            data = load_any_rom(path)
            first = next((i for i, b in enumerate(data) if b != 0xFF), 0)
            application_only = False
        meta = parse_nissan_metadata(data)
        last = max(i for i, b in enumerate(data) if b != 0xFF) + 1
        images[image_id] = data
        manifest.append({
            "image_id": image_id, "matrix_role": role,
            "original_filename": member or Path(rel).name, "source_path": rel,
            "container_sha256": container, "container_bytes": path.stat().st_size,
            "decoded_sha256": sha256(data), "decoded_bytes": len(data),
            "first_non_ff_offset": f"0x{first:05X}", "last_non_ff_end": f"0x{last:05X}",
            "raw_fid": meta.get("fid") or "", "cpu_tag": meta.get("fid_cpu") or "",
            "application_only_dat": application_only,
            "notes": ("decoded from WO90270 Container (application transfer; FF prefix is a placeholder)"
                      if application_only else "repository binary"),
        })
    return images, manifest


def load_v22(repo: Path):
    import xml.etree.ElementTree as ET

    rom = ET.parse(repo / V22_XML).getroot().find("rom")
    roots = [el for el in rom if el.tag == "table"]
    eligible_roots, axis_defs = [], {}
    for root in roots:
        children = [c for c in root if c.tag == "table" and "Axis" in (c.get("type") or "")
                    and c.get("storageaddress") and is_raw(c) and extent_of(c) >= 8]
        if children:
            eligible_roots.append(root)
        for child in children:
            addr = int(child.get("storageaddress"), 16)
            axis_defs.setdefault(addr, {"parents": [], "types": set(), "scaling": set(),
                                        "extent": extent_of(child), "storagetype": child.get("storagetype")})
            if int(root.get("storageaddress"), 16) not in axis_defs[addr]["parents"]:
                axis_defs[addr]["parents"].append(int(root.get("storageaddress"), 16))
            axis_defs[addr]["types"].add(child.get("type"))
            axis_defs[addr]["scaling"].add(child.get("scaling"))
    return roots, eligible_roots, axis_defs


def legacy_table_rows(repo: Path, axis_addrs: set[int]) -> list[int]:
    """Recover the prior artifact's non-axis raw-table rows (audit trail only)."""
    path = repo / "EVIDENCE/EL19A_MR18_MR20_TWIN_MATRIX_V22_RAW_AXIS_MR20_V1.tsv"
    out = []
    if not path.exists():
        return out
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            addr = int(row["address"], 16)
            if addr not in axis_addrs:
                out.append(addr)
    return sorted(set(out))


def object_row(kind: str, oid: str, addr: int, extent: int, meta: dict,
               images: dict, *, extra: dict) -> tuple[dict, list[dict]]:
    el19a = images["EL19A"]
    payload = el19a[addr:addr + extent]
    row = {
        "object_kind": kind, "object_id": oid, "target_address": f"0x{addr:05X}",
        "extent_bytes": extent,
    }
    row.update(extra)
    for image_id, _role, _rel, _member in IMAGES:
        img = images[image_id]
        seg = img[addr:addr + extent] if addr + extent <= len(img) else b""
        row[f"{image_id}_address_present"] = "YES" if seg else "NO"
        row[f"{image_id}_sha256"] = sha256(seg) if seg else "MISSING"
    row["payload_sha256"] = sha256(payload)
    row["payload_hex"] = payload.hex() if extent <= 32 else ""
    row["payload_all_bytes_identical"] = "YES" if len(set(payload)) == 1 else "NO"

    segs = {i: images[i][addr:addr + extent] if addr + extent <= len(images[i]) else b""
            for i, *_ in IMAGES}
    for pair_id, a, b in PAIRS:
        row[f"{pair_id}_same"] = bool(segs[a]) and bool(segs[b]) and segs[a] == segs[b]
        row[f"{pair_id}_diff_bytes"] = (
            sum(x != y for x, y in zip(segs[a], segs[b])) if segs[a] and segs[b] else "NA")

    # relocated search for the other three images against the EL19A payload
    for image_id in ("EL13A", "BB13D", "9AH3E"):
        offs = find_all(images[image_id], payload)
        row[f"{image_id}_payload_offsets"] = (
            ",".join(f"0x{o:05X}" for o in offs[:8]) + (f",...(total {len(offs)})" if len(offs) > 8 else "")
        ) or "NONE"
        row[f"{image_id}_payload_present_anywhere"] = "YES" if offs else "NO"
        row[f"{image_id}_relocated_offset"] = (
            f"0x{offs[0]:05X}" if offs and offs[0] != addr and len(offs) == 1 else
            ("AMBIGUOUS_" + str(len(offs)) if len(offs) > 1 else ("SAME_ADDRESS" if offs else "NONE")))
        seg = images[image_id][addr:addr + extent]
        lead = 0
        while lead < min(len(seg), extent) and seg[lead] == payload[lead]:
            lead += 1
        row[f"{image_id}_same_address_leading_equal_bytes"] = lead
        row[f"{image_id}_longest_payload_prefix_anywhere"] = (
            extent if offs else longest_prefix(images[image_id], payload))

    # --- structural equality signature (byte pattern only) ---
    signature, group_count, present_count = partition_signature(segs)
    full = present_count == 4
    row["images_with_payload_at_address"] = present_count
    row["same_address_equality_signature"] = signature
    row["same_address_equal_group_count"] = group_count
    row["structural_signature_class"] = SIGNATURE_ID[signature] if full else "INCOMPLETE_DATA"
    row["same_address_signature_name"] = SIGNATURE_NAME[signature] if full else "INCOMPLETE_DATA"
    row["same_address_equal_pair_count"] = sum(1 for pid, _a, _b in PAIRS if row[f"{pid}_same"])
    row["same_address_differ_pair_count"] = sum(1 for pid, _a, _b in PAIRS if row[f"{pid}_same"] is False)

    # Work-order class labels stay reserved. Only structural preconditions are recorded.
    row["class1_candidate_four_way_equal"] = "YES" if full and signature == "ABCD" else "NO"
    row["class2_structural_precondition_within_pair_equal_cross_engine_differ"] = (
        "YES" if full and signature == "AB|CD" else "NO")
    row["class3_structural_precondition_both_within_pairs_differ"] = (
        "YES" if full and not row["EL19A_EL13A_same"] and not row["BB13D_9AH3E_same"] else "NO")
    row["class3_mirror_mt_equal_across_engines"] = "YES" if row["EL19A_BB13D_same"] else "NO"
    row["class3_mirror_cvt_equal_across_engines"] = "YES" if row["EL13A_9AH3E_same"] else "NO"
    row["class3_mirror_both_equal_across_engines"] = (
        "YES" if row["EL19A_BB13D_same"] and row["EL13A_9AH3E_same"] else "NO")
    asym = []
    if full:
        if row["BB13D_9AH3E_same"] and not row["EL19A_EL13A_same"]:
            asym.append("MR20_PAIR_EQUAL_MR18_PAIR_DIFFERS")
        if row["EL19A_EL13A_same"] and not row["BB13D_9AH3E_same"]:
            asym.append("MR18_PAIR_EQUAL_MR20_PAIR_DIFFERS")
        if row["EL19A_BB13D_same"] and not row["EL13A_9AH3E_same"]:
            asym.append("MT_CROSS_ENGINE_EQUAL_CVT_CROSS_ENGINE_DIFFERS")
        if row["EL13A_9AH3E_same"] and not row["EL19A_BB13D_same"]:
            asym.append("CVT_CROSS_ENGINE_EQUAL_MT_CROSS_ENGINE_DIFFERS")
    row["asymmetric_residual_pattern"] = ";".join(asym) or "NONE"
    row["wo_class_label"] = "RESERVED_NOT_ASSIGNED"

    contain = {"EL19A": True, "EL13A": bool(find_all(images["EL13A"], payload, 1)),
               "BB13D": bool(find_all(images["BB13D"], payload, 1)),
               "9AH3E": bool(find_all(images["9AH3E"], payload, 1))}
    if contain["EL19A"] and contain["EL13A"] and contain["BB13D"] and contain["9AH3E"]:
        row["containment_pattern"] = "PRESENT_IN_ALL_FOUR"
    elif contain["EL13A"] and contain["BB13D"] and contain["9AH3E"]:
        row["containment_pattern"] = "PRESENT_IN_OTHER_THREE"
    elif contain["BB13D"] and contain["9AH3E"]:
        row["containment_pattern"] = "PRESENT_BOTH_MR20_ONLY"
    elif not any(contain[i] for i in ("EL13A", "BB13D", "9AH3E")):
        row["containment_pattern"] = "MR18_ONLY_NO_DONOR_MATCH"
    else:
        row["containment_pattern"] = "PARTIAL_DONOR_PRESENCE"

    run_rows = []
    for pair_id, a, b in PAIRS:
        if not segs[a] or not segs[b]:
            continue
        for idx, (start, end) in enumerate(runs_between(segs[a], segs[b]), start=1):
            ra, rb = segs[a][start:end], segs[b][start:end]
            run_rows.append({
                "object_kind": kind, "object_id": oid, "target_address": f"0x{addr:05X}",
                "extent_bytes": extent, "pair_id": pair_id, "image_a": a, "image_b": b,
                "run_index": idx, "run_start_offset": f"0x{start:05X}",
                "run_end_offset_exclusive": f"0x{end:05X}", "run_length": end - start,
                "image_a_run_sha256": sha256(ra), "image_b_run_sha256": sha256(rb),
                "image_a_run_hex": ra.hex() if len(ra) <= 12 else "",
                "image_b_run_hex": rb.hex() if len(rb) <= 12 else "",
                "run_start_image_offset": f"0x{addr + start:05X}",
            })
    return row, run_rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", default=".")
    ap.add_argument("--out-dir", default=".")
    args = ap.parse_args()
    repo, out = Path(args.repo_root).resolve(), Path(args.out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)

    images, manifest = load_images(repo)
    el19a, el13a = images["EL19A"], images["EL13A"]
    roots, eligible_roots, axis_defs = load_v22(repo)
    axis_addrs = set(axis_defs)
    legacy = legacy_table_rows(repo, axis_addrs)
    legacy_set = set(legacy)
    root_addrs = {int(r.get("storageaddress"), 16) for r in eligible_roots}

    def differs(addr: int, n: int) -> bool:
        return el19a[addr:addr + n] != el13a[addr:addr + n]

    differing_roots = []
    for root in eligible_roots:
        addr = int(root.get("storageaddress"), 16)
        if differs(addr, extent_of(root)):
            differing_roots.append(addr)
    control_extent = 16
    for root in roots:
        if int(root.get("storageaddress") or "0", 16) == CONTROL_TABLE:
            control_extent = extent_of(root)
    assert CONTROL_TABLE not in root_addrs, "0x0AFF2 unexpectedly owns an eligible axis"
    assert CONTROL_TABLE in legacy_set, "0x0AFF2 missing from the legacy non-axis set"
    assert len(axis_defs) == 99, len(axis_defs)
    assert len(root_addrs) == 108, len(root_addrs)
    assert len(legacy_set) == 15, len(legacy_set)
    assert len(differing_roots) == 14, len(differing_roots)

    root_rows, run_rows = [], []
    for root in eligible_roots:
        addr = int(root.get("storageaddress"), 16)
        children = sorted(int(c.get("storageaddress"), 16) for c in root
                          if c.tag == "table" and "Axis" in (c.get("type") or "")
                          and c.get("storageaddress") and is_raw(c) and extent_of(c) >= 8)
        extra = {
            "root_type": root.get("type") or "",
            "sizex": root.get("sizex") or "", "sizey": root.get("sizey") or "",
            "storagetype": root.get("storagetype") or "",
            "scaling_name": root.get("scaling") or "",
            "root_label": (root.get("name") or "")[:160],
            "owns_eligible_child_axis": "YES",
            "child_axis_count": len(children),
            "child_axis_addresses": ",".join(f"0x{a:05X}" for a in children) or "NONE",
            "in_legacy_15_non_axis_set": "YES" if addr in legacy_set else "NO",
            "in_el19a_el13a_differing_set": "YES" if addr in differing_roots else "NO",
        }
        row, rr = object_row("ROOT", f"ROOT_{addr:05X}", addr, extent_of(root), None, images, extra=extra)
        root_rows.append(row)
        run_rows.extend(rr)

    control_row = None
    for root in roots:
        if int(root.get("storageaddress") or "0", 16) != CONTROL_TABLE:
            continue
        extra = {
            "root_type": root.get("type") or "", "sizex": root.get("sizex") or "",
            "sizey": root.get("sizey") or "", "storagetype": root.get("storagetype") or "",
            "scaling_name": root.get("scaling") or "",
            "root_label": (root.get("name") or "")[:160],
            "owns_eligible_child_axis": "NO", "child_axis_count": 0,
            "child_axis_addresses": "NONE", "in_legacy_15_non_axis_set": "YES",
            "in_el19a_el13a_differing_set": "YES" if differs(CONTROL_TABLE, control_extent) else "NO",
        }
        control_row, rr = object_row("ROOT_CONTROL", f"ROOT_{CONTROL_TABLE:05X}",
                                     CONTROL_TABLE, control_extent, None, images, extra=extra)
        root_rows.append(control_row)
        run_rows.extend(rr)
    assert control_row is not None

    axis_rows = []
    for addr in sorted(axis_defs):
        info = axis_defs[addr]
        parents = sorted(info["parents"])
        extra = {
            "axis_role": "/".join(sorted(info["types"])),
            "storagetype": info["storagetype"],
            "scaling_name": "/".join(sorted(s for s in info["scaling"] if s)),
            "parent_root_count": len(parents),
            "parent_root_addresses": "|".join(f"0x{p:05X}" for p in parents),
            "parent_root_in_differing_set": "|".join(
                f"0x{p:05X}" for p in parents if p in differing_roots) or "NONE",
            "parent_root_in_legacy_15_set": "|".join(
                f"0x{p:05X}" for p in parents if p in legacy_set) or "NONE",
        }
        row, rr = object_row("AXIS", f"AXIS_{addr:05X}", addr, info["extent"], None,
                             images, extra=extra)
        axis_rows.append(row)
        run_rows.extend(rr)

    pairwise = []
    for pair_id, a, b in PAIRS:
        ia, ib = images[a], images[b]
        n = min(len(ia), len(ib))
        r = runs_between(ia[:n], ib[:n])
        pairwise.append({
            "pair_id": pair_id, "image_a": a, "image_b": b, "common_extent": n,
            "different_bytes": sum(x != y for x, y in zip(ia[:n], ib[:n])),
            "different_runs": len(r), "first_difference": f"0x{r[0][0]:05X}" if r else "",
            "last_difference_end": f"0x{r[-1][1]:05X}" if r else "",
        })

    # ---- equality truth table (all objects, six pairs) ----
    truth_rows = []
    for _kind, rows in (("ROOT", root_rows), ("AXIS", axis_rows)):
        for r in rows:
            entry = {
                "object_kind": r["object_kind"], "object_id": r["object_id"],
                "target_address": r["target_address"], "extent_bytes": r["extent_bytes"],
                "images_with_payload_at_address": r["images_with_payload_at_address"],
            }
            for pid, _a, _b in PAIRS:
                entry[f"{pid}_same"] = r[f"{pid}_same"]
                entry[f"{pid}_diff_bytes"] = r[f"{pid}_diff_bytes"]
            entry.update({
                "same_address_equal_pair_count": r["same_address_equal_pair_count"],
                "same_address_equal_group_count": r["same_address_equal_group_count"],
                "same_address_equality_signature": r["same_address_equality_signature"],
                "structural_signature_class": r["structural_signature_class"],
                "same_address_signature_name": r["same_address_signature_name"],
                "class1_candidate_four_way_equal": r["class1_candidate_four_way_equal"],
                "class2_structural_precondition_within_pair_equal_cross_engine_differ":
                    r["class2_structural_precondition_within_pair_equal_cross_engine_differ"],
                "class3_structural_precondition_both_within_pairs_differ":
                    r["class3_structural_precondition_both_within_pairs_differ"],
                "class3_mirror_mt_equal_across_engines": r["class3_mirror_mt_equal_across_engines"],
                "class3_mirror_cvt_equal_across_engines": r["class3_mirror_cvt_equal_across_engines"],
                "class3_mirror_both_equal_across_engines": r["class3_mirror_both_equal_across_engines"],
                "asymmetric_residual_pattern": r["asymmetric_residual_pattern"],
                "payload_all_bytes_identical": r["payload_all_bytes_identical"],
                "wo_class_label": r["wo_class_label"],
            })
            truth_rows.append(entry)
    assert len(truth_rows) == len(root_rows) + len(axis_rows) == 208

    sig_roots = Counter(r["same_address_equality_signature"] for r in root_rows)
    sig_axes = Counter(r["same_address_equality_signature"] for r in axis_rows)
    signature_summary = []
    for sig, name in SIGNATURES:
        signature_summary.append({
            "signature_id": SIGNATURE_ID[sig], "same_address_equality_signature": sig,
            "same_address_signature_name": name,
            "root_objects": sig_roots.get(sig, 0), "axis_objects": sig_axes.get(sig, 0),
            "total_objects": sig_roots.get(sig, 0) + sig_axes.get(sig, 0),
        })

    axes_under_differing = [r for r in axis_rows if r["parent_root_in_differing_set"] != "NONE"]
    axes_differing = [r for r in axis_rows if not r["EL19A_EL13A_same"]]
    reconciliation = [
        {"population_id": "V22_TOP_LEVEL_TABLES", "count": len(roots),
         "derivation": "XML rom children with tag table", "check": "OBSERVED"},
        {"population_id": "ELIGIBLE_ROOTS", "count": len(root_addrs),
         "derivation": "top-level table owning at least one eligible child raw axis",
         "check": "ASSERT_EQ_108"},
        {"population_id": "CONTROL_TABLE_NO_CHILD_AXIS", "count": 1,
         "derivation": "raw 3D top-level table 0x0AFF2 with no eligible child axis",
         "check": "ASSERT_PRESENT"},
        {"population_id": "ROOT_OBJECTS_COMPARED", "count": len(root_rows),
         "derivation": "108 eligible roots + 1 control table", "check": "ASSERT_EQ_109"},
        {"population_id": "CHILD_AXES", "count": len(axis_defs),
         "derivation": "eligible child axis deduplicated by storageaddress",
         "check": "ASSERT_EQ_99"},
        {"population_id": "EL19A_EL13A_DIFFERING_ROOTS", "count": len(differing_roots),
         "derivation": "eligible roots with byte difference at the same address",
         "check": "ASSERT_EQ_14"},
        {"population_id": "LEGACY_NON_AXIS_TABLES", "count": len(legacy_set),
         "derivation": "14 differing eligible roots + control 0x0AFF2",
         "check": "ASSERT_EQ_15"},
        {"population_id": "LEGACY_ARTIFACT_ROWS", "count": len(legacy_set) + len(axis_defs),
         "derivation": "99 axis rows + 15 non-axis tables", "check": "ASSERT_EQ_114"},
        {"population_id": "AXES_UNDER_DIFFERING_ROOT", "count": len(axes_under_differing),
         "derivation": "axis whose parent root is in the 14-root differing set",
         "check": "OBSERVED"},
        {"population_id": "AXES_DIFFERING_SAME_ADDRESS", "count": len(axes_differing),
         "derivation": "axis with byte difference at the same address EL19A vs EL13A",
         "check": "OBSERVED"},
    ]
    assert len(legacy_set) + len(axis_defs) == 114

    def write_tsv(name: str, rows: list[dict]) -> None:
        with (out / name).open("w", encoding="utf-8", newline="") as stream:
            fields = list(rows[0].keys())
            writer = csv.DictWriter(stream, fieldnames=fields, delimiter="\t", lineterminator="\r\n")
            writer.writeheader()
            writer.writerows(rows)

    write_tsv("WO90271_TWIN_MATRIX_2X2_ROOTS.tsv", root_rows)
    write_tsv("WO90271_TWIN_MATRIX_2X2_AXES.tsv", axis_rows)
    write_tsv("WO90271_TWIN_MATRIX_2X2_EQUALITY_TRUTH_TABLE.tsv", truth_rows)
    write_tsv("WO90271_TWIN_MATRIX_2X2_SIGNATURE_SUMMARY.tsv", signature_summary)
    write_tsv("WO90271_TWIN_MATRIX_2X2_POPULATION_RECONCILIATION.tsv", reconciliation)
    write_tsv("WO90271_TWIN_MATRIX_2X2_DIFF_RUNS.tsv", run_rows)
    write_tsv("WO90271_TWIN_MATRIX_2X2_IMAGE_MANIFEST.tsv", manifest)
    write_tsv("WO90271_TWIN_MATRIX_2X2_PAIRWISE_SUMMARY.tsv", pairwise)

    summary = {
        "disposition": "READ_ONLY_RECORD_ONLY",
        "correction_pass": "pass 2: structural signatures only; work-order class labels reserved",
        "wo_class_labels_assigned": 0,
        "inputs": {
            "v22_xml_sha256": sha256_file(repo / V22_XML),
            "v22_reader_source_sha256": sha256_file(repo / V22_JSON),
            "images": {m["image_id"]: {"decoded_sha256": m["decoded_sha256"],
                                       "container_sha256": m["container_sha256"]} for m in manifest},
        },
        "counts": {
            "v22_top_level_tables": len(roots),
            "eligible_roots": len(root_addrs),
            "roots_compared": len(root_rows),
            "child_axes": len(axis_defs),
            "legacy_non_axis_tables": len(legacy_set),
            "legacy_artifact_rows": len(legacy_set) + len(axis_defs),
            "el19a_el13a_differing_roots": len(differing_roots),
            "control_table": f"0x{CONTROL_TABLE:05X}",
            "control_table_extent": control_extent,
            "axes_under_differing_root": len(axes_under_differing),
            "axes_differing_same_address": len(axes_differing),
        },
        "signatures": {
            "root_objects": dict(sig_roots), "axis_objects": dict(sig_axes),
            "root_objects_by_name": {SIGNATURE_ID[s]: SIGNATURE_NAME[s] for s in sig_roots},
        },
        "precondition_counts": {
            "roots": {k: sum(1 for r in root_rows if r[k] == "YES") for k in (
                "class1_candidate_four_way_equal",
                "class2_structural_precondition_within_pair_equal_cross_engine_differ",
                "class3_structural_precondition_both_within_pairs_differ",
                "class3_mirror_both_equal_across_engines")},
            "axes": {k: sum(1 for r in axis_rows if r[k] == "YES") for k in (
                "class1_candidate_four_way_equal",
                "class2_structural_precondition_within_pair_equal_cross_engine_differ",
                "class3_structural_precondition_both_within_pairs_differ",
                "class3_mirror_both_equal_across_engines")},
        },
        "class3_strict_mirror_among_precondition": {
            "roots": sum(1 for r in root_rows
                         if r["class3_structural_precondition_both_within_pairs_differ"] == "YES"
                         and r["class3_mirror_both_equal_across_engines"] == "YES"),
            "axes": sum(1 for r in axis_rows
                        if r["class3_structural_precondition_both_within_pairs_differ"] == "YES"
                        and r["class3_mirror_both_equal_across_engines"] == "YES"),
        },
        "control_table_signature": control_row["same_address_equality_signature"],
        "diff_run_rows": len(run_rows),
        "pairwise": pairwise,
    }
    (out / "WO90271_TWIN_MATRIX_2X2_SUMMARY.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8")

    write_report(out, manifest, root_rows, axis_rows, summary, signature_summary,
                 reconciliation, differing_roots, root_addrs, pairwise,
                 axes_under_differing, axes_differing, control_row)
    print(json.dumps(summary["counts"], indent=2))
    print("root signature counts:", dict(sig_roots))
    print("axis signature counts:", dict(sig_axes))
    print("control signature:", summary["control_table_signature"])
    print("preconditions:", json.dumps(summary["precondition_counts"]))
    print("strict mirror among precondition:",
          json.dumps(summary["class3_strict_mirror_among_precondition"]))
    for p in pairwise:
        print(p["pair_id"], p["different_bytes"], "bytes /", p["different_runs"], "runs")
    return 0


def cell_counts(rows: list[dict], a: str, b: str) -> tuple[int, int, int]:
    eq = diff = missing = 0
    for r in rows:
        if r[f"{a}_address_present"] != "YES" or r[f"{b}_address_present"] != "YES":
            missing += 1
        elif r[f"{a}_{b}_same"]:
            eq += 1
        else:
            diff += 1
    return eq, diff, missing


def write_report(out, manifest, root_rows, axis_rows, summary, signature_summary,
                 reconciliation, differing_roots, root_addrs, pairwise,
                 axes_under_differing, axes_differing, control_row) -> None:
    lines = []
    a = lines.append
    a("# WO90271 2x2 twin-matrix structural reconstruction")
    a("")
    a("**Disposition:** READ_ONLY / RECORD_ONLY. Correction pass 2. The repository is")
    a("unchanged. No physical sensor, actuator, RPM, load, temperature, torque or")
    a("transmission meaning is assigned. No work-order class label is assigned.")
    a("`wo_class_label` is `RESERVED_NOT_ASSIGNED` in every row.")
    a("")
    a("## 0. What this pass corrects")
    a("")
    a("* The old class names `1_..` to `4_..` were byte-pattern names that sounded like")
    a("  work-order classes. They are now explicit equality signatures `SIG_01` to")
    a("  `SIG_15`, one per partition of the four images.")
    a("* The earlier test `EL19A = BB13D` and `EL13A = 9AH3E` was a strict cross-engine")
    a("  mirror test. It is kept as a separate flag. It is not the work-order class-3")
    a("  definition and its zero result does not close that class.")
    a("* The 46 within-pair-conserved roots are now `SIG_02`, a structural signature.")
    a("  They are not displacement candidates: no common function, unit or arithmetic")
    a("  term is shown here.")
    a("* The four roots with an equal MR20 pair and a differing MR18 pair now carry the")
    a("  explicit tag `MR20_PAIR_EQUAL_MR18_PAIR_DIFFERS` and stay residuals.")
    a("* A six-pair equality truth table for all 109 roots and 99 axes is a new output.")
    a("* The 108 / 99 / 14-plus-control populations are reconciled in section 6.")
    a("")
    a("## 1. Work-order definitions and what this matrix can test")
    a("")
    a("| Work-order class | Definition (WO90271 section A) | What this matrix supplies | Status |")
    a("|---|---|---|---|")
    a("| 1 Hardware invariant | conserved across both engines and both transmissions | four-way same-address byte equality (`SIG_01`) | candidate only, not proven |")
    a("| 2 Displacement candidate | within-engine pair differs across engines, plus common function, compatible units and arithmetic or a displacement term | structural signature `SIG_02` | functional contract absent, not a candidate |")
    a("| 3 MT/CVT driveability candidate | both within-engine pairs differ, plus matching functional behavior and transmission or mode-gate evidence | structural precondition and two mirror flags | functional contract absent, not evaluated |")
    a("| 4 Other residual | any other byte pattern | split into the remaining signatures | retained residual |")
    a("")
    a("The matrix tests bytes only. It has no reader, selector, mode gate, unit or")
    a("arithmetic evidence. So it can list structural preconditions. It cannot promote an")
    a("object to a work-order class.")
    a("")
    a("## 2. Structural signatures")
    a("")
    a("Letters: A = EL19A, B = EL13A, C = BB13D, D = 9AH3E. A bar separates unequal")
    a("groups. The list has all 15 possible partitions, so zero counts are visible.")
    a("")
    a("| ID | Signature | Meaning | Roots | Axes |")
    a("|---|---|---|---:|---:|")
    for entry in signature_summary:
        a(f"| {entry['signature_id']} | `{entry['same_address_equality_signature']}` |"
          f" {entry['same_address_signature_name']} | {entry['root_objects']} | {entry['axis_objects']} |")
    a("")
    root_ok = sum(e["root_objects"] for e in signature_summary)
    axis_ok = sum(e["axis_objects"] for e in signature_summary)
    a(f"Totals: {root_ok} root objects and {axis_ok} axis objects. `SIG_03` is the"
      " strict cross-engine mirror pattern (A = C and B = D, A not equal to B). It has"
      " a root count of 0 and an axis count of 0. The two root mirrors that do hold"
      " belong to `SIG_01`, where all four images are equal.")
    a("")
    a("## 3. Equality truth table")
    a("")
    a("The truth table reports six pairwise comparisons for every object. Four of them")
    a("are the 2x2 cells. The other two are swap checks. They are needed because a")
    a("swapped pattern would hide in the four cells.")
    a("")
    a("`WO90271_TWIN_MATRIX_2X2_EQUALITY_TRUTH_TABLE.tsv` holds every row: object kind,")
    a("object id, address, extent, six equality flags, six byte-difference counts, the")
    a("signature id, the signature name, the four work-order preconditions, the")
    a("asymmetric tag and the reserved class label.")
    a("")
    a("### 3.1 The four 2x2 cells plus two swap checks")
    a("")
    a("| Cell | Comparison | Description | Roots equal / differ | Axes equal / differ |")
    a("|---|---|---|---:|---:|")
    for cid, x, y, desc in CORE_CELLS:
        r_eq, r_df, r_ms = cell_counts(root_rows, x, y)
        a_eq, a_df, a_ms = cell_counts(axis_rows, x, y)
        suffix = " (missing " + str(r_ms) + ")" if r_ms else ""
        a_suffix = " (missing " + str(a_ms) + ")" if a_ms else ""
        a(f"| {cid} | {x} vs {y} | {desc} | {r_eq} / {r_df}{suffix} | {a_eq} / {a_df}{a_suffix} |")
    a("")
    a("The two `C3` and `C4` cells are cross-engine comparisons. Their counts are")
    a("payload bytes equal at the same address. They are not a functional match.")
    a("")
    a("### 3.2 Work-order preconditions")
    a("")
    a("| Precondition | Roots | Axes |")
    a("|---|---:|---:|")
    pc = summary["precondition_counts"]
    labels = {
        "class1_candidate_four_way_equal": "four-way equal (`SIG_01`)",
        "class2_structural_precondition_within_pair_equal_cross_engine_differ":
            "within-pair equal, cross-engine differ (`SIG_02`)",
        "class3_structural_precondition_both_within_pairs_differ":
            "both within-engine pairs differ (class-3 precondition only)",
        "class3_mirror_both_equal_across_engines":
            "both cross-engine mirrors equal (old strict test)",
    }
    for key, label in labels.items():
        a(f"| {label} | {pc['roots'][key]} | {pc['axes'][key]} |")
    a("")
    a("The class-3 precondition is necessary but not sufficient. The work order also")
    a("needs matching functional behavior and transmission or mode-gate evidence.")
    a("Neither exists in this matrix.")
    a("")
    a(f"The mirror count of {pc['roots']['class3_mirror_both_equal_across_engines']} root objects"
      f" and {pc['axes']['class3_mirror_both_equal_across_engines']} axis object is not a")
    a("class-3 result by itself. Those objects are four-way equal, so both mirrors hold")
    a("trivially.")
    a("The strict test is the mirror among objects that meet the precondition. Its count"
      f" is {summary['class3_strict_mirror_among_precondition']['roots']} roots and"
      f" {summary['class3_strict_mirror_among_precondition']['axes']} axes.")
    a("That only shows the strict mirror test fails. It does not show that the class-3")
    a("population is empty.")
    a("")
    a("## 4. Residual split")
    a("")
    a("Residuals are every signature other than `SIG_01` and `SIG_02`. Counts above show")
    a("the exact pattern of each one. The old single `4_OTHER_RESIDUAL` bucket no longer")
    a("exists as a label.")
    a("")
    tags = ["MR20_PAIR_EQUAL_MR18_PAIR_DIFFERS", "MR18_PAIR_EQUAL_MR20_PAIR_DIFFERS",
            "MT_CROSS_ENGINE_EQUAL_CVT_CROSS_ENGINE_DIFFERS",
            "CVT_CROSS_ENGINE_EQUAL_MT_CROSS_ENGINE_DIFFERS"]
    a("| Asymmetric tag | Roots | Axes |")
    a("|---|---:|---:|")
    for tag in tags:
        a(f"| `{tag}` | {sum(1 for r in root_rows if tag in r['asymmetric_residual_pattern'])} |"
          f" {sum(1 for r in axis_rows if tag in r['asymmetric_residual_pattern'])} |")
    a("")
    a("An object can carry more than one tag, so the counts cannot be added into a total.")
    a("")
    mr20 = [r for r in root_rows
            if "MR20_PAIR_EQUAL_MR18_PAIR_DIFFERS" in r["asymmetric_residual_pattern"]]
    a(f"Roots with an equal MR20 pair and a differing MR18 pair: {len(mr20)}.")
    a("")
    a("| Root | Signature | EL19A/EL13A diff | BB13D/9AH3E diff |")
    a("|---|---|---:|---:|")
    for r in mr20:
        a(f"| `{r['target_address']}` | `{r['same_address_equality_signature']}` |"
          f" {r['EL19A_EL13A_diff_bytes']} | {r['BB13D_9AH3E_diff_bytes']} |")
    a("")
    a("These stay residuals. An equal MR20 pair with a differing MR18 pair is not")
    a("evidence of an MR20-only residual class. These roots split into"
      f" {len({r['same_address_equality_signature'] for r in mr20})} different equality")
    a("patterns, so they are not one group either.")
    a("")
    a("## 5. Population reconciliation")
    a("")
    a("| Population | Count | Derivation | Check |")
    a("|---|---:|---|---|")
    for r in reconciliation:
        a(f"| {r['population_id']} | {r['count']} | {r['derivation']} | {r['check']} |")
    a("")
    a("Main points:")
    a("")
    a("* 108 is the eligible root count. It is not an axis count.")
    a("* 109 is 108 plus the control table `0x0AFF2`.")
    a("* 99 is the deduplicated child-axis count. Axes are not roots.")
    a("* 14 is the EL19A/EL13A differing eligible-root count. It excludes the control.")
    a("* 15 is 14 plus the control. It reproduces the old non-axis set.")
    a("* 114 is 99 plus 15. It reproduces the old artifact row count.")
    a("")
    a("## 6. EL19A versus EL13A differing roots")
    a("")
    a("| Root | Extent | Child axis? | EL19A/EL13A diff | BB13D/9AH3E diff | Signature |")
    a("|---|---:|---|---:|---:|---|")
    by_addr = {int(r["target_address"], 16): r for r in root_rows}
    for addr in sorted(set(differing_roots) | {CONTROL_TABLE}):
        r = by_addr[addr]
        a(f"| `0x{addr:05X}` | {r['extent_bytes']} | {r['owns_eligible_child_axis']} |"
          f" {r['EL19A_EL13A_diff_bytes']} | {r['BB13D_9AH3E_diff_bytes']} |"
          f" `{r['same_address_equality_signature']}` |")
    a("")
    a(f"The control table `0x0AFF2` has signature"
      f" `{control_row['same_address_equality_signature']}` and has no eligible child")
    a("axis. It shows that differing table payloads and differing axis payloads are")
    a("separate populations.")
    a("")
    a(f"Child axes under a differing root: {len(axes_under_differing)} of {len(axis_rows)}.")
    a(f"Axes that differ at the same address: {len(axes_differing)}"
      f" ({', '.join('`' + r['target_address'] + '`' for r in axes_differing)}).")
    a("")
    a("| Axis | Extent | Parent roots | In differing set | Signature |")
    a("|---|---:|---|---|---|")
    for r in axes_under_differing:
        a(f"| `{r['target_address']}` | {r['extent_bytes']} | {r['parent_root_addresses']} |"
          f" {r['parent_root_in_differing_set']} | `{r['same_address_equality_signature']}` |")
    a("")
    a("A differing parent payload does not imply a differing child axis payload.")
    a("")
    a("## 7. Whole-image pairwise context")
    a("")
    a("| Pair | Different bytes | Runs | First difference |")
    a("|---|---:|---:|---|")
    for p in pairwise:
        a(f"| {p['pair_id']} | {p['different_bytes']} | {p['different_runs']} |"
          f" {p['first_difference'] or '-'} |")
    a("")
    a("These counts cover the full common extent. The FF placeholder prefix and the")
    a("different image layouts dominate them. They are not evidence of a calibration")
    a("relationship on their own.")
    a("")
    a("## 8. Relocated payloads and containment")
    a("")
    a("A relocated match means the exact payload bytes appear elsewhere in that image.")
    a("It does not mean the same object, address, reader or consumer. Same-address")
    a("equality and relocated equality are never merged.")
    a("")
    a("| Population | Containment pattern | Objects |")
    a("|---|---|---:|")
    for label, rows in (("roots", root_rows), ("axes", axis_rows)):
        counts = Counter(r["containment_pattern"] for r in rows)
        for pattern, count in sorted(counts.items()):
            a(f"| {label} | {pattern} | {count} |")
    a("")
    a("Partial matches keep the leading equal byte count and the longest payload prefix")
    a("found anywhere. A prefix of 8 or more bytes is noted, never promoted. Degenerate")
    a("repeated payloads keep their exact occurrence total.")
    a("")
    a("## 9. Limitations")
    a("")
    a("* Equal bytes at the same address do not prove the same query, geometry meaning")
    a("  or consumer.")
    a("* The two DAT images are application transfers. Their `0x00000-0x081FF` prefix is")
    a("  an FF placeholder, so matches there are not firmware evidence.")
    a("* Short and repeated payloads can match at many offsets. Repeat counts are kept.")
    a("* No reader, interpolation, producer, selector, mode gate or actuator path is")
    a("  traced here.")
    a("* Work-order classes 1 to 4 need functional-contract evidence. This matrix has")
    a("  none, so all class labels stay reserved.")
    a("")
    a("## 10. Reproduction")
    a("")
    a("```")
    a("python wo90271_twin_matrix_2x2.py --repo-root <repo> --out-dir <scratch>")
    a("```")
    a("")
    a("The script is deterministic. Two runs produce byte-identical files.")
    (out / "WO90271_TWIN_MATRIX_2X2_AUDIT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
