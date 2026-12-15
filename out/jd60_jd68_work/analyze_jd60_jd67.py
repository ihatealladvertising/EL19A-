#!/usr/bin/env python3
"""Read-only WO90290 analysis script for E1JD60D..E1JD67D inside bins.zip."""
from __future__ import annotations

import csv
import hashlib
import json
import struct
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path("/app/applet")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import sh705x_rom_loader as loader
import sh7058_cross_rom_scanner as scanner
from sh705x_semantic_context import extract_binary_function_contexts

COHORT = [
    ("JD60", "E1JD60D.dat", "MT",  "2WD", "VDC_ON",  "J10_MR20DE_MT_2WD_VDC_ASCD",
     "bbb9408c33a1fea4f1f2378372d6d48b75f67428cf61935ee78a9a6112b26330",
     "7af167c5d0aac16e2c0d8714bea51c3d4d481cfa21a095bf2f364a96e4034c5d"),
    ("JD61", "E1JD61D.dat", "MT",  "2WD", "VDC_OFF", "J10_MR20DE_MT_2WD_ASCD",
     "13207db06d1da8517ec8982306242350f6eb91a1adc5935fc5b265a56b4f4ed9",
     "3eb5f83df2dfe93910bddebaefa9a232fe9211b9d6aa387794cd66d8758859fc"),
    ("JD62", "E1JD62D.dat", "CVT", "2WD", "VDC_ON",  "J10_MR20DE_CVT_2WD_VDC_ASCD",
     "0cd818593b88eccd642d89df11d520989a3485b408da88afce82e532274dc9a8",
     "4ece77960076f477495d92cde115a2a544546975793a48873cf6af91fc6ed79a"),
    ("JD63", "E1JD63D.dat", "CVT", "2WD", "VDC_OFF", "J10_MR20DE_CVT_2WD_ASCD",
     "cda229b55bcd00617b84003a24987102775e7fe48aa0a4df796a135e03c6f832",
     "db45f370e69c208480dc1df2c7157b104b01bf881a4a677acf6a83f91938ca61"),
    ("JD64", "E1JD64D.dat", "MT",  "4WD", "VDC_ON",  "J10_MR20DE_MT_4WD_VDC_ASCD",
     "b1dc5f549f5a9c9e6a82bc5ca12e34f54fd026a182f6c3e42d651b95ce0268ed",
     "2c3254770bf6b5ad22e09abadba06f1c69620f59b23e29e3034eed620100cb29"),
    ("JD65", "E1JD65D.dat", "MT",  "4WD", "VDC_OFF", "J10_MR20DE_MT_4WD_ASCD",
     "d8bd791eca34fafa5955024b1e84931c5ab927895b513ebdda86d084282f919d",
     "eba34eb5ceb1b11934fa7231c46834baf8bb96e7818bc20adde7cf17fd96b19a"),
    ("JD66", "E1JD66D.dat", "CVT", "4WD", "VDC_ON",  "J10_MR20DE_CVT_4WD_VDC_ASCD",
     "002b41882e58c6542732d5528fd7bb6385a809c99ac93d97315a59a0529e3ce0",
     "b7d479335843e353dcd0635ddca1fe73b46690b6f2caf27936d9345c228fead0"),
    ("JD67", "E1JD67D.dat", "CVT", "4WD", "VDC_OFF", "J10_MR20DE_CVT_4WD_ASCD",
     "63d0f97539267e3b67372c63515170e947b547339892faa5ea7c7e4091aa5c76",
     "c25834d673dfa5a946eb9025062ac49cfb6afed6b9c458442a95b88786f6e136"),
]

VDC_PAIRS = [(0, 1), (2, 3), (4, 5), (6, 7)]
TRANS_PAIRS = [(0, 2), (1, 3), (4, 6), (5, 7)]
DRIVE_PAIRS = [(0, 4), (1, 5), (2, 6), (3, 7)]


