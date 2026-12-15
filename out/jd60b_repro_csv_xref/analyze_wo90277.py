#!/usr/bin/env python3
"""Read-only deep extractor for WO90277 Sections A-H and Priority 3."""

from __future__ import annotations

import csv
import gzip
import hashlib
import json
import pathlib
import re
import zipfile
from collections import Counter, defaultdict

ROOT = pathlib.Path("/app/applet") if pathlib.Path("/app/applet/CONTROL").exists() else pathlib.Path(__file__).resolve().parent.parent.parent
EVID = ROOT / "EVIDENCE"
IDX = EVID / "NISSAN_ROM_FAMILY_INDEX"
OUT = ROOT / "out" / "jd60b_repro_csv_xref"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_tsv(path: pathlib.Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", errors="replace", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def inspect_jd60b_binary() -> dict:
    p = ROOT / "23701JD60B.bin"
    raw = p.read_bytes()
    size = len(raw)
    sha = sha256_bytes(raw)
    md5 = hashlib.md5(raw).hexdigest()

    # Parse Consult-style KWP2000 addressed records starting at offset 0:
    # Check record 0 (length 37: 0x25) and records starting with B8 15 F1 34 82 ...
    pos = 0
    rec_idx = 0
    segments = []
    short_records = []
    bad_frames = []
    covered_bytes = 0
    min_addr = None
    max_end = 0
    payload_concat = bytearray()
    record_types = Counter()
    sum_fails = 0

    cur_seg_start = None
    cur_seg_end = None
    cur_seg_recs = 0
    seg_list = []

    while pos < size:
        b0 = raw[pos]
        if rec_idx == 0 and b0 == 0xA1:
            rlen = 37
            rec = raw[pos : pos + rlen]
            pos += rlen
            rec_idx += 1
            header_hex = rec.hex()
            continue

        # Standard frame starts with b8 15 f1 34 82 (or b0 length tag? Check exact frame structure)
        # Inspect byte 0 low 6 bits vs fixed length? Wait: out/jd60b_phase4_startup/REPORT.md says
        # max payload 48, record length = data + 12 bytes (max 60).
        # Let's check: b0 & 0x3f = 0x38 = 56? Wait: 60 - 12 = 48.
        # In KWP2000 addressed write frame: header bytes [0..10] + addr(4? or 3?) + checksum(1).
        # Let's inspect raw frame structure directly!
        if raw[pos + 1 : pos + 5] == b"\x15\xf1\x34\x82":
            # Look at payload size from (b0 - 0x80) or verify next marker!
            # Wait: let's inspect raw[pos:pos+64] on the first and short records!
            if b0 >= 0x80:
                body_and_tail = b0 & 0x3F  # for 0xb8, 0x38 = 56; total = 56 + 4? No, let's check:
                # Try finding exact record length
                # For 0xb8: b8 15 f1 34 82 -> byte 0 = 0xb8 (bit7=1, 0x38=56?), byte1=0x15, ...
                # Wait: (b0 - 0x88) + 12? If b0=0xb8, b0-0x88=0x30=48! 48+12=60!
                # Let's verify using actual byte offsets!
                pass
        break

    # Better: find all positions of b'\x15\xf1\x34\x82' - 1 to inspect exact framing rules without guessing
    marker_offsets = []
    search_pos = 0
    while True:
        idx = raw.find(b"\x15\xf1\x34\x82", search_pos)
        if idx == -1:
            break
        if idx > 0:
            marker_offsets.append(idx - 1)
        search_pos = idx + 1

    # Check record lengths between consecutive markers and final record
    lens_counter = Counter()
    b0_counter = Counter()
    type_letters = Counter()
    addr_list = []
    for i, off in enumerate(marker_offsets):
        nxt = marker_offsets[i + 1] if i + 1 < len(marker_offsets) else size
        rlen = nxt - off
        rec = raw[off:nxt]
        b0 = rec[0]
        b0_counter[hex(b0)] += 1
        lens_counter[rlen] += 1
        # Look at header bytes: rec[0:12] and tail rec[-1:]
        # Test formula: dlen = rlen - 12; checksum at rec[-1]
        # Let's check first record bytes and any short record
        if len(short_records) < 15 and rlen != 60:
            short_records.append((i, off, rlen, hex(b0), rec[:14].hex(), rec[-4:].hex()))
        type_letters[chr(rec[5]) if 32 <= rec[5] < 127 else hex(rec[5])] += 1
        # Check address bytes: rec[6:10] or rec[7:11]? Look at JD60B span 0x480000..0x87C9E4
        if len(rec) >= 12:
            a_6_10 = int.from_bytes(rec[6:10], "big")
            a_7_11 = int.from_bytes(rec[7:11], "big")
            a_8_11 = int.from_bytes(rec[8:11], "big")
            addr_list.append((off, rlen, b0, a_6_10, a_7_11, a_8_11, rec[:14].hex()))

    first_3 = [addr_list[j] for j in range(min(3, len(addr_list)))]
    last_3 = [addr_list[j] for j in range(max(0, len(addr_list) - 3), len(addr_list))]

    # Check ERCOSEK, MPC555, CA3M04503M04500, JD60B, 4BEJD500
    # Reconstruct segments using exact address offset verified from first_3:
    # Let's verify in report once printed, plus inspect raw strings.
    strings_found = {}
    for s in [b"JD60B", b"4BEJD500", b"ERCOSEK", b"MPC555", b"CA3M04503M04500", b"SH705", b"DATABASE", b"LOADER"]:
        offs = []
        sp = 0
        while True:
            ix = raw.find(s, sp)
            if ix == -1:
                break
            offs.append(hex(ix))
            sp = ix + 1
        strings_found[s.decode("ascii")] = offs

    # Also check concatenated payload after skipping 11-byte header + 1-byte checksum (or 11..rlen-1)
    # Wait: let's check both 11:-1 and verify segments!
    # We'll print first_3 and last_3 and short_records to see exact layout.
    return {
        "path": str(p),
        "size": size,
        "sha256": sha,
        "md5": md5,
        "header0_hex": raw[:37].hex(),
        "marker_count": len(marker_offsets),
        "first_marker_offset": marker_offsets[0] if marker_offsets else None,
        "last_marker_offset": marker_offsets[-1] if marker_offsets else None,
        "tail_after_last_marker": size - marker_offsets[-1] if marker_offsets else None,
        "rlen_distribution": dict(sorted(lens_counter.items())),
        "b0_distribution": dict(b0_counter.most_common()),
        "byte5_distribution": dict(type_letters.most_common()),
        "first_3_records": first_3,
        "last_3_records": last_3,
        "short_records_sample": short_records,
        "strings_found": strings_found,
    }


def check_manifests() -> dict:
    results = {}
    for name in ["jd60b_phase3_memmap", "jd60b_phase4_startup"]:
        d = ROOT / "out" / name
        mp = d / "MANIFEST.sha256"
        if not mp.exists():
            results[name] = {"exists": False}
            continue
        ok = 0
        missing = 0
        mismatch = 0
        details = []
        for line in mp.read_text(encoding="utf-8", errors="replace").splitlines():
            if not line.strip():
                continue
            parts = line.split(None, 1)
            if len(parts) != 2:
                continue
            expected_h, rel = parts[0].strip(), parts[1].strip().lstrip("*")
            fp = d / rel
            if not fp.exists():
                missing += 1
                if len(details) < 10:
                    details.append(f"MISSING:{rel}")
            else:
                actual_h = sha256_bytes(fp.read_bytes())
                if actual_h == expected_h:
                    ok += 1
                else:
                    mismatch += 1
                    if len(details) < 10:
                        details.append(f"MISMATCH:{rel}")
        results[name] = {"exists": True, "ok": ok, "missing": missing, "mismatch": mismatch, "sample_issues": details}
    return results


def main() -> None:
    print("Inspecting 23701JD60B.bin...")
    jd60b_info = inspect_jd60b_binary()
    manifests_info = check_manifests()

    print("Loading core registers...")
    scan_sources = read_tsv(IDX / "nissan_rom_scan_sources.tsv")
    image_index = read_tsv(IDX / "nissan_rom_image_index.tsv")
    profiles = read_tsv(IDX / "nissan_rom_structural_profiles.tsv")
    id_links = read_tsv(IDX / "nissan_rom_identifier_links.tsv")
    ext_claims = read_tsv(IDX / "nissan_external_catalogue_claims.tsv")
    fid_reg = read_tsv(IDX / "nissan_ecu_firmware_identifier_register.tsv")
    dat_arch = read_tsv(IDX / "SH7058_DAT_ARCHIVE_INVENTORY_2026-12-02.tsv")
    c11_crosswalk = read_tsv(IDX / "NTB09-116_VERSA_C11_MR18DE_ECM_APPLICATION_CROSSWALK.tsv")

    img_by_id = {r["image_id"]: r for r in image_index}
    prof_by_id = {r["image_id"]: r for r in profiles}
    links_by_id = defaultdict(list)
    for r in id_links:
        links_by_id[r["image_id"]].append(r)

    # 1. Load MasterROM app context
    with gzip.open(IDX / "nissan_masterrom_application_context.json.gz", "rt", encoding="utf-8") as f:
        mrom_ctx = json.load(f)
    mrom_type = type(mrom_ctx).__name__
    mrom_keys = list(mrom_ctx.keys()) if isinstance(mrom_ctx, dict) else len(mrom_ctx)

    # Search helper across tables
    def find_matches(pattern: str) -> dict:
        rx = re.compile(pattern, re.IGNORECASE)
        res = {
            "scan_sources": [],
            "image_index": [],
            "fid_reg": [],
            "ext_claims": [],
            "dat_arch": [],
            "c11_crosswalk": [],
            "id_links": [],
        }
        for r in scan_sources:
            blob = " | ".join(str(v or "") for v in r.values())
            if rx.search(blob):
                res["scan_sources"].append(r)
        for r in image_index:
            blob = " | ".join(str(v or "") for v in r.values())
            if rx.search(blob):
                res["image_index"].append(r)
        for r in fid_reg:
            blob = " | ".join(str(v or "") for v in r.values())
            if rx.search(blob):
                res["fid_reg"].append(r)
        for r in ext_claims:
            blob = " | ".join(str(v or "") for v in r.values())
            if rx.search(blob):
                res["ext_claims"].append(r)
        for r in dat_arch:
            blob = " | ".join(str(v or "") for v in r.values())
            if rx.search(blob):
                res["dat_arch"].append(r)
        for r in c11_crosswalk:
            blob = " | ".join(str(v or "") for v in r.values())
            if rx.search(blob):
                res["c11_crosswalk"].append(r)
        for r in id_links:
            blob = " | ".join(str(v or "") for v in r.values())
            if rx.search(blob):
                res["id_links"].append(r)
        return res

    # Also search masterrom json
    mrom_records = []
    if isinstance(mrom_ctx, dict):
        for k, v in mrom_ctx.items():
            if isinstance(v, list):
                mrom_records.extend(v)
    elif isinstance(mrom_ctx, list):
        mrom_records = mrom_ctx

    def find_mrom(pattern: str) -> list:
        rx = re.compile(pattern, re.IGNORECASE)
        hits = []
        for rec in mrom_records:
            s = json.dumps(rec, ensure_ascii=False)
            if rx.search(s):
                hits.append(rec)
        return hits

    # Search UPRev master list + bins.zip
    uprev_lines = []
    uprev_path = EVID / "master rom table" / "uprev ecus.txt"
    if uprev_path.exists():
        uprev_lines = uprev_path.read_text(encoding="utf-8", errors="replace").splitlines()

    def find_uprev(pattern: str) -> list[str]:
        rx = re.compile(pattern, re.IGNORECASE)
        return [ln for ln in uprev_lines if rx.search(ln)]

    bins_zip_members = []
    if (ROOT / "bins.zip").exists():
        with zipfile.ZipFile(ROOT / "bins.zip") as zf:
            bins_zip_members = [(zi.filename, zi.file_size, hex(zi.CRC)) for zi in zf.infolist()]

    # Sections A-D, F, G, Priority 3
    sec_a = find_matches(r"1FK7C|0fe6450df899e27b|4bc9906cbd02d4b0|fdcb7c42555d9072")
    sec_a_mrom = find_mrom(r"1FK7C|1FK4A|1FK|Cube")
    sec_a_uprev = find_uprev(r"1FK7C|1FK4A|Cube")

    c11_mr18 = find_matches(r"EE310|EL13A|8W83B|8W80B|EL19A|EM62B|C11.*MR18")
    sec_b = find_matches(r"BB13")
    sec_b_mrom = find_mrom(r"BB13")
    sec_b_uprev = find_uprev(r"BB13")

    sec_c = find_matches(r"4?ME[34567][A-Z0-9]|2XHK1Q4DP")
    sec_c_mrom = find_mrom(r"4?ME[34567]|2XHK1Q4DP")
    sec_c_uprev = find_uprev(r"4?ME[34567]|2XHK1Q4DP")

    sec_d = find_matches(r"9AH[0123]|AH[0123][A-Z]|9SA[01]|SA[01][A-Z]|5X11MUNN0|2TRKHB4N6")
    sec_d_mrom = find_mrom(r"9AH[0123]|9SA[01]|5X11MUNN0|2TRKHB4N6")
    sec_d_uprev = find_uprev(r"9AH[0123]|9SA[01]|5X11MUNN0")

    sec_bb45 = find_matches(r"BB45[A-D]|b28bcb39|2ba1ff47|0bf0599f|a67b0d1b")
    sec_br32_33 = find_matches(r"23701BR32A|23701BR33A")
    sec_jd60b = find_matches(r"23701JD60B|c3157a90|4BEJD500")

    prio3_targets = {}
    for tok in ["JD66A", "JD38A", "ET04D", "ZE80E", "E1JD66D", "JD66"]:
        prio3_targets[tok] = {
            "tables": find_matches(re.escape(tok)),
            "mrom": find_mrom(re.escape(tok)),
            "uprev": find_uprev(re.escape(tok)),
        }

    # Check exact counts for 23701* rows and V2 loader rejection ledger
    rows_23701 = [r for r in scan_sources if (r.get("filename", "") or r.get("source_path", "")).split("/")[-1].startswith("23701")]
    c_23701_status = Counter(r["scan_status"] for r in rows_23701)
    c_23701_uniq_dec = len({r["decoded_sha256"] for r in rows_23701 if r["scan_status"] == "SCANNED" and r.get("decoded_sha256")})

    v2_rej_json = json.loads((IDX / "WO90277_LOADER_REJECTION_RECONCILIATION_V2_2026-12-14.json").read_text(encoding="utf-8"))
    v2_rej_tsv = read_tsv(IDX / "WO90277_LOADER_REJECTION_ROW_LEDGER_V2_2026-12-14.tsv")

    # Enrich unique image_ids referenced in Sections A-D & BB45 with profile & index rows
    ref_img_ids = set()
    for blk in [sec_a, sec_b, sec_c, sec_d, sec_bb45, sec_br32_33, sec_jd60b]:
        for r in blk["scan_sources"] + blk["image_index"] + blk["id_links"]:
            if r.get("image_id"):
                ref_img_ids.add(r["image_id"])

    ref_profiles = {iid: prof_by_id.get(iid) for iid in sorted(ref_img_ids)}
    ref_images = {iid: img_by_id.get(iid) for iid in sorted(ref_img_ids)}

    # Also check EE310 & WO90276 per-image artifacts
    wo90276_raw_dir = IDX / "WO90276_RAW_SCANS_2026-12-14"
    wo90276_files = sorted(p.name for p in wo90276_raw_dir.iterdir()) if wo90276_raw_dir.exists() else []

    out_obj = {
        "jd60b_binary": jd60b_info,
        "manifests": manifests_info,
        "mrom_schema": {"type": mrom_type, "len": len(mrom_records), "top_keys": mrom_keys},
        "bins_zip_members": bins_zip_members,
        "wo90276_raw_files": wo90276_files,
        "counts_23701": {
            "total_rows": len(rows_23701),
            "by_status": dict(c_23701_status),
            "unique_decoded_sha_scanned": c_23701_uniq_dec,
        },
        "v2_rejection_json": v2_rej_json,
        "v2_rejection_tsv_rows": len(v2_rej_tsv),
        "sec_a_1fk7c": {"tables": sec_a, "mrom": sec_a_mrom, "uprev": sec_a_uprev},
        "c11_mr18_controls": c11_mr18,
        "sec_b_bb13": {"tables": sec_b, "mrom": sec_b_mrom, "uprev": sec_b_uprev},
        "sec_c_me": {"tables": sec_c, "mrom": sec_c_mrom, "uprev": sec_c_uprev},
        "sec_d_ah_sa": {"tables": sec_d, "mrom": sec_d_mrom, "uprev": sec_d_uprev},
        "sec_bb45": sec_bb45,
        "sec_br32_33": sec_br32_33,
        "sec_jd60b_reg": sec_jd60b,
        "prio3_targets": prio3_targets,
        "referenced_images": ref_images,
        "referenced_profiles": ref_profiles,
    }

    out_path = OUT / "wo90277_extracted_facts.json"
    out_path.write_text(json.dumps(out_obj, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {out_path}")
    print("JD60B size:", jd60b_info["size"], "sha256:", jd60b_info["sha256"])
    print("JD60B marker_count:", jd60b_info["marker_count"], "first_marker:", jd60b_info["first_marker_offset"])
    print("JD60B rlen_distribution:", jd60b_info["rlen_distribution"])
    print("JD60B first_3:", jd60b_info["first_3_records"])
    print("JD60B last_3:", jd60b_info["last_3_records"])
    print("Manifests:", manifests_info)
    print("Counts 23701:", out_obj["counts_23701"])
    for k, blk in [("A_1FK7C", sec_a), ("B_BB13", sec_b), ("C_ME", sec_c), ("D_AH_SA", sec_d), ("BB45", sec_bb45)]:
        print(k, "scan_sources:", len(blk["scan_sources"]), "images:", len(blk["image_index"]), "ext_claims:", len(blk["ext_claims"]), "id_links:", len(blk["id_links"]))


if __name__ == "__main__":
    main()
