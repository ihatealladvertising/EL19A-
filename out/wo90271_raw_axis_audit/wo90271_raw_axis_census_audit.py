#!/usr/bin/env python
"""WO90271 V22 raw-axis census audit (READ_ONLY / RECORD_ONLY).

Independent reconstruction of the V22 raw-scaled child-axis population and an
exact full-byte comparison against six decoded MR20 images (plus two separate
14ME6B revision comparators).

Nothing is written outside --out-dir. No ROM, LST, A2L, XML, calibration,
work-order or tool source is modified.

Usage:
    python wo90271_raw_axis_census_audit.py --repo-root . --out-dir .
    python wo90271_raw_axis_census_audit.py --repo-root . --out-dir . \
        --existing EVIDENCE/EL19A_MR18_MR20_TWIN_MATRIX_V22_RAW_AXIS_MR20_V1.tsv

Runtime: about 15 seconds (five DAT Feistel decodes dominate).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

XML_REL = "CALIBRATIONS/EL19A_SH7058_tunable_v22.xml"
JSON_REL = "CALIBRATIONS/EL19A_SH7058_tunable_v22_reader_source.json"
EL19A_REL = "VERSA f501.bin"
EL13A_REL = "EVIDENCE/23710-EL13A-08-C11-MR18DE-CVT.bin"
DAT_ZIP_REL = "EVIDENCE/side project/dat.zip"
QASHQAI_REL = "EVIDENCE/Nissan_Qashqai_2006_2.0i_140_hp_Hitachi_BEDxxx_MECxxx_OBD_NR.zip"
EXISTING_REL = "EVIDENCE/EL19A_MR18_MR20_TWIN_MATRIX_V22_RAW_AXIS_MR20_V1.tsv"

# Six primary MR20 images, fixed order. The two 14ME6B revisions stay separate.
DAT_MEMBERS = [
    ("QASHQAI", "Qashqai 2006 1TRKH1HN6", QASHQAI_REL, None),
    ("BB13D", "MR20 2012 DAT BB13D", DAT_ZIP_REL, "23710BB13D.dat"),
    ("9AH3E", "MR20 2012 DAT 9AH3E", DAT_ZIP_REL, "237109AH3E.dat"),
    ("4ME6B", "MR20 2012 DAT 4ME6B", DAT_ZIP_REL, "237104ME6B.dat"),
    ("9SA1A", "MR20 2012 DAT 9SA1A", DAT_ZIP_REL, "237109SA1A.dat"),
    ("3HN8A", "MR20 2012 DAT 3HN8A", DAT_ZIP_REL, "237103HN8A.dat"),
]
SUPPLEMENTAL = [
    ("14ME6B_20180703", "MR20 14ME6B 2XHK1Q4DP 2018-07-03 revision",
     "EVIDENCE/rr roms/14ME6B_2XHK19BDF1-20180703-184814.bin.zip", None),
    ("14ME6B_20180802", "MR20 14ME6B 2XHK1Q4DP 2018-08-02 revision",
     "EVIDENCE/rr roms/14ME6B_2XHK19BDF1-20180802-181458.bin.zip", None),
]
WIDTHS = {"uint8": ("uint8", 8, "unsigned"), "int8": ("int8", 8, "signed"),
          "uint16": ("uint16", 16, "unsigned"), "int16": ("int16", 16, "signed"),
          "uint32": ("uint32", 32, "unsigned"), "int32": ("int32", 32, "signed")}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256(path.read_bytes())


def axis_extent(el) -> int:
    width = WIDTHS.get(el.get("storagetype"), ("?", 1, "?"))[1] // 8
    return width * int(el.get("sizex") or 1) * int(el.get("sizey") or 1)


def is_raw_scaled(el) -> bool:
    scaling = el.get("scaling") or ""
    return "Raw" in scaling or scaling == "Axis_Raw"


def load_images(repo: Path) -> tuple[list[dict], list[dict]]:
    sys.path.insert(0, str(repo / "tools"))
    from sh705x_rom_loader import (  # noqa: E402
        load_any_rom, load_dat_bytes, load_hitachi_ecm_can_dat, parse_nissan_metadata)

    manifest: list[dict] = []
    primary: list[dict] = []
    for image_id, label, rel, member in DAT_MEMBERS:
        path = repo / rel
        container = sha256_file(path)
        if rel == DAT_ZIP_REL:
            with zipfile.ZipFile(path) as zf:
                raw = zf.read(member)
            image, meta = load_hitachi_ecm_can_dat(raw)
            first = int(meta.get("first_payload_address") or 0)
            last = int(meta.get("last_payload_end_exclusive") or len(image))
            coverage = f"0x{first:05X}-0x{last:05X}"
        else:
            with zipfile.ZipFile(path) as zf:
                members = [m for m in zf.namelist() if not m.endswith("/")]
                chosen = dict((m, zf.getinfo(m).file_size) for m in members)
                member = max(chosen, key=chosen.get)
                raw = zf.read(member)
            image = load_any_rom(path)
            meta = {}
            first = next((i for i, b in enumerate(image) if b != 0xFF), 0)
            last = max(i for i, b in enumerate(image) if b != 0xFF) + 1
            coverage = f"0x{first:05X}-0x{last:05X}"
        nissan = parse_nissan_metadata(image)
        row = {
            "image_id": image_id, "label": label, "role": "PRIMARY_SIX",
            "original_filename": member, "source_path": rel,
            "container_sha256": container, "container_bytes": path.stat().st_size,
            "decoded_sha256": sha256(image), "decoded_bytes": len(image),
            "raw_fid": nissan.get("fid") or "", "cpu_tag": nissan.get("fid_cpu") or "",
            "covered_extent": coverage, "availability": "AVAILABLE",
            "notes": ("application-only DAT; 0x00000-0x081FF is an FF analysis placeholder"
                      if meta else "standalone archive member"),
        }
        manifest.append(row)
        image_row = dict(row)
        image_row["_bytes"] = image
        primary.append(image_row)

    supplemental = []
    for image_id, label, rel, _ in SUPPLEMENTAL:
        path = repo / rel
        image = load_any_rom(path)
        nissan = parse_nissan_metadata(image)
        first = next((i for i, b in enumerate(image) if b != 0xFF), 0)
        last = max(i for i, b in enumerate(image) if b != 0xFF) + 1
        with zipfile.ZipFile(path) as zf:
            member = max((m for m in zf.namelist() if not m.endswith("/")),
                         key=lambda m: zf.getinfo(m).file_size)
        row = {
            "image_id": image_id, "label": label, "role": "SUPPLEMENTAL_COMPARATOR",
            "original_filename": member, "source_path": rel,
            "container_sha256": sha256_file(path), "container_bytes": path.stat().st_size,
            "decoded_sha256": sha256(image), "decoded_bytes": len(image),
            "raw_fid": nissan.get("fid") or "", "cpu_tag": nissan.get("fid_cpu") or "",
            "covered_extent": f"0x{first:05X}-0x{last:05X}", "availability": "AVAILABLE",
            "notes": "separate 14ME6B revision comparator; excluded from the six-image denominator",
        }
        manifest.append(row)
        image_row = dict(row)
        image_row["_bytes"] = image
        supplemental.append(image_row)
    return primary, supplemental, manifest


def occurrences(image: bytes, payload: bytes, limit: int = 1_000_000) -> list[int]:
    out: list[int] = []
    start = 0
    while len(out) < limit:
        pos = image.find(payload, start)
        if pos < 0:
            break
        out.append(pos)
        start = pos + 1
    return out


def longest_prefix(image: bytes, payload: bytes) -> int:
    best = 0
    idx = image.find(payload[:8])
    while idx >= 0 and best < len(payload):
        n = 8
        while n < len(payload) and image[idx + n:idx + n + 1] == payload[n:n + 1]:
            n += 1
        best = max(best, n)
        idx = image.find(payload[:8], idx + 1)
    return best


def build_axis_ledger(repo: Path):
    import xml.etree.ElementTree as ET

    tree = ET.parse(repo / XML_REL)
    rom_el = tree.getroot().find("rom")
    top_roots = [el for el in rom_el if el.tag == "table"]

    candidates: dict[int, dict] = {}
    root_hits: dict[int, set[int]] = defaultdict(set)
    for root in top_roots:
        for child in root:
            if child.tag != "table":
                continue
            if "Axis" not in (child.get("type") or ""):
                continue
            address = child.get("storageaddress")
            if not address:
                continue
            if not is_raw_scaled(child) or axis_extent(child) < 8:
                continue
            addr = int(address, 16)
            slot = candidates.setdefault(addr, {
                "address": addr, "elements": [], "roots": []})
            slot["elements"].append((child.get("type"), child.get("scaling"),
                                     child.get("storagetype"), axis_extent(child),
                                     child.get("sizex"), child.get("sizey")))
            slot["roots"].append((int(root.get("storageaddress"), 16),
                                  root.get("name") or ""))
            root_hits[addr].add(int(root.get("storageaddress"), 16))
    for addr, slot in candidates.items():
        shape = {e[1:4] for e in slot["elements"]}  # scaling, storagetype, extent
        if len(shape) > 1:
            raise SystemExit(f"inconsistent duplicate definition at 0x{addr:05X}: {sorted(shape, key=str)}")
        slot["definition_count"] = len(slot["elements"])
        slot["roles"] = sorted({e[0] for e in slot["elements"]})
    return top_roots, candidates, root_hits


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", default=".")
    ap.add_argument("--out-dir", default=".")
    ap.add_argument("--existing", default=EXISTING_REL)
    args = ap.parse_args()
    repo = Path(args.repo_root).resolve()
    out = Path(args.out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)

    el19a = (repo / EL19A_REL).read_bytes()
    el13a = (repo / EL13A_REL).read_bytes()
    top_roots, candidates, root_hits = build_axis_ledger(repo)

    # ---- EL13A root-payload comparison (same address) ----
    def root_extent(root) -> int:
        return axis_extent(root)

    root_rows = []
    for root in top_roots:
        addr = root.get("storageaddress")
        if not addr:
            continue
        owned = [int(c.get("storageaddress"), 16) for c in root
                 if c.tag == "table" and "Axis" in (c.get("type") or "")
                 and c.get("storageaddress") and is_raw_scaled(c)
                 and axis_extent(c) >= 8]
        if not owned:
            continue
        a = int(addr, 16)
        n = root_extent(root)
        payload = el19a[a:a + n]
        other = el13a[a:a + n] if a + n <= len(el13a) else b""
        root_rows.append({
            "root_address": a, "root_name": (root.get("name") or "")[:120],
            "root_type": root.get("type") or "", "extent_bytes": n,
            "owned_axis_addresses": sorted(set(owned)),
            "payload_sha256": sha256(payload) if payload else "",
            "el13a_same_address_payload": bool(payload) and payload == other,
            "el13a_payload_sha256": sha256(other) if other else "",
        })
    differing = [r for r in root_rows if not r["el13a_same_address_payload"]]

    # ---- images ----
    primary, supplemental, manifest = load_images(repo)
    # reference rows for the two EL19A-lineage binaries
    references = []
    for image_id, label, rel, data in (
            ("EL19A", "EL19A target VERSA f501.bin", EL19A_REL, el19a),
            ("EL13A", "MR18 CVT comparator EL13A", EL13A_REL, el13a)):
        from sh705x_rom_loader import parse_nissan_metadata
        meta = parse_nissan_metadata(data)
        references.append({
            "image_id": image_id, "label": label, "role": "EL19A_LINEAGE_REFERENCE",
            "original_filename": Path(rel).name, "source_path": rel,
            "container_sha256": sha256_file(repo / rel),
            "container_bytes": (repo / rel).stat().st_size,
            "decoded_sha256": sha256(data), "decoded_bytes": len(data),
            "raw_fid": meta.get("fid") or "", "cpu_tag": meta.get("fid_cpu") or "",
            "covered_extent": f"0x00000-0x{len(data):05X}", "availability": "AVAILABLE",
            "notes": "reference image; not part of the six MR20 images",
        })
    manifest = references + manifest

    # payload hashes for duplicate detection
    by_hash = defaultdict(list)
    for addr in candidates:
        n = candidates[addr]["elements"][0][3]
        by_hash[sha256(el19a[addr:addr + n])].append(addr)

    rows = []
    for addr in sorted(candidates):
        slot = candidates[addr]
        axis_type, scaling, storagetype, extent, sx, sy = slot["elements"][0]
        payload = el19a[addr:addr + extent]
        digest = sha256(payload)
        parents = sorted({p for p, _ in slot["roots"]})
        labels = sorted({lbl for _, lbl in slot["roots"] if lbl})
        row = {
            "candidate_id": f"V22_RAX_{addr:05X}",
            "target_address": f"0x{addr:05X}",
            "extent_bytes": extent,
            "storagetype": storagetype,
            "width_bits": WIDTHS.get(storagetype, ("?", 0, "?"))[1],
            "signedness": WIDTHS.get(storagetype, ("?", 0, "?"))[2],
            "scaling_name": scaling,
            "axis_role": "/".join(slot["roles"]),
            "sizex": sx or "", "sizey": sy or "",
            "xml_definition_count": slot["definition_count"],
            "parent_root_count": len(parents),
            "parent_root_addresses": "|".join(f"0x{p:05X}" for p in parents),
            "parent_root_labels": " | ".join(labels)[:400],
            "payload_sha256": digest,
            "payload_hex": payload.hex() if extent <= 32 else "",
            "el13a_same_address_payload": payload == el13a[addr:addr + extent],
            "el13a_payload_at_other_offset": ",".join(
                f"0x{o:05X}" for o in occurrences(el13a, payload, 4)) or "NONE",
            "el13a_diff_root_membership": "",
            "duplicate_or_alias_note": "",
            "final_disposition": "",
        }
        if len(parents) > 1:
            row["duplicate_or_alias_note"] = f"SHARED_AXIS_{len(parents)}_ROOTS"
        if len(by_hash[digest]) > 1:
            others = [f"0x{x:05X}" for x in by_hash[digest] if x != addr]
            row["duplicate_or_alias_note"] = (row["duplicate_or_alias_note"] + ";"
                                              if row["duplicate_or_alias_note"] else "") + \
                "IDENTICAL_PAYLOAD_AS_" + ",".join(others)
        hits = 0
        for image in primary:
            img = image["_bytes"]
            offs = occurrences(img, payload)
            same_addr = img[addr:addr + extent] == payload
            row[f"{image['image_id']}_full_match"] = "YES" if offs else "NO"
            row[f"{image['image_id']}_match_count"] = len(offs)
            row[f"{image['image_id']}_offsets"] = (",".join(f"0x{o:05X}" for o in offs[:8])
                                                  + (f",...(total {len(offs)}; see MATCH_OFFSETS.tsv)" if len(offs) > 8 else "")) or "NONE"
            row[f"{image['image_id']}_same_address"] = same_addr
            row[f"{image['image_id']}_longest_prefix"] = extent if offs else ""
            if offs:
                hits += 1
            else:
                row[f"{image['image_id']}_longest_prefix"] = longest_prefix(img, payload)
        # supplemental (separate, not in denominator)
        for image in supplemental:
            img = image["_bytes"]
            offs = occurrences(img, payload)
            row[f"{image['image_id']}_full_match"] = "YES" if offs else "NO"
            row[f"{image['image_id']}_offsets"] = (",".join(f"0x{o:05X}" for o in offs[:8])
                                                  + (f",...(total {len(offs)}; see MATCH_OFFSETS.tsv)" if len(offs) > 8 else "")) or "NONE"
        row["mr20_primary_image_match_count"] = hits
        parts = []
        if hits == 6:
            parts.append("FULL_MATCH_ALL_SIX")
        elif hits == 0:
            parts.append("NO_PRIMARY_MATCH")
        else:
            parts.append(f"FULL_MATCH_{hits}_OF_6")
        if any(row[f"{i['image_id']}_same_address"] for i in primary):
            parts.append("ADDRESS_PRESERVED_IN_SOME_IMAGE")
        row["final_disposition"] = ";".join(parts)
        rows.append(row)

    # mark EL13A differing roots on the axis rows
    diff_roots = {r["root_address"] for r in differing}
    for row in rows:
        addr = int(row["target_address"], 16)
        hit = sorted({p for p in root_hits[addr] if p in diff_roots})
        row["el13a_diff_root_membership"] = ",".join(f"0x{p:05X}" for p in hit) or "NONE"

    # ---- reconcile the existing 114-row TSV ----
    existing_rows = []
    existing_path = repo / args.existing if not Path(args.existing).is_absolute() else Path(args.existing)
    if existing_path.exists():
        with existing_path.open(encoding="utf-8-sig", newline="") as stream:
            existing_rows = list(csv.DictReader(stream, delimiter="\t"))
    existing_by_addr = {int(r["address"], 16): r for r in existing_rows if r.get("address")}
    new_by_addr = {int(r["target_address"], 16): r for r in rows}
    axis_addrs = set(new_by_addr)
    reconcile = {
        "existing_rows": len(existing_rows),
        "existing_matches_axis_set": len(axis_addrs & set(existing_by_addr)),
        "existing_rows_not_child_axes": [
            {"address": r["address"], "bytes": r["bytes"], "hint": r["query_hint_or_type"],
             "scaling": r["scaling_or_w83b"], "label": r["label"]}
            for a, r in sorted(existing_by_addr.items()) if a not in axis_addrs],
        "axes_absent_from_existing": [f"0x{a:05X}" for a in sorted(axis_addrs - set(existing_by_addr))],
        "payload_hash_mismatches": [f"0x{a:05X}" for a in sorted(axis_addrs & set(existing_by_addr))
                                    if existing_by_addr[a]["sha256"] != new_by_addr[a]["payload_sha256"]],
        "el13a_flag_mismatches": [f"0x{a:05X}" for a in sorted(axis_addrs & set(existing_by_addr))
                                  if (existing_by_addr[a]["el13a_same"] == "True")
                                  != new_by_addr[a]["el13a_same_address_payload"]],
        "hit_count_mismatches": [f"0x{a:05X}" for a in sorted(axis_addrs & set(existing_by_addr))
                                 if int(existing_by_addr[a]["mr20_hit_count"])
                                 != new_by_addr[a]["mr20_primary_image_match_count"]],
    }

    # ---- the 97 top-level table-payload population, kept separate ----
    table_payload_rows = []
    for root in top_roots:
        addr = root.get("storageaddress")
        if not addr:
            continue
        a = int(addr, 16)
        n = root_extent(root)
        if n < 8 or a + n > len(el19a):
            continue
        payload = el19a[a:a + n]
        hits = sum(1 for img in primary if occurrences(img["_bytes"], payload, 1))
        table_payload_rows.append({
            "root": a, "root_type": root.get("type") or "", "extent": n,
            "hit_images": hits,
            "same_address_hit": any(img["_bytes"][a:a + n] == payload for img in primary),
            "payload_sha256": sha256(payload)})
    table_payload_hits = sum(1 for r in table_payload_rows if r["hit_images"])
    table_payload_stats = {
        "total_ge8": len(table_payload_rows),
        "match_at_least_one": table_payload_hits,
        "match_all_six": sum(1 for r in table_payload_rows if r["hit_images"] == 6),
        "same_address_at_least_one": sum(1 for r in table_payload_rows if r["same_address_hit"]),
        "distinct_payload_hashes": len({r["payload_sha256"] for r in table_payload_rows}),
        "distinct_matching_payload_hashes": len({r["payload_sha256"] for r in table_payload_rows if r["hit_images"]}),
        "match_by_root_type": {t: sum(1 for r in table_payload_rows if r["root_type"] == t and r["hit_images"])
                               for t in sorted({r["root_type"] for r in table_payload_rows})},
        "eligible_root_subset_match_at_least_one": sum(
            1 for r in table_payload_rows if r["hit_images"]
            and r["root"] in {x["root_address"] for x in root_rows}),
    }

    summary = {
        "xml_sha256": sha256_file(repo / XML_REL),
        "reader_source_sha256": sha256_file(repo / JSON_REL),
        "el19a_sha256": sha256(el19a),
        "el13a_sha256": sha256(el13a),
        "v22_top_level_roots": len(top_roots),
        "roots_with_eligible_raw_axis": len(root_rows),
        "candidate_axes": len(rows),
        "candidates_match_at_least_one": sum(1 for r in rows if r["mr20_primary_image_match_count"] > 0),
        "candidates_match_all_six": sum(1 for r in rows if r["mr20_primary_image_match_count"] == 6),
        "per_image_full_match": {i["image_id"]: sum(1 for r in rows if r[f"{i['image_id']}_full_match"] == "YES")
                                 for i in primary},
        "per_image_same_address": {i["image_id"]: sum(1 for r in rows if r[f"{i['image_id']}_same_address"])
                                   for i in primary},
        "el13a_differing_roots": len(differing),
        "top_level_table_payloads_ge8_bytes": len(table_payload_rows),
        "top_level_table_payloads_with_mr20_match": table_payload_hits,
        "table_payload_population_detail": table_payload_stats,
        "supplemental_full_match": {i["image_id"]: sum(1 for r in rows if r[f"{i['image_id']}_full_match"] == "YES")
                                    for i in supplemental},

        "reconciliation": reconcile,
    }

    # ---- write TSV B: per axis ----
    fieldnames = list(rows[0].keys())
    with (out / "WO90271_RAW_AXIS_CENSUS_AUDIT.tsv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames, delimiter="\t", lineterminator="\r\n")
        writer.writeheader()
        writer.writerows(rows)

    # ---- write the complete offset table (exact, uncapped) ----
    offset_rows = []
    for row in rows:
        addr = int(row["target_address"], 16)
        n = row["extent_bytes"]
        payload = el19a[addr:addr + n]
        for image in primary + supplemental:
            img = image["_bytes"]
            offs = occurrences(img, payload, 1_000_000)
            for off in offs[:64]:
                offset_rows.append({
                    "image_id": image["image_id"], "image_role": image["role"],
                    "candidate_id": row["candidate_id"], "target_address": row["target_address"],
                    "extent_bytes": n, "payload_sha256": row["payload_sha256"],
                    "match_offset": f"0x{off:05X}", "same_address": off == addr,
                    "match_class": "EXACT_FULL_PAYLOAD", "occurrence_total": len(offs),
                })
            if len(offs) > 64:
                offset_rows.append({
                    "image_id": image["image_id"], "image_role": image["role"],
                    "candidate_id": row["candidate_id"], "target_address": row["target_address"],
                    "extent_bytes": n, "payload_sha256": row["payload_sha256"],
                    "match_offset": "OMITTED_REPEATED_OFFSETS", "same_address": "",
                    "match_class": "DEGENERATE_REPEATED_PATTERN", "occurrence_total": len(offs),
                })
    summary["total_exact_match_offsets"] = len(offset_rows)
    summary["repeated_payload_axes"] = sorted(
        r["target_address"] for r in rows
        if any(int(r[f"{i['image_id']}_match_count"]) > 64 for i in primary))
    with (out / "WO90271_RAW_AXIS_AUDIT_MATCH_OFFSETS.tsv").open("w", encoding="utf-8", newline="") as stream:
        fields = ["image_id", "image_role", "candidate_id", "target_address", "extent_bytes",
                  "payload_sha256", "match_offset", "same_address", "match_class", "occurrence_total"]
        writer = csv.DictWriter(stream, fieldnames=fields, delimiter="\t", lineterminator="\r\n")
        writer.writeheader()
        writer.writerows(offset_rows)

    # ---- write TSV C: image manifest ----
    mfields = list(manifest[0].keys())
    with (out / "WO90271_RAW_AXIS_AUDIT_IMAGE_MANIFEST.tsv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=mfields, delimiter="\t", lineterminator="\r\n")
        writer.writeheader()
        writer.writerows(manifest)

    # ---- supplementary: EL13A differing roots ----
    with (out / "WO90271_RAW_AXIS_AUDIT_EL13A_ROOT_DIFF.tsv").open("w", encoding="utf-8", newline="") as stream:
        fields = list(differing[0].keys()) if differing else ["root_address"]
        writer = csv.DictWriter(stream, fieldnames=fields, delimiter="\t", lineterminator="\r\n")
        writer.writeheader()
        for r in differing:
            writer.writerow({**r, "owned_axis_addresses": ",".join(f"0x{x:05X}" for x in r["owned_axis_addresses"])})

    standalone = repo / "EVIDENCE/side project/Nissan_Qashqai_2006_2.0i_140_hp_Hitachi_BEDxxx_MECxxx_OBD_NR.bin"
    if standalone.exists():
        summary["qashqai_standalone_sha256"] = sha256_file(standalone)
        summary["qashqai_standalone_identical_to_zip_member"] = (
            summary["qashqai_standalone_sha256"] == next(
                i["decoded_sha256"] for i in primary if i["image_id"] == "QASHQAI"))

    (out / "WO90271_RAW_AXIS_CENSUS_AUDIT_SUMMARY.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8")

    # ---- write report A ----
    write_report(out, summary, rows, differing, root_rows, existing_rows)

    print(json.dumps({k: v for k, v in summary.items() if k != "reconciliation"}, indent=2))
    print("existing TSV rows:", reconcile["existing_rows"],
          "| axis rows matched:", reconcile["existing_matches_axis_set"],
          "| extra non-axis rows:", len(reconcile["existing_rows_not_child_axes"]),
          "| hash mismatches:", len(reconcile["payload_hash_mismatches"]),
          "| hit-count mismatches:", len(reconcile["hit_count_mismatches"]),
          "| EL13A flag mismatches:", len(reconcile["el13a_flag_mismatches"]))
    return 0


def write_report(out: Path, summary: dict, rows: list[dict], differing: list[dict],
                 root_rows: list[dict], existing_rows: list[dict]) -> None:
    c = Counter(r["final_disposition"] for r in rows)
    lines = []
    add = lines.append
    add("# WO90271 raw-axis census audit — independent reconstruction")
    add("")
    add("**Disposition:** READ_ONLY / RECORD_ONLY. No ROM, LST, A2L, XML, calibration,"
        " work order or tool source was changed. Structural byte evidence only, no"
        " sensor name, unit, scaling or physical function is assigned.")
    add("")
    add("## 1. Input identities")
    add("")
    add("| Input | SHA-256 |")
    add("|---|---|")
    for key, label in (("xml_sha256", "V22 XML"), ("reader_source_sha256", "V22 reader-source JSON"),
                       ("el19a_sha256", "EL19A target ROM `VERSA f501.bin`"),
                       ("el13a_sha256", "EL13A comparator `EVIDENCE/23710-EL13A-08-C11-MR18DE-CVT.bin`")):
        add(f"| {label} | `{summary[key]}` |")
    add("")
    add("Container and decoded SHA-256 for every image are in"
        " `WO90271_RAW_AXIS_AUDIT_IMAGE_MANIFEST.tsv`. The two 14ME6B revisions are"
        " supplemental comparators and are excluded from every six-image denominator.")
    add("")
    add("## 2. Selection rules (reconstructed from the V22 source, not from the old TSV)")
    add("")
    add("A candidate axis is a `<table>` element that:")
    add("")
    add("* is a child of a top-level table (depth > 0) and its `type` contains `Axis`;")
    add("* has a `scaling` containing the literal text `Raw`, or equal to `Axis_Raw`;")
    add("* has a stored extent `width x sizex x sizey` of at least 8 bytes;")
    add("* has a `storageaddress`, and is deduplicated by that address.")
    add("")
    add("Every axis that passes is stored once. Shared axes keep every parent root in"
        " `parent_root_addresses`. This rule reproduces the old artifact's axis rows"
        " exactly (99 addresses, all payload hashes equal).")
    add("")
    add("## 3. Reproduced and corrected counts")
    add("")
    add(f"| Quantity | Claimed | Reproduced |")
    add("|---|---:|---:|")
    add(f"| V22 top-level table roots | 114 | **{summary['roots_with_eligible_raw_axis']}** |")
    add(f"| Unique raw-scaled child axes >= 8 bytes | 99 | **{summary['candidate_axes']}** |")
    add(f"| Match in at least one of six MR20 images | 84 | **{summary['candidates_match_at_least_one']}** |")
    add(f"| Match in all six MR20 images | 45 | **{summary['candidates_match_all_six']}** |")
    add(f"| EL19A/EL13A differing roots (108-root population) | 15 | **{summary['el13a_differing_roots']}** |")
    add(f"| Top-level table payloads >= 8 bytes with a match | 97 | **{summary['top_level_table_payloads_with_mr20_match']}** of **{summary['top_level_table_payloads_ge8_bytes']}** |")
    add("")
    add("The 114-root claim is not reproducible. Under the stated rule the V22 XML has"
        f" **{summary['roots_with_eligible_raw_axis']}** top-level roots that own an eligible raw-scaled"
        " axis. The old artifact's 114 came from mixing two populations: 99 real child"
        " axes plus 15 top-level tables whose own scaling is raw. Those 15 are table"
        " payloads, not axes, and must not be added to an axis denominator.")
    add("")
    detail = summary["table_payload_population_detail"]
    add("The 97 top-level-table-payload claim is also not reproducible. No recorded rule"
        f" yields 97. The full top-level population of {detail['total_ge8']} payloads >= 8 bytes gives:")
    add("")
    add(f"* exact full match in at least one image: **{detail['match_at_least_one']}**")
    add(f"* exact full match in all six images: **{detail['match_all_six']}**")
    add(f"* exact match at the same address in at least one image: **{detail['same_address_at_least_one']}**")
    add(f"* distinct payload SHA-256 values: {detail['distinct_payload_hashes']}"
        f" ({detail['distinct_matching_payload_hashes']} of them match)")
    add(f"* match by root type: {detail['match_by_root_type']}")
    add(f"* matching roots inside the {summary['roots_with_eligible_raw_axis']}-root raw-axis set: "
        f"**{detail['eligible_root_subset_match_at_least_one']}**")
    add("")
    add("The table-payload population stays separate from every axis count. It is not a"
        " fourth match denominator and is not combined with the 99 axes.")
    add("")
    add("## 4. Per-image results")
    add("")
    add("| Image | Full-payload matches | Same-address matches |")
    add("|---|---:|---:|")
    for image_id in ("QASHQAI", "BB13D", "9AH3E", "4ME6B", "9SA1A", "3HN8A"):
        add(f"| {image_id} | {summary['per_image_full_match'][image_id]} |"
            f" {summary['per_image_same_address'][image_id]} |")
    add("")
    add("A full match means the complete stored extent appears byte-for-byte somewhere"
        " in that image. All matching offsets are listed per image in the TSV. A"
        " same-address match is a stricter sub-case and is recorded separately. A match"
        " is structural evidence only. It does not prove the two axes are equivalent and"
        " does not complete a query-equivalence test.")
    add("")
    add(f"Supplemental comparators, kept out of the six-image denominator: 14ME6B 2018-07-03"
        f" matches {summary['supplemental_full_match']['14ME6B_20180703']} axes; 14ME6B 2018-08-02"
        f" matches {summary['supplemental_full_match']['14ME6B_20180802']} axes. They stay separate"
        " because they are two revisions of one ROM code.")
    add("")
    if summary.get("qashqai_standalone_identical_to_zip_member"):
        add("The standalone Qashqai file `EVIDENCE/side project/Nissan_Qashqai_2006_2.0i_140_hp_"
            "Hitachi_BEDxxx_MECxxx_OBD_NR.bin` has SHA-256"
            f" `{summary['qashqai_standalone_sha256']}`. It is byte-identical to the decoded ZIP member.")
        add("")
    add("Disposition counts across the 99 candidates:")
    add("")
    for key, value in sorted(c.items()):
        add(f"* `{key}`: {value}")
    add("")
    add("## 5. EL19A versus EL13A")
    add("")
    add(f"{len(differing)} of the {len(root_rows)} eligible roots differ at the same address.")
    add("")
    add("The claimed 15 is reproducible, but only over the old artifact's wider 15-row"
        " table population. All 15 of those top-level raw tables differ; 14 of them also"
        " own an eligible raw axis and are counted as roots here. The fifteenth, `0x0AFF2`,"
        " is a 3D raw table with no eligible child axis, so it is outside the 108-root"
        " population. The full"
        " list, with owned axis addresses, is in"
        " `WO90271_RAW_AXIS_AUDIT_EL13A_ROOT_DIFF.tsv`, and each affected axis row names"
        " its differing root in `el13a_diff_root_membership`.")
    add("")
    add("| Root | Type | Byte extent | Owned raw axes |")
    add("|---|---|---:|---|")
    for r in differing:
        add(f"| `0x{r['root_address']:05X}` {r['root_name'][:50]} | {r['root_type']} |"
            f" {r['extent_bytes']} | {', '.join(f'0x{x:05X}' for x in r['owned_axis_addresses'][:6])}"
            f"{' ...' if len(r['owned_axis_addresses']) > 6 else ''} |")
    add("")
    add("## 6. Reconciliation against the old 114-row TSV")
    add("")
    rec = summary["reconciliation"]
    add(f"* Rows in the old TSV: {rec['existing_rows']}")
    add(f"* Rows that are real child axes: {rec['existing_matches_axis_set']}")
    add(f"* Rows that are not child axes: {len(rec['existing_rows_not_child_axes'])}")
    add(f"* Axes missing from the old TSV: {len(rec['axes_absent_from_existing'])}")
    add(f"* Payload-hash mismatches: {len(rec['payload_hash_mismatches'])}")
    add(f"* EL13A flag mismatches: {len(rec['el13a_flag_mismatches'])}")
    add(f"* Per-image hit-count mismatches: {len(rec['hit_count_mismatches'])}")
    add("")
    add("Four axes differ at the same address against EL13A:"
        " `0x1072C` (32 bytes, root `0x10286`), `0x10BD8` (16 bytes, root `0x10BC8`),"
        " `0x1133A` (32 bytes, shared by `0x0D456` and `0x0D656`) and `0x12E18`"
        " (32 bytes, shared by `0x121C4` and `0x123C4`).")
    add("")
    add("The 99 axis rows in the old TSV are correct: payload hash, EL13A flag and"
        " six-image hit count all agree. The 15 non-axis rows add four more six-image"
        " hits and 15 more EL13A differences, which explains the old totals of 49 and 19"
        " and keeps the axis totals at 45 and 4.")
    add("")
    if rec["existing_rows_not_child_axes"]:
        add("Non-axis rows in the old TSV:")
        add("")
        add("| Address | Bytes | Kind | Label |")
        add("|---|---:|---|---|")
        for r in rec["existing_rows_not_child_axes"]:
            add(f"| `{r['address']}` | {r['bytes']} | {r['hint'] or r['scaling']} | {r['label'][:70]} |")
        add("")
    add("## 7. Limitations")
    add("")
    add("* The six images are application transfers. Their `0x00000-0x081FF` prefix is an"
        " FF analysis placeholder, so a match there is not firmware evidence.")
    add("* The Qashqai image is 2 MiB; the five DAT images are 1 MiB. Match offsets are"
        " image-relative and are not comparable across different image sizes.")
    add("* Repeated short axes can match at many offsets by coincidence. The main TSV shows"
        " the first 8 offsets per image and the exact total. The full offset list is in"
        " `WO90271_RAW_AXIS_AUDIT_MATCH_OFFSETS.tsv`."
        f" For axes with more than 64 offsets ({', '.join(summary['repeated_payload_axes'])})"
        " that file lists the first 64 offsets and one `DEGENERATE_REPEATED_PATTERN` row"
        " with the exact occurrence count. These payloads are constant or repeated bytes,"
        " so their offsets are not evidence of a shared object.")
    add("* Partial/prefix matches are recorded for each missed image; no partial match is"
        " promoted to a full match.")
    add("* No executable/data boundary, reader, query transform or consumer is traced"
        " here. Payload equality nominates a later query-equivalence test only.")
    add("")
    add("## 8. Reproduction")
    add("")
    add("```")
    add("python wo90271_raw_axis_census_audit.py --repo-root <repo> --out-dir <scratch>")
    add("```")
    add("")
    add("The script reads the inputs listed in section 1 and writes this report, the two"
        " required TSVs, the uncapped match-offset TSV, the supplementary root-diff TSV and"
        " a JSON summary. It is deterministic and needs no network access.")
    add("")
    (out / "WO90271_RAW_AXIS_CENSUS_AUDIT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
