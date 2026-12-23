#!/usr/bin/env python3
"""Path-aware direct-reader audit of XDF entries missed by SH7058 helpers."""
from __future__ import annotations
import csv, hashlib, json, sys, traceback
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT/"tools"), str(ROOT/"lib"/"romtool")]
from nissan_xdf import parse_xdf
from sh7058_cross_rom_scanner import discover_helpers, extract_calls, build_scan_export
from lib.romtool.processors.sh705x_direct import (
    discover_direct_rom_reads, DEFAULT_MAX_BLOCKS_PER_ROUTINE,
    DEFAULT_MAX_INSTRUCTIONS_PER_BLOCK, MAX_BLOCKS_PER_ROUTINE_CAP,
)
TARGET=ROOT/"237109BE2C.bin"
XDF=ROOT/"19BE2A.xdf"
OUT=ROOT/"dist"/"237109BE2C_xdf_direct_reader"
OUT.mkdir(parents=True,exist_ok=True)
ROM_SHA="f9b4514777d6dcf53e236675d1911b31700be34dba46e40cca70cf5de58efbde"
XDF_SHA="92b5e0abb4a6659381d431d05c3269f4266c5450801e166de721ee3167e7b40c"
CODE_START,DATA_LOW,DATA_HIGH=0x20000,0x8200,0x20000

def sha(b): return hashlib.sha256(b).hexdigest()
def width_bytes(bits): return int(bits)//8

def write_tsv(path,rows,fields):
    with path.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=fields,delimiter="\t",extrasaction="ignore")
        w.writeheader()
        for row in rows:
            x=dict(row)
            for k,v in x.items():
                if isinstance(v,(dict,list)): x[k]=json.dumps(v,sort_keys=True,separators=(",",":"))
            w.writerow(x)

