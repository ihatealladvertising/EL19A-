#!/usr/bin/env python3
"""Write a clean compact human/agent-readable summary of WO90277 extracted facts."""

from __future__ import annotations

import csv
import json
import pathlib
from collections import Counter

ROOT = pathlib.Path("/app/applet") if pathlib.Path("/app/applet/CONTROL").exists() else pathlib.Path(__file__).resolve().parent.parent.parent
IDX = ROOT / "EVIDENCE" / "NISSAN_ROM_FAMILY_INDEX"
OUT = ROOT / "out" / "jd60b_repro_csv_xref"


def read_tsv(path: pathlib.Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8", errors="replace", newline="") as f:
        r = csv.DictReader(f, delimiter="\t")
        return list(r.fieldnames or []), list(r)


def main() -> None:
    facts = json.loads((OUT / "wo90277_extracted_facts.json").read_text(encoding="utf-8"))
    cols_ss, rows_ss = read_tsv(IDX / "nissan_rom_scan_sources.tsv")
    cols_ii, rows_ii = read_tsv(IDX / "nissan_rom_image_index.tsv")
    ii_by_id = {r["image_id"]: r for r in rows_ii}

    lines = []
    add = lines.append

    # 1. 23701 counts
    rows_23701 = [r for r in rows_ss if (r.get("filename") or r.get("source_path", "").split("/")[-1]).startswith("23701")]
    scanned_23701 = [r for r in rows_23701 if r.get("scan_status") == "SCANNED"]
    uniq_iid = {r.get("image_id") for r in scanned_23701 if r.get("image_id")}
    uniq_sha = {r.get("decoded_rom_sha256") for r in scanned_23701 if r.get("decoded_rom_sha256")}
    add("=== 23701 COUNTS ===")
    add(f"rows={len(rows_23701)} statuses={dict(Counter(r.get('scan_status') for r in rows_23701))} uniq_iid={len(uniq_iid)} uniq_sha={len(uniq_sha)}")

    # 2. JD60B binary verification
    raw = (ROOT / "23701JD60B.bin").read_bytes()
    pos = 37
    rec_count = 0
    total_data = 0
    segs = []
    cur_s = None
    cur_e = None
    b0_ok = True
    sum8_s1_ok = 0
    sum8_s2_ok = 0
    tail_xor = 0
    sample_tails = []
    while pos < len(raw):
        b0 = raw[pos]
        dlen = raw[pos + 8]
        rlen = dlen + 12
        rec = raw[pos : pos + rlen]
        if b0 != (0x80 + (rlen - 4)):
            b0_ok = False
        if (sum(rec[:-1]) & 0xFF) == rec[-1]:
            sum8_s1_ok += 1
        if (sum(rec[1:-1]) & 0xFF) == rec[-1]:
            sum8_s2_ok += 1
        if len(sample_tails) < 5:
            sample_tails.append((rec_count, pos, rec[:11].hex(), rec[-4:].hex(), hex(sum(rec[:-1]) & 0xFF), hex(sum(rec[1:-1]) & 0xFF)))
        addr = int.from_bytes(rec[5:8], "big")
        if cur_s is None:
            cur_s, cur_e = addr, addr + dlen
        elif addr == cur_e:
            cur_e += dlen
        else:
            segs.append((cur_s, cur_e, cur_e - cur_s))
            cur_s, cur_e = addr, addr + dlen
        total_data += dlen
        rec_count += 1
        pos += rlen
    if cur_s is not None:
        segs.append((cur_s, cur_e, cur_e - cur_s))

    add("\n=== JD60B BINARY VERIFICATION ===")
    add(f"rec0={raw[:37].hex()}")
    add(f"rec_count={rec_count} end_pos={pos}/{len(raw)} b0_ok={b0_ok} sum8_rec[:-1]={sum8_s1_ok}/{rec_count} sum8_rec[1:-1]={sum8_s2_ok}/{rec_count}")
    add(f"total_data={total_data} segments={len(segs)} gaps={len(segs)-1} span=0x{segs[0][0]:X}..0x{segs[-1][1]:X} span_bytes={segs[-1][1]-segs[0][0]}")
    add(f"sample_tails={sample_tails}")
    add(f"strings={facts['jd60b_binary']['strings_found']}")
    add(f"manifests={facts['manifests']}")

    def dump_compact_row(r: dict) -> str:
        keep_keys = [
            "dataset", "source_path", "filename", "scan_status", "image_id", "decoded_rom_sha256",
            "container_sha256", "rom_size_bytes", "cpu_tags", "fid_tags", "loader", "helpers",
            "call_sites", "resolved_calls", "unique_tables", "error", "error_class",
            "ecu_part_number", "nissan_fid", "fid_string", "cpu_tag", "application_id",
            "master_rom_id", "claim_source", "model", "engine_code", "transmission", "vehicle_year",
            "link_basis", "confidence", "rom_code", "model_year", "part_number_normalized",
            "firmware_descriptor_raw", "processor_raw", "matched_catalogue_model", "matched_catalogue_engine",
            "matched_catalogue_year", "matched_catalogue_transmission", "notes"
        ]
        sub = {k: r[k] for k in keep_keys if k in r and r[k] not in ("", None, [])}
        if not sub:
            sub = {k: v for k, v in r.items() if v not in ("", None, [])}
        return json.dumps(sub, ensure_ascii=False)

    for label in ["sec_a_1fk7c", "c11_mr18_controls", "sec_b_bb13", "sec_c_me", "sec_d_ah_sa"]:
        add(f"\n=== {label.upper()} ===")
        blk = facts[label]
        t = blk["tables"] if "tables" in blk else blk
        for sub in ["scan_sources", "image_index", "id_links", "ext_claims", "fid_reg", "dat_arch", "c11_crosswalk"]:
            rows = t.get(sub, [])
            if rows:
                add(f"  -- {sub} ({len(rows)}) --")
                if label == "c11_mr18_controls" and sub in ("fid_reg", "c11_crosswalk"):
                    procs = Counter(r.get("processor_raw", r.get("cpu_tag", "")) for r in rows)
                    engs = Counter(r.get("engine_code_raw", r.get("engine_code", "")) for r in rows)
                    add(f"   summary: count={len(rows)} procs={dict(procs)} engs={dict(engs)}")
                else:
                    for r in rows:
                        add("   " + dump_compact_row(r))
        if blk.get("mrom"):
            add(f"  -- mrom ({len(blk['mrom'])}) --")
            for rec in blk["mrom"]:
                rtype = rec.get("record_type", "app")
                if "claims" in rec:
                    brief = [(c.get("model"), c.get("engine_code"), c.get("transmission"), c.get("vehicle_year_raw"), c.get("source_type"), c.get("source_line")) for c in rec["claims"]]
                    add(f"   mrom:{rec.get('master_rom_id')} imgs={len(rec.get('image_memberships', []))} claims={brief}")
                else:
                    add("   mrom_rec:" + json.dumps({k: v for k, v in rec.items() if k in ("record_type", "image_id", "master_rom_id", "rom_code", "application_id", "application_disposition", "source_paths", "candidate_master_rom_ids")}, ensure_ascii=False))
        if blk.get("uprev"):
            add(f"  -- uprev ({len(blk['uprev'])}) --")
            for u in blk["uprev"][:20]:
                add("   " + u)

    for label in ["sec_bb45", "sec_br32_33", "sec_jd60b_reg"]:
        add(f"\n=== {label.upper()} ===")
        t = facts[label]
        for sub in ["scan_sources", "image_index", "id_links", "ext_claims", "fid_reg", "dat_arch"]:
            rows = t.get(sub, [])
            if rows:
                add(f"  -- {sub} ({len(rows)}) --")
                for r in rows:
                    add("   " + dump_compact_row(r))

    add("\n=== REFERENCED PROFILES ===")
    for iid, pr in sorted(facts["referenced_profiles"].items()):
        if pr:
            add(f"  {iid}: " + json.dumps({k: v for k, v in pr.items() if v not in ("", None)}, ensure_ascii=False))

    add("\n=== PRIORITY 3 TARGETS ===")
    for tok, d in facts["prio3_targets"].items():
        add(f"  Token {tok}: tables={{k:len for k,v in ...}} -> " + str({k: len(v) for k, v in d["tables"].items()}))
        for sub, rows in d["tables"].items():
            for r in rows:
                add(f"    [{sub}] " + dump_compact_row(r))
        for rec in d["mrom"]:
            if "claims" in rec:
                brief = [(c.get("model"), c.get("engine_code"), c.get("transmission"), c.get("vehicle_year_raw"), c.get("source_type"), c.get("source_line")) for c in rec["claims"]]
                add(f"    [mrom] id={rec.get('master_rom_id')} imgs={len(rec.get('image_memberships', []))} claims={brief}")
            else:
                add("    [mrom] " + json.dumps({k: v for k, v in rec.items() if k in ("record_type", "image_id", "master_rom_id", "rom_code", "application_disposition", "source_paths")}, ensure_ascii=False))
        for u in d["uprev"]:
            add("    [uprev] " + u)

    out_txt = OUT / "wo90277_summary.txt"
    out_txt.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {out_txt} ({len(lines)} lines)")


if __name__ == "__main__":
    main()