def classify_values(vals: list) -> str:
    if len(set(vals)) == 1:
        return "ALL_8_IDENTICAL"
    vdc_diff = any(vals[a] != vals[b] for a, b in VDC_PAIRS)
    tr_diff = any(vals[a] != vals[b] for a, b in TRANS_PAIRS)
    dr_diff = any(vals[a] != vals[b] for a, b in DRIVE_PAIRS)

    if vdc_diff and not tr_diff and not dr_diff:
        return "PURE_VDC"
    if tr_diff and not vdc_diff and not dr_diff:
        return "PURE_MT_VS_CVT"
    if dr_diff and not vdc_diff and not tr_diff:
        return "PURE_2WD_VS_4WD"
    active = []
    if vdc_diff:
        active.append("VDC")
    if tr_diff:
        active.append("MT_CVT")
    if dr_diff:
        active.append("2WD_4WD")
    if len(set(vals)) == 8:
        return "ALL_8_DISTINCT_OR_PER_IMAGE"
    cnt = Counter(vals)
    if len(cnt) == 2 and 1 in cnt.values():
        uniq_idx = [i for i, v in enumerate(vals) if cnt[v] == 1][0]
        return f"UNIQUE_{COHORT[uniq_idx][0]}"
    return "MULTI_FACTOR_" + "+".join(active)


def _find_sh7055_layout(rom: bytes, helpers: dict, calls: list) -> dict:
    # Check standard Nissan SH7055 header/FID tokens, vector table, calibration area, code bounds
    vecs = [struct.unpack_from(">I", rom, off)[0] for off in range(0, 64, 4)]
    min_helper = min(helpers)
    max_helper = max(helpers)
    res_tbls = [c["table"] for c in calls if c.get("table") is not None]
    min_tbl = min(res_tbls)
    max_tbl = max(res_tbls)
    min_call = min(c["call_pc"] for c in calls)
    max_call = max(c["call_pc"] for c in calls)
    # Find FID token / loader token
    fid_off = rom.find(b"4CMCB1PD")
    ldr_off = rom.find(b"LOADER40")
    # Find trailing 0xFF padding at end of 512 KiB
    ff_tail = len(rom)
    while ff_tail > 0 and rom[ff_tail - 1] == 0xFF:
        ff_tail -= 1
    return {
        "reset_pc": f"0x{vecs[0]:08X}",
        "reset_sp": f"0x{vecs[1]:08X}",
        "min_helper": f"0x{min_helper:05X}",
        "max_helper": f"0x{max_helper:05X}",
        "min_resolved_table": f"0x{min_tbl:05X}",
        "max_resolved_table": f"0x{max_tbl:05X}",
        "min_call_pc": f"0x{min_call:05X}",
        "max_call_pc": f"0x{max_call:05X}",
        "fid_offset": f"0x{fid_off:05X}" if fid_off >= 0 else None,
        "loader_offset": f"0x{ldr_off:05X}" if ldr_off >= 0 else None,
        "active_end": ff_tail,
        "active_end_hex": f"0x{ff_tail:05X}",
    }