def main():
    rom=TARGET.read_bytes(); xdf_bytes=XDF.read_bytes()
    rom_sha,xdf_sha=sha(rom),sha(xdf_bytes)
    if len(rom)!=0x100000 or rom_sha!=ROM_SHA: raise ValueError("Target BIN identity mismatch")
    if xdf_sha!=XDF_SHA: raise ValueError("XDF identity mismatch")
    xdf=parse_xdf(XDF)
    helpers=discover_helpers(rom)
    cfg_cov=[]
    calls=extract_calls(rom,helpers,flow_mode="cfg",cfg_coverage_out=cfg_cov)
    helper_scan=build_scan_export(str(TARGET),rom,helpers,calls,cfg_coverage=cfg_cov)
    helper_bases={int(r["table"]) for r in helper_scan.get("tables",[])}

    direct=discover_direct_rom_reads(
        rom,code_start=CODE_START,data_low=DATA_LOW,data_high=DATA_HIGH,
        helper_addresses=helpers.keys(),max_function_lookback=0x1000,
        max_routines=2048,max_blocks_per_routine=DEFAULT_MAX_BLOCKS_PER_ROUTINE,
        max_blocks_per_routine_cap=MAX_BLOCKS_PER_ROUTINE_CAP,
        max_instructions_per_block=DEFAULT_MAX_INSTRUCTIONS_PER_BLOCK,
        continue_after_unknown_callee=True,
        evidence_ref="ev:237109BE2C:xdf-direct-reader:"+rom_sha,
        data_window_basis="Target-present flash interval [0x08200,0x20000); lower 0x00000..0x081FF is FF padding and 19BE2A donor map places calibration in 0x08000..0x1FFFF.",
    )
    (OUT/"direct_reader_discovery.json").write_text(json.dumps(direct,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    by_base=defaultdict(list)
    for c in direct.get("candidates",[]): by_base[int(c["object_base"])].append(c)
    obs_by_id={o["observation_id"]:o for o in direct.get("observations",[])}

    rows_out=[]
    for item in xdf["items"]:
        z=item.z
        if item.kind!="table" or z is None: continue
        cat_text=" ".join(str(x).lower() for x in (item.categories or []))
        if "axis" in cat_text or item.core_title.lower().startswith("axis @"): continue
        addr,bits,nrow,ncol=int(z.address),int(z.bits),int(z.rows),int(z.cols)
        elem=width_bytes(bits); expected=nrow*ncol*elem; end=addr+expected
        if addr in helper_bases: continue
        raw=rom[addr:end] if 0<=addr and end<=len(rom) else b""
        vals=[int.from_bytes(raw[i:i+elem],"big") for i in range(0,len(raw),elem)] if raw else []
        exact=by_base.get(addr,[])
        exact_width=[c for c in exact if int(c["element_width_bytes"])==elem]
        overlaps=[]
        for b,cands in by_base.items():
            for c in cands:
                span=int(c.get("minimum_observed_span_bytes") or 0)
                if (b<end and b+span>addr) or addr<=b<end: overlaps.append(c)
        exact_obs=[obs_by_id[oid] for c in exact_width for oid in c.get("observations",[]) if oid in obs_by_id]
        sites=sorted({int(o["reader_pc"]) for o in exact_obs if o.get("reader_pc") is not None})
        offsets=sorted({int(v) for c in exact_width for v in (c.get("observed_offsets") or [])})
        inside=[v for v in offsets if 0<=v<expected]
        span=max([int(c.get("minimum_observed_span_bytes") or 0) for c in exact_width] or [0])
        extent_reached=bool(inside and max(inside)+elem>=expected)
        all_cells=all(i*elem in set(inside) for i in range(nrow*ncol))
        if exact_width and exact_obs:
            disposition=("DIRECT_READ_CONFIRMED_FULL_XDF_EXTENT_OBSERVED" if all_cells else
                         "DIRECT_READ_CONFIRMED_XDF_END_REACHED_EXTENT_NOT_PROVEN" if extent_reached else
                         "DIRECT_READ_CONFIRMED_BASE_ONLY_EXTENT_NOT_PROVEN")
        elif overlaps: disposition="DIRECT_READ_OVERLAP_OR_INTERIOR_REFERENCE_REVIEW"
        else: disposition="NO_DIRECT_READ_CANDIDATE_FOUND"
        rows_out.append({
            "address_hex":f"0x{addr:05X}","end_exclusive_hex":f"0x{end:05X}",
            "title":item.title,"xdf_confidence":item.confidence,"xdf_categories":item.categories,
            "rows":nrow,"cols":ncol,"element_bits":bits,"expected_bytes":expected,
            "target_raw_min":min(vals) if vals else None,"target_raw_max":max(vals) if vals else None,
            "target_raw_distinct_values":len(set(vals)) if vals else None,
            "target_raw_sha256":sha(raw) if raw else "",
            "direct_candidate_same_base_count":len(exact),
            "direct_candidate_same_base_width_match_count":len(exact_width),
            "direct_reader_observation_count":len(exact_obs),"direct_reader_site_count":len(sites),
            "direct_reader_pcs":[f"0x{x:05X}" for x in sites],
            "observed_byte_offsets":offsets,"observed_offsets_inside_xdf_extent":inside,
            "max_observed_span_bytes":span,"xdf_extent_end_reached_by_observation":extent_reached,
            "all_xdf_cell_offsets_observed":all_cells,"disposition":disposition,
            "direct_candidate_details":exact_width,"overlap_candidate_details":overlaps,
            "semantic_promotion":"NONE_XDF_DONOR_LABEL_REMAINS_HYPOTHESIS",
        })

    confirmed=[r for r in rows_out if r["disposition"].startswith("DIRECT_READ_CONFIRMED")]
    overlaps=[r for r in rows_out if r["disposition"]=="DIRECT_READ_OVERLAP_OR_INTERIOR_REFERENCE_REVIEW"]
    none=[r for r in rows_out if r["disposition"]=="NO_DIRECT_READ_CANDIDATE_FOUND"]
    upgrade=[]
    for r in confirmed:
        for c in r["direct_candidate_details"]:
            upgrade.append({
                "schema":"sh705x-direct-reader-upgrade-candidate-v1",
                "candidate_id":c.get("candidate_id"),"target_rom_sha256":rom_sha,
                "address_space":c.get("address_space"),"object_base":c.get("object_base"),
                "object_base_hex":c.get("object_base_hex"),
                "element_width_bytes":c.get("element_width_bytes"),
                "discovery_class":c.get("discovery_class"),
                "reader_sites":[f"0x{int(x):05X}" for x in c.get("reader_sites",[])],
                "observation_count":len(c.get("observations") or []),
                "observed_offsets":c.get("observed_offsets"),
                "minimum_observed_span_bytes":c.get("minimum_observed_span_bytes"),
                "extent_bytes":None,"dimensions":None,"extent_status":"NOT_PROVEN",
                "donor_xdf_address":r["address_hex"],"donor_xdf_title":r["title"],
                "donor_xdf_confidence":r["xdf_confidence"],
                "donor_expected_geometry":{"rows":r["rows"],"cols":r["cols"],"element_bits":r["element_bits"]},
                "donor_geometry_is_target_proof":False,"target_physical_semantics":"UNRESOLVED",
                "target_read_instruction_observed":True,"evidence_ref":direct["tool"]["evidence_ref"],
            })

    cols=["address_hex","end_exclusive_hex","title","xdf_confidence","xdf_categories","rows","cols","element_bits","expected_bytes",
          "target_raw_min","target_raw_max","target_raw_distinct_values","target_raw_sha256",
          "direct_candidate_same_base_count","direct_candidate_same_base_width_match_count",
          "direct_reader_observation_count","direct_reader_site_count","direct_reader_pcs",
          "observed_byte_offsets","observed_offsets_inside_xdf_extent","max_observed_span_bytes",
          "xdf_extent_end_reached_by_observation","all_xdf_cell_offsets_observed","disposition","semantic_promotion"]
    write_tsv(OUT/"xdf_unmatched_direct_reader_crosswalk.tsv",rows_out,cols)
    upcols=list(upgrade[0].keys()) if upgrade else ["schema","candidate_id","target_rom_sha256","address_space","object_base","object_base_hex","element_width_bytes","discovery_class","reader_sites","observation_count","observed_offsets","minimum_observed_span_bytes","extent_bytes","dimensions","extent_status","donor_xdf_address","donor_xdf_title","donor_xdf_confidence","donor_expected_geometry","donor_geometry_is_target_proof","target_physical_semantics","target_read_instruction_observed","evidence_ref"]
    write_tsv(OUT/"scanner_upgrade_confirmed.tsv",upgrade,upcols)
    summary={
        "schema":"237109BE2C-xdf-direct-reader-review-v1",
        "target":{"sha256":rom_sha,"size_bytes":len(rom),"code_start":f"0x{CODE_START:05X}","data_window":[f"0x{DATA_LOW:05X}",f"0x{DATA_HIGH:05X}"]},
        "xdf":{"sha256":xdf_sha,"title":xdf["deftitle"]},
        "helper_scan":{"helper_count":len(helpers),"call_count":len(calls),"unique_table_bases":len(helper_bases)},
        "direct_reader_coverage":direct.get("coverage"),
        "xdf_helper_unmatched_count":len(rows_out),"direct_read_confirmed_count":len(confirmed),
        "direct_read_overlap_review_count":len(overlaps),"no_direct_read_candidate_count":len(none),
        "confirmed_upgrade_record_count":len(upgrade),
        "full_xdf_extent_observed_count":sum(bool(r["all_xdf_cell_offsets_observed"]) for r in confirmed),
        "end_of_xdf_extent_reached_count":sum(bool(r["xdf_extent_end_reached_by_observation"]) for r in confirmed),
        "policy":[
            "DIRECT_READ_CONFIRMED means a target code-derived ROM pointer and modeled read resolve to the XDF base with matching element width.",
            "Direct reads remain a separate scanner discovery class, not helper candidates.",
            "XDF geometry, labels and confidence are donor hints; target dimensions, extent and physical semantics are not promoted.",
            "One or more direct reads do not prove every cell is used; full-extent observed means each XDF cell offset is touched by the bounded static scan.",
            "The data window is specific to this decoded target image and is not a universal SH7058 boundary."
        ],
        "outputs":{"direct_reader_discovery":"direct_reader_discovery.json","crosswalk":"xdf_unmatched_direct_reader_crosswalk.tsv","upgrade_queue":"scanner_upgrade_confirmed.tsv"}
    }
    (OUT/"summary.json").write_text(json.dumps(summary,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    lines=["# 237109BE2C — XDF helper-scanner omissions / direct-reader review","",
           f"- Target SHA-256: {rom_sha}",f"- Code start: 0x{CODE_START:05X}",
           f"- Data window: [0x{DATA_LOW:05X},0x{DATA_HIGH:05X})",
           f"- XDF entries missing from helper scan: {len(rows_out)}",
           f"- Direct reads confirmed at exact base and width: {len(confirmed)}",
           f"- Overlap/interior-reference review: {len(overlaps)}",
           f"- No direct read candidate found in this pass: {len(none)}",
           f"- Upgrade queue records: {len(upgrade)}","","## Confirmed direct-reader omissions","",
           "| Address | XDF item | Confidence | Shape hint | Reader sites | Observed span | Disposition |",
           "|---|---|---:|---:|---:|---:|---|"]
    for r in confirmed:
        lines.append(f"| {r['address_hex']} | {r['title']} | {r['xdf_confidence']} | {r['rows']}x{r['cols']} U{r['element_bits']} | {r['direct_reader_site_count']} | {r['max_observed_span_bytes']} B | {r['disposition']} |")
    lines += ["","## Overlap / interior references","",
              "| XDF address | XDF item | Direct object base(s) |",
              "|---|---|---|"]
    for r in overlaps:
        bases=sorted({c.get("object_base_hex") for c in r["overlap_candidate_details"]})
        lines.append(f"| {r['address_hex']} | {r['title']} | {', '.join(bases)} |")
    lines += ["","## No direct-reader candidate in this pass",
              "These are unresolved, not disproved. The bounded scan only covers code-derived pointer seeds and the declared data window; other addressing patterns or paths may remain.",""]
    for r in none: lines.append(f"- {r['address_hex']} — {r['title']} ({r['rows']}x{r['cols']} U{r['element_bits']})")
    lines += ["","## Scanner-upgrade policy",
              "- Only exact-base, matching-width target read candidates enter scanner_upgrade_confirmed.tsv.",
              "- The new discovery class remains DIRECT_* and is separate from interpolation-helper roots.",
              "- Donor geometry/labels remain hints; no dimensions, extents or physical semantics are promoted.",
              "- Flat/inactive and [?] entries are not automatically made tunable maps.",""]
    (OUT/"REPORT.md").write_text("\n".join(lines),encoding="utf-8")
    print(json.dumps({"out_dir":str(OUT),"summary":summary,"confirmed":[{k:r[k] for k in ("address_hex","title","xdf_confidence","rows","cols","element_bits","direct_reader_pcs","observed_byte_offsets","disposition")} for r in confirmed]},indent=2,sort_keys=True))

if __name__=="__main__":
    try: main()
    except Exception as e:
        (OUT/"failure.txt").write_text(f"{type(e).__name__}: {e}\n{traceback.format_exc()}",encoding="utf-8")
        raise
