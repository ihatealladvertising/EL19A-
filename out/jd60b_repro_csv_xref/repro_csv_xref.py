#!/usr/bin/env python3
"""Cross-reference ReproProgramming .csv files with the repo master ROM list.

Reads (read-only):
  - all .csv files in E:\\Nissan Consult\\ReproProgramming
  - EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_master_rom_code_index.tsv
  - EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_master_rom_groups.tsv
  - EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_scan_sources.tsv
  - EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_structural_profiles.tsv
  - EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_original_file_inventory.tsv

Writes only under out/jd60b_repro_csv_xref/.
"""
import csv
import hashlib
import json
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
RAW = os.path.join(HERE, "raw")
REPRO_DIR = os.environ.get("REPRO_DIR", r"E:\Nissan Consult\ReproProgramming")
IDX = os.path.join(REPO, "EVIDENCE", "NISSAN_ROM_FAMILY_INDEX")

PART_RE = re.compile(r"^(?:To:\s*)?23710[\s-]?([A-Z0-9]{5})$", re.I)
E1_DAT_RE = re.compile(r"^E1([A-Z0-9]{5})\.dat$", re.I)


def norm_code(cell):
    m = PART_RE.match(cell.strip())
    return m.group(1).upper() if m else None


def read_tsv(path):
    with open(path, "r", encoding="utf-8-sig", errors="replace", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def write_tsv(path, header, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(header)
        for r in rows:
            w.writerow(r)


def main():
    os.makedirs(RAW, exist_ok=True)
    stats = {"generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
             "repro_dir": REPRO_DIR}

    # ---- repo inputs ----
    mrows = read_tsv(os.path.join(IDX, "nissan_master_rom_code_index.tsv"))
    code2m = defaultdict(list)
    for r in mrows:
        code2m[r["ROM_ID_Normalized"].strip().upper()].append(r)
    groups = {}
    for r in read_tsv(os.path.join(IDX, "nissan_master_rom_groups.tsv")):
        groups[r["master_rom_id"].strip().upper()] = r
    inv = {}
    for r in read_tsv(os.path.join(IDX, "nissan_original_file_inventory.tsv")):
        inv[r["relative"].strip().lower()] = r
    sources = defaultdict(list)
    for r in read_tsv(os.path.join(IDX, "nissan_rom_scan_sources.tsv")):
        sources[(r.get("filename") or "").strip().lower()].append(r)
    profiles = {}
    for r in read_tsv(os.path.join(IDX, "nissan_rom_structural_profiles.tsv")):
        profiles[r["image_id"]] = r
    stats["repo"] = {"master_codes": len(code2m), "master_groups": len(groups),
                     "inventory_files": len(inv), "scan_source_filenames": len(sources),
                     "structural_profiles": len(profiles)}

    # ---- ReproProgramming directory ----
    disk = {}
    for n in os.listdir(REPRO_DIR):
        p = os.path.join(REPRO_DIR, n)
        if os.path.isfile(p):
            disk[n.lower()] = os.path.getsize(p)
    csv_names = sorted(n for n in os.listdir(REPRO_DIR) if n.lower().endswith(".csv"))
    stats["repro"] = {"files": len(disk), "csv_files": len(csv_names),
                      "dat_files": sum(1 for k in disk if k.endswith(".dat")),
                      "dat_plus_dats": sum(1 for k in disk if k.endswith((".dat", ".dats")))}

    # ---- parse CSVs ----
    rows = []
    col_shapes = Counter()
    parse_errors = []
    for n in csv_names:
        p = os.path.join(REPRO_DIR, n)
        try:
            with open(p, "r", encoding="utf-8-sig", errors="replace", newline="") as f:
                rr = list(csv.reader(f))
        except Exception as e:  # noqa: BLE001
            parse_errors.append([n, str(e)])
            continue
        for i, r in enumerate(rr, 1):
            if not r or all(not c.strip() for c in r):
                continue
            cells = [c.strip() for c in r]
            col_shapes[len(cells)] += 1
            dats = [c for c in cells if c.lower().endswith((".dat", ".dats"))]
            inis = [c for c in cells if c.lower().endswith(".ini")]
            codes = []
            for c in cells:
                cc = norm_code(c)
                if cc and cc not in codes:
                    codes.append(cc)
            src_codes, tgt_codes = [], []
            for c in cells:
                cc = norm_code(c)
                if not cc:
                    continue
                if c.lower().startswith("to:"):
                    if cc not in tgt_codes:
                        tgt_codes.append(cc)
                else:
                    if cc not in src_codes:
                        src_codes.append(cc)
            app = ""
            for c in reversed(cells):
                if c and c != "B" and not c.lower().endswith((".dat", ".dats", ".ini", ".csv")) and not norm_code(c):
                    app = c
                    break
            rows.append({"csv": n, "line": i, "cells": cells, "dats": dats, "inis": inis,
                         "src_codes": src_codes, "tgt_codes": tgt_codes, "app": app})

    stats["csv"] = {"data_rows": len(rows), "col_shape_histogram": dict(col_shapes),
                    "parse_errors": parse_errors}

    # ---- per CSV ----
    per_csv = defaultdict(lambda: {"rows": 0, "with_dat": 0, "dats": set(), "src": set(),
                                   "tgt": set(), "master_hit_codes": set(), "apps": set()})
    for r in rows:
        c = per_csv[r["csv"]]
        c["rows"] += 1
        if r["dats"]:
            c["with_dat"] += 1
            for d in r["dats"]:
                c["dats"].add(d.lower())
        c["src"].update(r["src_codes"])
        c["tgt"].update(r["tgt_codes"])
        c["apps"].add(r["app"])
        for code in r["src_codes"] + r["tgt_codes"]:
            if code in code2m:
                c["master_hit_codes"].add(code)

    inv_rows = []
    csv_summary = []
    for n in csv_names:
        c = per_csv.get(n)
        if not c:
            inv_rows.append([n, 0, 0, 0, 0, 0, 0, 0, 0, "", "PARSE_ERROR"])
            continue
        dats = c["dats"]
        in_repo = sum(1 for d in dats if d in inv or d in sources)
        on_disk = sum(1 for d in dats if d in disk)
        low = n.lower()
        if "ecm" in low:
            cat = "ECM"
        elif "tcm" in low:
            cat = "TCM"
        elif "abs" in low:
            cat = "ABS"
        elif "ipdm" in low:
            cat = "IPDM"
        elif "hfm" in low:
            cat = "HFM"
        else:
            cat = "OTHER"
        csv_summary.append([n, c["rows"], c["with_dat"], len(dats), len(c["src"]), len(c["tgt"]),
                            len(c["master_hit_codes"]), in_repo, on_disk, cat])
    write_tsv(os.path.join(HERE, "csv_inventory.tsv"),
              ["csv", "rows", "rows_with_dat", "unique_dat", "unique_source_codes",
               "unique_target_codes", "master_codes_hit", "dat_in_repo", "dat_on_disk", "category"],
              csv_summary)

    # ---- master hits ----
    hit_rows = []
    hit_codes = set()
    hit_csvs = set()
    for r in rows:
        for role, codes in (("source", r["src_codes"]), ("target", r["tgt_codes"])):
            for code in codes:
                if code not in code2m:
                    continue
                hit_codes.add(code)
                hit_csvs.add(r["csv"])
                for m in code2m[code]:
                    hit_rows.append([r["csv"], r["line"], role, code,
                                     "|".join(r["src_codes"]), "|".join(r["tgt_codes"]),
                                     "|".join(r["dats"]), "|".join(r["inis"]), r["app"],
                                     m["IsMasterROM"], m["MasterROM_ID"], m["Model"], m["Make"],
                                     m["VehicleYear"], m["EngineCode"], m["Transmission"],
                                     m["SourceLine"]])
    write_tsv(os.path.join(HERE, "row_master_hits.tsv"),
              ["csv", "line", "role", "rom_code", "source_codes", "target_codes", "dat", "ini",
               "application_text", "is_master_rom", "master_rom_id", "model", "make",
               "vehicle_year", "engine_code", "transmission", "source_line"],
              hit_rows)
    stats["master_xref"] = {"rows_with_hit": sum(1 for r in rows if any(
        c in code2m for c in r["src_codes"] + r["tgt_codes"])),
        "distinct_codes_hit": len(hit_codes), "csv_files_with_hit": len(hit_csvs)}

    # ---- dat xref ----
    dat_info = defaultdict(lambda: {"rows": 0, "csvs": set(), "codes": set(), "apps": set()})
    for r in rows:
        for d in r["dats"]:
            dl = d.lower()
            di = dat_info[dl]
            di["rows"] += 1
            di["csvs"].add(r["csv"])
            di["codes"].update(r["tgt_codes"] + r["src_codes"])
            if r["app"]:
                di["apps"].add(r["app"])
    dat_rows = []
    for dl in sorted(dat_info):
        di = dat_info[dl]
        iv = inv.get(dl)
        ss = sources.get(dl, [])
        profile = None
        image_ids = sorted({s.get("image_id", "") for s in ss if s.get("image_id")})
        for iid in image_ids:
            if iid in profiles:
                profile = profiles[iid]
                break
        scan0 = ss[0] if ss else {}
        dat_rows.append([dl, di["rows"], len(di["csvs"]), len(di["codes"]),
                         ";".join(sorted(di["codes"])[:12]),
                         "1" if dl in disk else "0", disk.get(dl, ""),
                         "1" if iv else "0", iv.get("size_bytes", "") if iv else "",
                         iv.get("sha256", "") if iv else "",
                         iv.get("classification", "") if iv else "",
                         ";".join(sorted({s.get("scan_status", "") for s in ss if s.get("scan_status")})),
                         ";".join(sorted({s.get("dataset", "") for s in ss if s.get("dataset")})),
                         profile.get("decoded_rom_sha256", "") if profile else "",
                         ";".join(image_ids[:4]),
                         profile.get("rom_size_bytes", "") if profile else "",
                         profile.get("cpu_tags", "") if profile else "",
                         profile.get("nissan_fid_values", "") if profile else "",
                         profile.get("helper_count", "") if profile else "",
                         profile.get("table_count", "") if profile else ""])
    write_tsv(os.path.join(HERE, "dat_xref.tsv"),
              ["dat", "ref_rows", "ref_csvs", "n_codes", "codes_sample", "on_disk", "disk_size",
               "in_repo_inventory", "inv_size", "container_sha256", "inv_class",
               "scan_status", "datasets", "decoded_rom_sha256", "image_ids", "rom_size_bytes",
               "cpu_tags", "fids", "helper_count", "table_count"],
              dat_rows)
    stats["dat_xref"] = {
        "distinct_dat_referenced": len(dat_info),
        "on_disk": sum(1 for d in dat_info if d in disk),
        "in_repo_inventory": sum(1 for d in dat_info if d in inv),
        "in_scan_sources": sum(1 for d in dat_info if d in sources),
        "scanned_in_repo": sum(1 for d in dat_info if any(s.get("scan_status") == "SCANNED" for s in sources.get(d, []))),
        "with_profile": sum(1 for x in dat_rows if x[15] != ""),
    }

    # ---- J10 MR20 family focus ----
    focus_csvs = [n for n in csv_names if re.search(r"J10.*MR20", n, re.I)]
    focus_rows = [r for r in rows if r["csv"] in focus_csvs]
    focus_codes = set()
    focus_dats = set()
    for r in focus_rows:
        focus_codes.update(r["tgt_codes"])
        focus_codes.update(r["src_codes"])
        focus_dats.update(d.lower() for d in r["dats"])
    related_rows = []
    for r in rows:
        if r["csv"] in focus_csvs:
            rel = "FOCUS_CSV"
        elif any(c in focus_codes for c in r["tgt_codes"] + r["src_codes"]) or \
                any(d.lower() in focus_dats for d in r["dats"]):
            rel = "SHARED_CODE_OR_DAT"
        else:
            continue
        related_rows.append(r)
    related_csv_counts = Counter(r["csv"] for r in related_rows)
    focus_out = []
    for r in related_rows:
        master_for = []
        for code in r["tgt_codes"] + r["src_codes"]:
            for m in code2m.get(code, []):
                master_for.append(f"{m['ROM_ID_Normalized']}:{m['MasterROM_ID']}:{m['Model']}:{m['VehicleYear']}:{m['EngineCode']}:{m['Transmission']}")
        dat_status = []
        for d in r["dats"]:
            dl = d.lower()
            st = ("DISK" if dl in disk else "-") + "/" + ("REPO" if (dl in inv or dl in sources) else "-")
            dat_status.append(f"{d}[{st}]")
        focus_out.append([related_csv_counts and ("FOCUS_CSV" if r["csv"] in focus_csvs else "SHARED_CODE_OR_DAT"),
                          r["csv"], r["line"], "|".join(r["cells"]),
                          "|".join(r["src_codes"]), "|".join(r["tgt_codes"]),
                          "|".join(r["dats"]), "|".join(r["inis"]), r["app"],
                          ";".join(master_for), " ".join(dat_status)])
    write_tsv(os.path.join(HERE, "j10_mr20_related_rows.tsv"),
              ["relation", "csv", "line", "raw_row", "source_codes", "target_codes", "dat",
               "ini", "application_text", "master_list_matches", "dat_repo_disk_status"],
              focus_out)
    # ---- compact MR20 J10 dat summary ----
    mr20_rows = [r for r in focus_rows
                 if any(c.startswith("JD") for c in r["tgt_codes"])
                 or "MR20" in r["app"].upper()]
    summ = defaultdict(lambda: {"rows": 0, "csvs": set(), "src": set(), "tgt": set(),
                                "apps": set(), "master": set()})
    for r in mr20_rows:
        for d in r["dats"]:
            s = summ[d.lower()]
            s["rows"] += 1
            s["csvs"].add(r["csv"])
            s["src"].update(r["src_codes"])
            s["tgt"].update(r["tgt_codes"])
            if r["app"]:
                s["apps"].add(r["app"].lstrip("_"))
            for code in r["src_codes"] + r["tgt_codes"]:
                for m in code2m.get(code, []):
                    s["master"].add(f"{code}->{m['MasterROM_ID']}:{m['Model']}:{m['VehicleYear']}:{m['EngineCode']}:{m['Transmission']}")
    mr20_sum_rows = []
    for d in sorted(summ):
        s = summ[d]
        iv = inv.get(d)
        ss = sources.get(d, [])
        iids = sorted({x.get("image_id", "") for x in ss if x.get("image_id")})
        pr = profiles.get(iids[0]) if iids else None
        mr20_sum_rows.append([d, s["rows"], len(s["csvs"]), ";".join(sorted(s["csvs"])),
                              ";".join(sorted(s["src"])), ";".join(sorted(s["tgt"])),
                              ";".join(sorted(s["apps"])),
                              ";".join(sorted(s["master"])),
                              "1" if d in disk else "0", "1" if iv else "0",
                              iv.get("size_bytes", "") if iv else "",
                              iv.get("sha256", "") if iv else "",
                              iids[0] if iids else "",
                              pr.get("decoded_rom_sha256", "") if pr else "",
                              pr.get("rom_size_bytes", "") if pr else "",
                              pr.get("cpu_tags", "") if pr else "",
                              pr.get("helper_count", "") if pr else "",
                              pr.get("table_count", "") if pr else ""])
    write_tsv(os.path.join(HERE, "mr20_dat_summary.tsv"),
              ["dat", "rows", "csv_files", "csvs", "source_codes", "target_codes",
               "applications", "master_list_matches", "on_disk", "in_repo_inventory",
               "container_size", "container_sha256", "image_id", "decoded_rom_sha256",
               "rom_size_bytes", "cpu_tags", "helper_count", "table_count"], mr20_sum_rows)

    stats["j10_mr20"] = {
        "focus_csvs": focus_csvs,
        "focus_rows": len(focus_rows),
        "focus_target_codes": len({c for r in focus_rows for c in r["tgt_codes"]}),
        "focus_source_codes": len({c for r in focus_rows for c in r["src_codes"]}),
        "focus_dats": len(focus_dats),
        "related_rows": len(related_rows),
        "related_csvs": dict(related_csv_counts.most_common()),
        "mr20_rows": len(mr20_rows),
        "mr20_dats": len(summ),
        "mr20_dats_in_master_list": sum(1 for x in mr20_sum_rows if x[7]),
    }

    # ---- MR20DE master list rows ----
    mr20 = [r for r in mrows if r["EngineCode"].strip().upper() == "MR20DE"]
    mr20_codes = {r["ROM_ID_Normalized"].strip().upper() for r in mr20}
    mr20_master = {r["MasterROM_ID"].strip().upper() for r in mr20}
    in_repro = {}
    for r in rows:
        for code in r["src_codes"] + r["tgt_codes"]:
            if code in mr20_codes:
                in_repro.setdefault(code, []).append((r["csv"], r["line"], "|".join(r["dats"])))
    mr20_out = []
    for r in mr20:
        code = r["ROM_ID_Normalized"].strip().upper()
        hits = in_repro.get(code, [])
        mr20_out.append([code, r["IsMasterROM"], r["MasterROM_ID"], r["Model"], r["Make"],
                         r["VehicleYear"], r["Transmission"], r["ROMsUpdated_SourceText"],
                         len(hits),
                         ";".join(sorted({f"{h[0]}:{h[1]}:{h[2]}" for h in hits})[:10])])
    write_tsv(os.path.join(HERE, "master_mr20_xref.tsv"),
              ["rom_code", "is_master_rom", "master_rom_id", "model", "make", "vehicle_year",
               "transmission", "roms_updated_source_text", "repro_row_hits", "repro_hits_sample"],
              mr20_out)
    stats["master_mr20"] = {"rows": len(mr20), "distinct_codes": len(mr20_codes),
                            "master_ids": len(mr20_master),
                            "codes_seen_in_repro": len(in_repro)}

    # ---- target code xref (all CSV target codes vs master) ----
    tgt_all = defaultdict(lambda: {"rows": 0, "csvs": set(), "dats": set()})
    for r in rows:
        for c in r["tgt_codes"]:
            t = tgt_all[c]
            t["rows"] += 1
            t["csvs"].add(r["csv"])
            t["dats"].update(d.lower() for d in r["dats"])
    tgt_rows = []
    for c in sorted(tgt_all):
        t = tgt_all[c]
        m = code2m.get(c)
        m0 = m[0] if m else None
        tgt_rows.append([c, t["rows"], len(t["csvs"]), len(t["dats"]),
                         "1" if m else "0",
                         m0["IsMasterROM"] if m0 else "", m0["MasterROM_ID"] if m0 else "",
                         m0["Model"] if m0 else "", m0["VehicleYear"] if m0 else "",
                         m0["EngineCode"] if m0 else "", m0["Transmission"] if m0 else ""])
    write_tsv(os.path.join(HERE, "target_code_master_xref.tsv"),
              ["target_code", "rows", "csv_files", "dats", "in_master_index", "is_master_rom",
               "master_rom_id", "model", "vehicle_year", "engine_code", "transmission"],
              tgt_rows)
    stats["target_codes"] = {"distinct": len(tgt_all),
                             "in_master_index": sum(1 for c in tgt_all if c in code2m)}

    with open(os.path.join(RAW, "run_stats.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2)
    with open(os.path.join(RAW, "environment.json"), "w", encoding="utf-8") as f:
        json.dump({"python": sys.version, "cwd": os.getcwd(),
                   "repro_dir": REPRO_DIR,
                   "repo_root": REPO}, f, indent=2)
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