def main() -> None:
    out_dir = ROOT / "out/jd60_jd68_work"
    out_dir.mkdir(parents=True, exist_ok=True)

    roms: list[bytes] = []
    scans: list[dict] = []
    func_maps: list[dict] = []
    pool_maps: list[set] = []
    helpers_list: list[dict] = []
    calls_list: list[list] = []

    with zipfile.ZipFile(ROOT / "bins.zip") as zf:
        for tag, fname, trans, drv, vdc, app_str, exp_src, exp_dec in COHORT:
            raw_dat = zf.read(fname)
            src_sha = hashlib.sha256(raw_dat).hexdigest()
            assert src_sha == exp_src, f"src mismatch {fname}: {src_sha}"
            dec = loader.load_dat_bytes(raw_dat)
            dec_sha = hashlib.sha256(dec).hexdigest()
            assert dec_sha == exp_dec, f"dec mismatch {fname}: {dec_sha}"
            assert len(dec) == 0x80000
            roms.append(dec)

            helpers = scanner.discover_helpers(dec)
            calls = scanner.extract_calls(dec, helpers)
            scan = scanner.build_scan_export(fname, dec, helpers, calls, None, None)
            scans.append(scan)
            helpers_list.append(helpers)
            calls_list.append(calls)
            fctxs, pools = extract_binary_function_contexts(dec, helpers=helpers)
            func_maps.append(fctxs)
            pool_maps.append(pools)

    layout0 = _find_sh7055_layout(roms[0], helpers_list[0], calls_list[0])
    print("SH7055 layout (JD60):", json.dumps(layout0, indent=2))

    # 1. Pairwise diff counts
    pairwise = {}
    for i in range(8):
        for j in range(8):
            pairwise[(i, j)] = sum(1 for a, b in zip(roms[i], roms[j]) if a != b)

    # 2. Classify every byte offset
    offset_classes = [classify_values([r[off] for r in roms]) for off in range(0x80000)]
    cls_counts = Counter(offset_classes)

    diff_offsets = [off for off, c in enumerate(offset_classes) if c != "ALL_8_IDENTICAL"]
    print(f"\nTotal diff offsets: {len(diff_offsets)} (min=0x{min(diff_offsets):05X}, max=0x{max(diff_offsets):05X})")

    # Bucket diff offsets by coarse address region
    region_diffs = Counter()
    for off in diff_offsets:
        if off < 0x1000:
            region_diffs["0x00000..0x00FFF (vectors/boot)"] += 1
        elif off < 0x6600:
            region_diffs["0x01000..0x065FF (low code / helpers)"] += 1
        elif off < 0xD000:
            region_diffs["0x06600..0x0CFFF (calibration/data/FID region)"] += 1
        elif off < 0x11000:
            region_diffs["0x0D000..0x10FFF (mid data/code transition)"] += 1
        else:
            region_diffs["0x11000..0x7FFFF (high executable code/pools/checksum)"] += 1
    print("Diff offsets by region:")
    for k, v in sorted(region_diffs.items()):
        print(f"  {k}: {v} B")

    # Print exact DIFF byte spans >= 0x10000 or < 0x06600!
    print("\nDiff offsets OUTSIDE [0x06600..0x0D000):")
    out_cal = [off for off in diff_offsets if off < 0x6600 or off >= 0xD000]
    for off in out_cal[:60]:
        vals = " ".join(f"{COHORT[i][0]}={roms[i][off]:02X}" for i in range(8))
        print(f"  0x{off:05X} ({offset_classes[off]}): {vals}")
    if len(out_cal) > 60:
        print(f"  ... ({len(out_cal)} total)")

    # Print ASCII/hex around FID & trailing checksums
    fid_off = roms[0].find(b"4CMCB1PD")
    if fid_off >= 0:
        print(f"\nAround FID 0x{fid_off:05X}:")
        for i in range(8):
            print(f"  {COHORT[i][0]}: {roms[i][fid_off-16:fid_off+32].hex()} | {''.join(chr(b) if 32<=b<127 else '.' for b in roms[i][fid_off-16:fid_off+32])}")

    # Build contiguous runs
    exact_runs = []
    cur_s = 0
    cur_c = offset_classes[0]
    for off in range(1, 0x80000):
        if offset_classes[off] != cur_c:
            exact_runs.append((cur_s, off, off - cur_s, cur_c))
            cur_s = off
            cur_c = offset_classes[off]
    exact_runs.append((cur_s, 0x80000, 0x80000 - cur_s, cur_c))

    # Also build merged binary runs (merging identical gaps <= 8 bytes inside DIFF blocks? No, keep exact AND show cluster windows!)
    binary_runs = []
    cur_s = 0
    cur_d = offset_classes[0] != "ALL_8_IDENTICAL"
    for off in range(1, 0x80000):
        d = offset_classes[off] != "ALL_8_IDENTICAL"
        if d != cur_d:
            binary_runs.append((cur_s, off, off - cur_s, "DIFF" if cur_d else "IDENTICAL_ALL_8"))
            cur_s = off
            cur_d = d
    binary_runs.append((cur_s, 0x80000, 0x80000 - cur_s, "DIFF" if cur_d else "IDENTICAL_ALL_8"))

    # Cluster diff offsets within 64 bytes to see macro changed blocks cleanly
    diff_clusters = []
    if diff_offsets:
        cs = ce = diff_offsets[0]
        for off in diff_offsets[1:]:
            if off - ce <= 64:
                ce = off
            else:
                diff_clusters.append((cs, ce + 1))
                cs = ce = off
        diff_clusters.append((cs, ce + 1))
    print(f"\nMacro diff clusters (gap <= 64 B): {len(diff_clusters)}")
    for cs, ce in diff_clusters:
        sub_cls = Counter(offset_classes[off] for off in range(cs, ce) if offset_classes[off] != "ALL_8_IDENTICAL")
        n_diff = sum(sub_cls.values())
        print(f"  0x{cs:05X}..0x{ce:05X} (span={ce-cs:4d} B, diff={n_diff:4d} B): {dict(sub_cls)}")

    # 3. Function comparison (all 1011 extracted prologues, distinguishing code region >= 0x10000 vs < 0x10000)
    all_fn_addrs = sorted({a for fm in func_maps for a in fm})
    fn_rows = []
    for addr in all_fn_addrs:
        present = [addr in fm for fm in func_maps]
        ends = [fm[addr]["end_pc"] if addr in fm else None for fm in func_maps]
        byte_shas = [
            hashlib.sha256(roms[i][addr : fm[addr]["end_pc"]]).hexdigest() if addr in fm else "ABSENT"
            for i, fm in enumerate(func_maps)
        ]
        shape_shas = [
            fm[addr]["code_shape_sha256"] if addr in fm else "ABSENT"
            for fm in func_maps
        ]
        cls_raw = classify_values(byte_shas)
        cls_shape = classify_values(shape_shas)
        blen = func_maps[0][addr]["byte_length"] if addr in func_maps[0] else next(fm[addr]["byte_length"] for fm in func_maps if addr in fm)
        zone = "LOW_BOOT_OR_CAL_FALSE_PROLOGUE" if (0x6600 <= addr < 0xD000) else ("HIGH_CODE" if addr >= 0x10000 else "LOW_CODE")
        row = {
            "func_addr": f"0x{addr:05X}",
            "end_pc": f"0x{ends[0]:05X}" if ends[0] is not None else "",
            "byte_length": blen,
            "region_zone": zone,
            "present_count": sum(present),
            "raw_byte_class": cls_raw,
            "code_shape_class": cls_shape,
            "unique_raw_hashes": len(set(byte_shas)),
            "unique_shape_hashes": len(set(shape_shas)),
        }
        for i, (tag, *_rest) in enumerate(COHORT):
            row[f"{tag}_raw_sha256"] = byte_shas[i]
            row[f"{tag}_shape_sha256"] = shape_shas[i]
        fn_rows.append(row)

    # 4. Table candidate crosswalk (scanner 255/291 tables)
    # Wait: why did scan['tables'] have 255 tables while WO90290 mentions 291 discovered / 253 nontrivial? Let's check!
    tbl_maps = [{t["table"]: t for t in s["tables"]} for s in scans]
    all_tbl_addrs = sorted({a for tm in tbl_maps for a in tm})
    print(f"\nScanner tables count per image: {[len(tm) for tm in tbl_maps]}")
    nontriv_counts = [
        sum(1 for t in s["tables"] if any(g.get("distinct_byte_values", 0) > 2 for g in t.get("geometry_variants", [])))
        for s in scans
    ]
    print(f"Scanner tables with distinct_byte_values > 2: {nontriv_counts}")
    # Also count total call sites & unique call PCs
    for i, calls in enumerate(calls_list):
        res = [c for c in calls if c.get("table") is not None]
        print(f"  {COHORT[i][0]}: total_calls={len(calls)} resolved={len(res)} uniq_call_pcs={len({c['call_pc'] for c in calls})}")

    tbl_rows = []
    tbl_cls_counts = Counter()
    for taddr in all_tbl_addrs:
        entries = [tm.get(taddr) for tm in tbl_maps]
        ref = next(e for e in entries if e is not None)
        gv = (ref.get("geometry_variants") or [{}])[0]
        kind = gv.get("helper_kind") or (ref.get("helper_kinds") or [""])[0]
        etype = gv.get("element_type", "")
        d1 = gv.get("dim1", 0)
        d2 = gv.get("dim2", 0)
        blen = gv.get("byte_length", 0)
        max_dist = max((g.get("distinct_byte_values", 0) for e in entries if e for g in e.get("geometry_variants", [])), default=0)
        nontriv = max_dist > 2

        payload_shas = [
            hashlib.sha256(roms[i][taddr : taddr + blen]).hexdigest() if (entries[i] is not None and blen) else "ABSENT"
            for i in range(8)
        ]
        call_pc_sigs = [
            ",".join(f"0x{x:05X}" for x in entries[i].get("call_pcs", [])) if entries[i] else "ABSENT"
            for i in range(8)
        ]
        ax1_sigs = [
            ",".join(f"0x{a['address']:05X}" for a in entries[i].get("axis1_variants", [])) if entries[i] else ""
            for i in range(8)
        ]
        ax2_sigs = [
            ",".join(f"0x{a['address']:05X}" for a in entries[i].get("axis2_variants", [])) if entries[i] else ""
            for i in range(8)
        ]
        ax1_shas = [
            "|".join(a.get("sha256", "") for a in entries[i].get("axis1_variants", [])) if entries[i] else ""
            for i in range(8)
        ]
        ax2_shas = [
            "|".join(a.get("sha256", "") for a in entries[i].get("axis2_variants", [])) if entries[i] else ""
            for i in range(8)
        ]
        geom_sigs = [
            f"{(entries[i].get('geometry_variants') or [{}])[0].get('helper_kind')}|{(entries[i].get('geometry_variants') or [{}])[0].get('element_type')}|{(entries[i].get('geometry_variants') or [{}])[0].get('dim1')}x{(entries[i].get('geometry_variants') or [{}])[0].get('dim2')}" if entries[i] else "ABSENT"
            for i in range(8)
        ]
        p_cls = classify_values(payload_shas)
        c_cls = classify_values(call_pc_sigs)
        a1_cls = classify_values(ax1_shas) if any(ax1_shas) else "NO_AXIS1"
        a2_cls = classify_values(ax2_shas) if any(ax2_shas) else "NO_AXIS2"
        tbl_cls_counts[(p_cls, nontriv)] += 1

        row = {
            "address_hex": f"0x{taddr:05X}",
            "end_exclusive_hex": f"0x{taddr+blen:05X}",
            "helper_addresses": ",".join(f"0x{h:05X}" for h in ref.get("helper_addresses", [])),
            "kind": kind,
            "elem_type": etype,
            "dim1": d1,
            "dim2": d2,
            "byte_length": blen,
            "nontrivial_gt2_distinct_bytes": "true" if nontriv else "false",
            "geometry_conflict": "true" if any(e and e.get("geometry_conflict") for e in entries) else "false",
            "geometry_invariant_all_8": "true" if len(set(geom_sigs)) == 1 else "false",
            "payload_factor_class": p_cls,
            "axis1_payload_factor_class": a1_cls,
            "axis2_payload_factor_class": a2_cls,
            "call_pcs_factor_class": c_cls,
            "unique_payload_hashes": len(set(payload_shas)),
            "axis1_addrs": ax1_sigs[0],
            "axis2_addrs": ax2_sigs[0],
            "call_pcs": call_pc_sigs[0],
        }
        for i, (tag, *_rest) in enumerate(COHORT):
            row[f"{tag}_payload_sha256"] = payload_shas[i]
        tbl_rows.append(row)

    print("Table payload classes (class, nontrivial):", dict(tbl_cls_counts))
    changed_tbls = [r for r in tbl_rows if r["payload_factor_class"] != "ALL_8_IDENTICAL"]
    print(f"Changed tables ({len(changed_tbls)}):")
    for r in changed_tbls:
        print(f"  {r['address_hex']}..{r['end_exclusive_hex']} {r['kind']} {r['elem_type']} {r['dim1']}x{r['dim2']} ({r['byte_length']} B): {r['payload_factor_class']} uniq={r['unique_payload_hashes']} ax1={r['axis1_payload_factor_class']} ax2={r['axis2_payload_factor_class']}")

    # Check if any axis itself differs across the 8 images even when table payload was identical!
    changed_axes_only = [r for r in tbl_rows if r["payload_factor_class"] == "ALL_8_IDENTICAL" and (r["axis1_payload_factor_class"] not in ("ALL_8_IDENTICAL", "NO_AXIS1") or r["axis2_payload_factor_class"] not in ("ALL_8_IDENTICAL", "NO_AXIS2"))]
    print(f"Tables with identical root payload but changed axis ({len(changed_axes_only)}):")
    for r in changed_axes_only:
        print(f"  {r['address_hex']}: ax1={r['axis1_addrs']} ({r['axis1_payload_factor_class']}), ax2={r['axis2_addrs']} ({r['axis2_payload_factor_class']})")

    # Write final candidate TSVs in out_dir AND inspect!
    with (out_dir / "jd60_jd67_byte_runs.tsv").open("w", encoding="utf-8", newline="") as f:
        cols = ["start_hex", "end_exclusive_hex", "byte_length", "binary_status", "factor_class", "region_zone", "sample_bytes_hex"]
        w = csv.DictWriter(f, fieldnames=cols, delimiter="\t", lineterminator="\n")
        w.writeheader()
        for s, e, n, cls in exact_runs:
            if s < 0x1000:
                zone = "vectors_boot"
            elif s < 0x6600:
                zone = "low_code_and_helpers"
            elif s < 0xD000:
                zone = "calibration_and_fid_region"
            elif s < 0x11000:
                zone = "mid_data_code_transition"
            else:
                zone = "high_executable_code_and_pools"
            samp = ";".join(f"{COHORT[i][0]}={roms[i][s:min(e,s+8)].hex()}" for i in range(8)) if cls != "ALL_8_IDENTICAL" else roms[0][s:min(e,s+8)].hex()
            w.writerow({
                "start_hex": f"0x{s:05X}",
                "end_exclusive_hex": f"0x{e:05X}",
                "byte_length": n,
                "binary_status": "IDENTICAL_ALL_8" if cls == "ALL_8_IDENTICAL" else "DIFF",
                "factor_class": cls,
                "region_zone": zone,
                "sample_bytes_hex": samp,
            })

    with (out_dir / "jd60_jd67_table_crosswalk.tsv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(tbl_rows[0].keys()), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(tbl_rows)

    with (out_dir / "jd60_jd67_function_identity.tsv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(fn_rows[0].keys()), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(fn_rows)

    summary = {
        "layout0": layout0,
        "pairwise_diffs": {f"{COHORT[i][0]}_vs_{COHORT[j][0]}": pairwise[(i, j)] for i in range(8) for j in range(i + 1, 8)},
        "offset_classes": dict(cls_counts),
        "region_diffs": dict(region_diffs),
        "diff_clusters": [
            {
                "start": f"0x{cs:05X}",
                "end": f"0x{ce:05X}",
                "span_bytes": ce - cs,
                "diff_bytes": sum(1 for off in range(cs, ce) if offset_classes[off] != "ALL_8_IDENTICAL"),
                "classes": dict(Counter(offset_classes[off] for off in range(cs, ce) if offset_classes[off] != "ALL_8_IDENTICAL")),
            }
            for cs, ce in diff_clusters
        ],
        "table_counts_per_image": [len(tm) for tm in tbl_maps],
        "changed_tables_count": len(changed_tbls),
        "changed_axes_only_count": len(changed_axes_only),
        "function_count_union": len(all_fn_addrs),
        "function_count_intersection": len(set.intersection(*(set(fm.keys()) for fm in func_maps))),
    }
    (out_dir / "jd60_jd67_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
