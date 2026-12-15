#!/usr/bin/env python3
"""Verify out/jd60b_repro_csv_xref outputs against live repo baselines and build WO90292 deliverables."""

import csv
import hashlib
import json
import zipfile
from collections import defaultdict
from pathlib import Path

ROOT = Path("/app/applet")
XREF = ROOT / "out" / "jd60b_repro_csv_xref"
IDX = ROOT / "EVIDENCE" / "NISSAN_ROM_FAMILY_INDEX"
EVIDENCE = ROOT / "EVIDENCE"


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load_tsv(p: Path) -> list[dict]:
    with p.open("r", encoding="utf-8-sig", errors="replace", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def main():
    stats = json.loads((XREF / "raw/run_stats.json").read_text(encoding="utf-8"))

    # Load live repository baselines
    sources_by_fn = defaultdict(list)
    for r in load_tsv(IDX / "nissan_rom_scan_sources.tsv"):
        sources_by_fn[(r.get("filename") or "").strip().lower()].append(r)

    profiles = {r["image_id"]: r for r in load_tsv(IDX / "nissan_rom_structural_profiles.tsv")}
    img_index = {r["image_id"]: r for r in load_tsv(IDX / "nissan_rom_image_index.tsv")}

    # Verify UpRev MR20DE master list lines directly
    uprev_lines = (EVIDENCE / "master rom table" / "uprev ecus.txt").read_text(encoding="utf-8", errors="replace").splitlines()
    uprev_mr20_lines = [ln.strip() for ln in uprev_lines if "MR20DE" in ln.upper()]
    assert len(uprev_mr20_lines) == 20, f"Expected 20 MR20DE master lines, got {len(uprev_mr20_lines)}"

    # Load survey tables
    dat_xref = load_tsv(XREF / "dat_xref.tsv")
    row_master_hits = load_tsv(XREF / "row_master_hits.tsv")
    j10_related = load_tsv(XREF / "j10_mr20_related_rows.tsv")
    mr20_summary = load_tsv(XREF / "mr20_dat_summary.tsv")
    master_mr20 = load_tsv(XREF / "master_mr20_xref.tsv")
    csv_inv = load_tsv(XREF / "csv_inventory.tsv")
    tgt_xref = load_tsv(XREF / "target_code_master_xref.tsv")

    dat_lookup = {r["dat"].lower(): r for r in dat_xref}

    # Verify E1JD60D..E1JD67D container hashes in bins.zip match mr20_summary
    mr20_lookup = {r["dat"].lower(): r for r in mr20_summary}
    bins_zip_verified = 0
    with zipfile.ZipFile(ROOT / "bins.zip") as zf:
        for name in zf.namelist():
            low = name.lower()
            if low in mr20_lookup:
                raw = zf.read(name)
                h = hashlib.sha256(raw).hexdigest()
                assert h == mr20_lookup[low]["container_sha256"], f"Hash mismatch for {name}"
                assert len(raw) == int(mr20_lookup[low]["container_size"]), f"Size mismatch for {name}"
                bins_zip_verified += 1
    assert bins_zip_verified == 8

    # Check repo verification of direct J10 CSVs
    csv_mismatches = 0
    for csv_name in ("REPR_1_ECM_J10_MR20_Final.csv", "REPR_1_ECM_J10+2_MR20_Final.csv"):
        with (ROOT / csv_name).open("r", encoding="utf-8-sig", newline="") as f:
            actual = [row for row in csv.reader(f) if row and any(c.strip() for c in row)]
        sub = [r for r in j10_related if r["csv"] == csv_name]
        assert len(actual) == len(sub)
        for idx, row in enumerate(actual, 1):
            if sub[idx - 1]["raw_row"] != "|".join(c.strip() for c in row):
                csv_mismatches += 1
    assert csv_mismatches == 0

    # 1. Write EVIDENCE/REPROPROGRAMMING_DAT_INVENTORY_XREF_V1.tsv
    dat_out = EVIDENCE / "REPROPROGRAMMING_DAT_INVENTORY_XREF_V1.tsv"
    dat_cols = [
        "dat",
        "ref_rows",
        "ref_csvs",
        "n_codes",
        "codes_sample",
        "on_disk",
        "disk_size",
        "in_repo_inventory",
        "inv_size",
        "container_sha256",
        "inv_class",
        "scan_status",
        "live_repo_scan_status",
        "datasets",
        "decoded_rom_sha256",
        "image_ids",
        "rom_size_bytes",
        "cpu_tags",
        "fids",
        "helper_count",
        "table_count",
        "repo_reconciled",
    ]
    live_scanned_cnt = 0
    live_profile_cnt = 0
    with dat_out.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(dat_cols)
        for r in dat_xref:
            ss = sources_by_fn.get(r["dat"].lower(), [])
            live_st = ";".join(sorted({s.get("scan_status", "") for s in ss if s.get("scan_status")}))
            live_iids = sorted({s.get("image_id", "") for s in ss if s.get("image_id")})
            has_prof = any(iid in profiles for iid in live_iids)
            if "SCANNED" in live_st.split(";"):
                live_scanned_cnt += 1
            if has_prof:
                live_profile_cnt += 1
            reconciled = "EXACT_REPO_MATCH" if (ss and live_st == r["scan_status"]) else "DISCREPANCY"
            w.writerow([
                r["dat"], r["ref_rows"], r["ref_csvs"], r["n_codes"], r["codes_sample"],
                r["on_disk"], r["disk_size"], r["in_repo_inventory"], r["inv_size"],
                r["container_sha256"], r["inv_class"], r["scan_status"], live_st,
                r["datasets"], r["decoded_rom_sha256"], r["image_ids"], r["rom_size_bytes"],
                r["cpu_tags"], r["fids"], r["helper_count"], r["table_count"], reconciled,
            ])

    # 2. Write EVIDENCE/REPROPROGRAMMING_ROW_XREF_V1.tsv (J10 focus/related rows + master-hit rows, preserving distinct namespaces)
    row_out = EVIDENCE / "REPROPROGRAMMING_ROW_XREF_V1.tsv"
    row_cols = [
        "record_scope",
        "csv_source",
        "line",
        "role",
        "matched_rom_code",
        "source_codes",
        "target_codes",
        "dat",
        "ini",
        "application_text",
        "is_master_rom",
        "master_rom_id",
        "master_model",
        "master_make",
        "master_vehicle_year",
        "master_engine_code",
        "master_transmission",
        "master_source_line",
        "dat_repo_scan_status",
        "dat_image_ids",
        "dat_cpu_tags",
        "dat_fids",
        "repo_csv_verified",
    ]
    verified_csvs = {"REPR_1_ECM_J10_MR20_Final.csv", "REPR_1_ECM_J10+2_MR20_Final.csv"}
    row_count_written = 0
    with row_out.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(row_cols)
        # First write all 800 J10 MR20 focus + related rows
        for r in j10_related:
            dl = r["dat"].split("|")[0].lower() if r["dat"] else ""
            dx = dat_lookup.get(dl, {})
            # Parse first master hit if present (preserving raw master string too in master_model if multiple)
            m_str = r["master_list_matches"]
            is_m = ""
            mid = ""
            mmod = ""
            mmake = ""
            myr = ""
            meng = ""
            mtrn = ""
            mcode = ""
            if m_str:
                parts = m_str.split(";")[0].split(":")
                if len(parts) >= 6:
                    mcode, mid, mmod, myr, meng, mtrn = parts[0], parts[1], parts[2], parts[3], parts[4], parts[5]
            w.writerow([
                f"J10_MR20_{r['relation']}",
                r["csv"],
                r["line"],
                "ROW_XREF",
                mcode,
                r["source_codes"],
                r["target_codes"],
                r["dat"],
                r["ini"],
                r["application_text"],
                is_m,
                mid,
                mmod,
                mmake,
                myr,
                meng,
                mtrn,
                m_str,
                dx.get("scan_status", ""),
                dx.get("image_ids", ""),
                dx.get("cpu_tags", ""),
                dx.get("fids", ""),
                "1" if r["csv"] in verified_csvs else "0_SURVEY_PACKET_ONLY",
            ])
            row_count_written += 1

        # Next write all 7,867 master-hit rows from the survey packet
        for r in row_master_hits:
            dl = r["dat"].split("|")[0].lower() if r["dat"] else ""
            dx = dat_lookup.get(dl, {})
            w.writerow([
                "MASTER_LIST_HIT",
                r["csv"],
                r["line"],
                r["role"],
                r["rom_code"],
                r["source_codes"],
                r["target_codes"],
                r["dat"],
                r["ini"],
                r["application_text"],
                r["is_master_rom"],
                r["master_rom_id"],
                r["model"],
                r["make"],
                r["vehicle_year"],
                r["engine_code"],
                r["transmission"],
                r["source_line"],
                dx.get("scan_status", ""),
                dx.get("image_ids", ""),
                dx.get("cpu_tags", ""),
                dx.get("fids", ""),
                "1" if r["csv"] in verified_csvs else "0_SURVEY_PACKET_ONLY",
            ])
            row_count_written += 1

    # 3. Write EVIDENCE/J10_MR20DE_EXPANDED_COHORT_V1.tsv
    # Include all 48 MR20DE-labelled DATs plus the 4 HR16DE controls from REPR_1_ECM_J10_MR20_Final.csv lines 1-8
    cohort_out = EVIDENCE / "J10_MR20DE_EXPANDED_COHORT_V1.tsv"
    cohort_cols = [
        "dat",
        "prefix_group",
        "comparison_subcohort",
        "engine_label",
        "cohort_inclusion",
        "market",
        "transmission",
        "drivetrain",
        "vdc_flag",
        "ascd_flag",
        "source_parts",
        "target_part",
        "csv_row_count",
        "csv_sources_and_lines",
        "application_strings",
        "container_size_bytes",
        "container_sha256",
        "image_id",
        "decoded_rom_sha256",
        "decoded_size_bytes",
        "cpu_tag",
        "fid_tag",
        "loader_tag",
        "helper_count",
        "table_count",
        "master_list_code_xref",
        "repo_verified",
        "local_raw_dat_available",
    ]
    csv_line_map = defaultdict(list)
    for r in j10_related:
        if r["relation"] == "FOCUS_CSV" and r["dat"]:
            for d in r["dat"].split("|"):
                csv_line_map[d.lower()].append(f"{r['csv']}:{r['line']}")

    def parse_app_factors(app_str: str):
        u = app_str.upper()
        eng = "MR20DE" if "MR20DE" in u else ("HR16DE" if "HR16DE" in u else "UNKNOWN")
        mkt = "RUS" if "_RUS_" in u else "NON_RUS"
        trn = "CVT" if "_CVT" in u else ("MT" if "_MT" in u else "UNKNOWN")
        drv = "4WD" if "_4WD" in u else ("2WD" if "_2WD" in u else "UNKNOWN")
        vdc = "YES" if "VDC" in u else "NO"
        ascd = "YES" if ("ASCD" in u or u.endswith("_ASC")) else "NO"
        return eng, mkt, trn, drv, vdc, ascd

    cohort_rows = []
    for r in mr20_summary:
        dl = r["dat"].lower()
        iid = r["image_id"]
        im = img_index[iid]
        fid = im["nissan_fid_values"]
        ldr = im["loader_values"]
        eng, mkt, trn, drv, vdc, ascd = parse_app_factors(r["applications"])
        if dl.startswith("e1jd6"):
            pgrp = "E1JD60D_E1JD67D"
            sub = "COHORT_A1_4CMCB1PDM1_JD60_JD67_CLOSED_WO90290"
        elif dl.startswith("e1jd8"):
            pgrp = "E1JD80D_E1JD87D"
            sub = "COHORT_A2_4CMCB1PDM1_JD80_JD87_NEXT_PRIORITY"
        elif dl.startswith("e1bz"):
            pgrp = "E1BZ14C_E1BZ29C"
            sub = "COHORT_B_4CMCB1PDM1_BZ14_BZ29_RUS"
        else:
            pgrp = "E1BR20E_E1BR53E_E1BT40A_E1BT63A"
            sub = "COHORT_C_9CMCVAPD31_BR_BT_SEPARATE_FID"
        cohort_rows.append([
            dl, pgrp, sub, eng, "INCLUDED_MR20DE", mkt, trn, drv, vdc, ascd,
            r["source_codes"], r["target_codes"], r["rows"],
            ";".join(csv_line_map[dl]), r["applications"],
            r["container_size"], r["container_sha256"], iid, r["decoded_rom_sha256"],
            r["rom_size_bytes"], r["cpu_tags"], fid, ldr, r["helper_count"], r["table_count"],
            r["master_list_matches"],
            "1" if im["decoded_rom_sha256"] == r["decoded_rom_sha256"] else "0",
            "bins.zip" if dl in {f"e1jd6{i}d.dat" for i in range(8)} else "EXTERNAL_REPRO_DIR_ONLY",
        ])

    # Also add the 4 HR16DE controls from REPR_1_ECM_J10_MR20_Final.csv lines 1-8 as explicit exclusions
    hr16_dats = defaultdict(lambda: {"src": set(), "tgt": set(), "apps": set(), "lines": []})
    for r in j10_related:
        if r["relation"] == "FOCUS_CSV" and "HR16" in r["application_text"].upper():
            for d in r["dat"].split("|"):
                dl = d.lower()
                hr16_dats[dl]["src"].update(r["source_codes"].split("|"))
                hr16_dats[dl]["tgt"].update(r["target_codes"].split("|"))
                hr16_dats[dl]["apps"].add(r["application_text"].lstrip("_"))
                hr16_dats[dl]["lines"].append(f"{r['csv']}:{r['line']}")
    for dl in sorted(hr16_dats):
        hd = hr16_dats[dl]
        dx = dat_lookup[dl]
        ss = sources_by_fn[dl]
        iid = dx["image_ids"].split(";")[0] if dx["image_ids"] else ""
        im = img_index.get(iid, {})
        eng, mkt, trn, drv, vdc, ascd = parse_app_factors(";".join(sorted(hd["apps"])))
        cohort_rows.append([
            dl, "E1BR00C_E1BR03C", "EXCLUDED_HR16DE_NON_MR20DE", eng,
            "EXCLUDED_WRONG_ENGINE_HR16DE", mkt, trn, drv, vdc, ascd,
            ";".join(sorted(hd["src"])), ";".join(sorted(hd["tgt"])), str(len(hd["lines"])),
            ";".join(hd["lines"]), ";".join(sorted(hd["apps"])),
            dx["inv_size"], dx["container_sha256"], iid, dx["decoded_rom_sha256"],
            dx["rom_size_bytes"], dx["cpu_tags"], im.get("nissan_fid_values", ""),
            im.get("loader_values", ""), dx["helper_count"], dx["table_count"], "",
            "1" if iid in img_index else "0", "EXTERNAL_REPRO_DIR_ONLY",
        ])

    with cohort_out.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(cohort_cols)
        for row in cohort_rows:
            w.writerow(row)

    summary = {
        "dat_inventory_rows": len(dat_xref),
        "live_scanned_cnt": live_scanned_cnt,
        "live_profile_cnt": live_profile_cnt,
        "row_xref_rows": row_count_written,
        "cohort_rows": len(cohort_rows),
        "bins_zip_verified": bins_zip_verified,
        "uprev_mr20_lines": len(uprev_mr20_lines),
        "outputs": {
            "REPROPROGRAMMING_DAT_INVENTORY_XREF_V1.tsv": sha256_file(dat_out),
            "REPROPROGRAMMING_ROW_XREF_V1.tsv": sha256_file(row_out),
            "J10_MR20DE_EXPANDED_COHORT_V1.tsv": sha256_file(cohort_out),
        },
        "survey_stats": stats,
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
