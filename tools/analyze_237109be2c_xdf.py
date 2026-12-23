# Re-run trigger after staging the exact main-branch 237109BE2C.bin blob.
#!/usr/bin/env python3
"""Run SH705x automatic scanners on 237109BE2C and compare their output to 19BE2A.xdf."""
from __future__ import annotations
import csv, hashlib, json, subprocess, sys, traceback, xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(ROOT / "lib" / "romtool")]
from nissan_xdf import parse_xdf
from sh705x_rom_loader import parse_nissan_metadata

TARGET = ROOT / "237109BE2C.bin"
XDF = ROOT / "19BE2A.xdf"
OUT = ROOT / "dist" / "237109BE2C_xdf_comparison"
OUT.mkdir(parents=True, exist_ok=True)
TARGET_SHA = "f9b4514777d6dcf53e236675d1911b31700be34dba46e40cca70cf5de58efbde"
XDF_SHA = "dbcb2a03a949b65fb68aff3298fa8c57aa62efabf6fdef8d8625921bddf11b96"

def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()

def run(name: str, args: list[str]) -> dict:
    p = subprocess.run([sys.executable, *args], cwd=ROOT, text=True, capture_output=True)
    (OUT / f"{name}.stdout.txt").write_text(p.stdout, encoding="utf-8")
    (OUT / f"{name}.stderr.txt").write_text(p.stderr, encoding="utf-8")
    if p.returncode:
        raise RuntimeError(f"{name} failed ({p.returncode}); inspect captured logs")
    return {"name": name, "exit_code": p.returncode, "argv": [sys.executable, *args]}

def iv(v):
    if v is None or v == "": return None
    if isinstance(v, int): return v
    try: return int(str(v), 0)
    except Exception:
        try: return int(str(v), 16)
        except Exception: return None

def width(t):
    s = str(t or "").lower()
    return 8 if s.endswith("8") else 16 if s.endswith("16") else 32 if s.endswith("32") else None

def geom_match(g, bits, rows, cols):
    if width(g.get("element_type") or g.get("type")) != bits:
        return False, "element_width_mismatch"
    d1, d2 = iv(g.get("dim1")), iv(g.get("dim2"))
    if d1 is None or d2 is None:
        return (iv(g.get("byte_length")) == bits // 8 * rows * cols,
                "byte_extent_match_dimensions_unresolved")
    if (d1, d2) == (rows, cols): return True, "exact_geometry"
    if (d1, d2) == (cols, rows): return True, "transposed_geometry"
    return False, "dimension_mismatch"

def read_auto_xml(path):
    p = Path(path) if path else None
    if not p or not p.is_file(): return []
    root = ET.parse(p).getroot()
    found = []
    for rom in root.findall("rom"):
        for node in list(rom):
            if not isinstance(node.tag, str) or node.tag.lower() != "table": continue
            a = iv(node.get("storageaddress") or node.get("address"))
            if a is None: continue
            found.append({"address": a, "name": node.get("name", ""),
                          "storagetype": node.get("storagetype") or node.get("type", ""),
                          "sizex": iv(node.get("sizex")), "sizey": iv(node.get("sizey"))})
    return found

def main():
    if not TARGET.is_file() or not XDF.is_file():
        raise FileNotFoundError("Repository BIN or XDF is missing")
    rom, xdf_bytes = TARGET.read_bytes(), XDF.read_bytes()
    target_sha, xdf_sha = sha(rom), sha(xdf_bytes)
    if len(rom) != 0x100000 or target_sha != TARGET_SHA:
        raise ValueError(f"Target identity mismatch: {len(rom)} bytes, {target_sha}")
    if xdf_sha != XDF_SHA and xdf_sha != "92b5e0abb4a6659381d431d05c3269f4266c5450801e166de721ee3167e7b40c":
        raise ValueError(f"Unexpected XDF hash: {xdf_sha}")

    # Existing workbench scanner as the bounded baseline.
    wb = run("workbench_scan", [
        "tools/nissan_sh705x_workbench.py", "scan", str(TARGET),
        "--json", str(OUT / "workbench_scan.json"),
        "--catalogue", str(OUT / "workbench_catalogue.json"),
        "--manifest", str(OUT / "workbench_manifest.json"),
        "--include-scalars",
    ])

    # Context-aware hybrid scan: helper structures plus independent pattern vectors.
    context_dir = OUT / "context_scan"
    ctx = run("context_aware_scan", [
        "tools/context_aware_scantool.py", "--rom", str(TARGET),
        "--out-dir", str(context_dir), "--profile", "SH7058",
        "--scan-strategy", "hybrid", "--helper-call-flow-mode", "cfg",
    ])
    cat = json.loads((context_dir / "catalogue.json").read_text(encoding="utf-8"))
    ctx_manifest = json.loads((context_dir / "run_manifest.json").read_text(encoding="utf-8"))
    pattern = json.loads((context_dir / "pattern_axis_discovery.json").read_text(encoding="utf-8"))

    # Consensus definition preview consumes the context scan's axis decisions.
    from auto_define_rom import auto_define_rom
    auto_dir = OUT / "auto_definition"
    auto = auto_define_rom(
        TARGET, out_dir=auto_dir, stem="237109BE2C",
        kb_path=OUT / "nissan_sh705x_kb.json.gz", repo_root=ROOT,
        mode="consensus", output_type="definition", flow_mode="cfg",
        scan_type="standard",
        axis_isolation_jsonl=context_dir / "axis_isolation.jsonl",
        table_binding_decisions=context_dir / "table_binding_decisions.json",
        strict=True, ncfc_index_path=ROOT / "out" / "ncfc" / "ncfc_unified_index_v1.json.gz",
    )
    (OUT / "auto_definition_result.json").write_text(
        json.dumps(auto, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    xdf = parse_xdf(XDF)
    candidates, axes = cat.get("candidates") or [], cat.get("axes") or []
    by_base = {}
    for c in candidates:
        a = iv(c.get("base") if c.get("base") is not None else c.get("file_offset"))
        if a is not None: by_base.setdefault(a, []).append(c)
    axis_by_addr = {}
    for a in axes:
        p = iv(a.get("address"))
        if p is not None: axis_by_addr.setdefault(p, []).append(a)
    wb_cat = json.loads((OUT / "workbench_catalogue.json").read_text(encoding="utf-8"))
    wb_candidates = wb_cat.get("candidates") or []
    auto_xml = auto.get("outputs", {}).get("xml_path")
    auto_rows = read_auto_xml(auto_xml)
    auto_by_addr = {}
    for r in auto_rows: auto_by_addr.setdefault(r["address"], []).append(r)

    records = []
    for item in xdf["items"]:
        z = item.z
        if z is None: continue
        a, bits, rows, cols = int(z.address), int(z.bits), int(z.rows), int(z.cols)
        n = bits // 8 * rows * cols
        in_bounds = 0 <= a and a + n <= len(rom)
        raw = rom[a:a+n] if in_bounds else b""
        direct = by_base.get(a, [])
        gdetails = []
        for c in direct:
            for g in c.get("geometry_variants") or []:
                ok, why = geom_match(g, bits, rows, cols)
                gdetails.append({"candidate_id": c.get("candidate_id"), "geometry": g,
                                 "match": ok, "reason": why})
        categories = item.categories or []
        is_axis = any("axis" in str(x).lower() for x in categories) or item.core_title.lower().startswith("axis @")
        wb_direct = [c for c in wb_candidates
                     if iv(c.get("base") if c.get("base") is not None else c.get("file_offset")) == a]
        records.append({
            "kind": item.kind, "is_axis_definition": is_axis, "address": a,
            "address_hex": f"0x{a:05X}", "title": item.title, "core_title": item.core_title,
            "confidence": item.confidence, "categories": categories,
            "rows": rows, "cols": cols, "element_bits": bits, "byte_length": n,
            "equation": item.z_axis.equation if item.z_axis else item.equation,
            "units": item.z_axis.units if item.z_axis and item.z_axis.units else item.units,
            "in_bounds_in_target": in_bounds,
            "target_raw_sha256_at_xdf_offset": sha(raw) if in_bounds else "",
            "target_raw_distinct_bytes_at_xdf_offset": len(set(raw)) if raw else 0,
            "context_same_address_candidate_count": len(direct),
            "context_same_address_geometry_match_count": sum(1 for x in gdetails if x["match"]),
            "context_geometry_details": gdetails,
            "context_same_address_axis_count": len(axis_by_addr.get(a, [])),
            "workbench_same_address_candidate_count": len(wb_direct),
            "auto_xml_same_address_root_count": len(auto_by_addr.get(a, [])),
            "auto_xml_same_address_roots": auto_by_addr.get(a, []),
        })

    cal_tables = [r for r in records if r["kind"] == "table" and not r["is_axis_definition"]]
    axis_tables = [r for r in records if r["kind"] == "table" and r["is_axis_definition"]]
    counts = {
        "xdf_embedded_items": len(records),
        "xdf_tables_with_embedded_data": sum(1 for x in xdf["items"] if x.kind == "table"),
        "xdf_calibration_tables": len(cal_tables),
        "xdf_axis_definitions": len(axis_tables),
        "xdf_constants_flags_with_data": sum(1 for x in records if x["kind"] != "table"),
        "xdf_confidence_counts": dict(Counter(x["confidence"] for x in records)),
        "context_helper_table_candidates": len(candidates),
        "context_helper_axes": len(axes),
        "context_pattern_vectors": len(pattern.get("vectors") or []),
        "workbench_candidates": len(wb_candidates),
        "auto_definition_table_count": (auto.get("export_summary") or {}).get("table_count"),
        "auto_definition_axis_count": (auto.get("export_summary") or {}).get("axis_count"),
        "auto_definition_valid": (auto.get("validation") or {}).get("valid"),
        "auto_definition_kb": auto.get("kb"),
        "xdf_calibration_tables_exact_addr_geometry_match": sum(1 for x in cal_tables if x["context_same_address_geometry_match_count"]),
        "xdf_calibration_tables_addr_match_geometry_mismatch": sum(1 for x in cal_tables if x["context_same_address_candidate_count"] and not x["context_same_address_geometry_match_count"]),
        "xdf_calibration_tables_no_context_candidate_at_addr": sum(1 for x in cal_tables if not x["context_same_address_candidate_count"]),
        "xdf_axis_definitions_with_scanner_axis_at_same_addr": sum(1 for x in axis_tables if x["context_same_address_axis_count"]),
        "xdf_calibration_tables_with_auto_xml_root_at_same_addr": sum(1 for x in cal_tables if x["auto_xml_same_address_root_count"]),
    }

    tsv = OUT / "xdf_to_target_scanner_crosswalk.tsv"
    cols = ["kind", "is_axis_definition", "address_hex", "title", "confidence", "categories",
            "rows", "cols", "element_bits", "byte_length", "equation", "units",
            "in_bounds_in_target", "target_raw_sha256_at_xdf_offset",
            "target_raw_distinct_bytes_at_xdf_offset", "context_same_address_candidate_count",
            "context_same_address_geometry_match_count", "context_same_address_axis_count",
            "workbench_same_address_candidate_count", "auto_xml_same_address_root_count"]
    with tsv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, delimiter="\t", extrasaction="ignore")
        w.writeheader()
        for r in records:
            x = dict(r); x["categories"] = ";".join(r["categories"])
            w.writerow(x)

    best = sorted(cal_tables, key=lambda x: (
        bool(x["context_same_address_geometry_match_count"]),
        bool(x["auto_xml_same_address_root_count"]),
        x["confidence"] in ("OK", "~"),
    ), reverse=True)
    meta = parse_nissan_metadata(rom)
    summary = {
        "schema": "237109be2c-xdf-scan-comparison-v1",
        "target": {"file": TARGET.name, "size_bytes": len(rom), "sha256": target_sha,
                   "fid": meta.get("fid"), "fid_cpu": meta.get("fid_cpu"),
                   "dat_software_id": "2X61B9YN11", "dat_part_number": "19BE2C00000",
                   "bootloader_transported": False, "low_flash_0x00000_0x081ff": "FF padding"},
        "xdf": {"file": XDF.name, "sha256": xdf_sha, "deftitle": xdf.get("deftitle"),
                "fileversion": xdf.get("fileversion"), "base_offset": xdf.get("base_offset")},
        "runs": [wb, ctx, {"name": "auto_define_rom", "exit_code": 0,
                 "mode": auto.get("mode"), "output_type": auto.get("output_type"),
                 "flow_mode": auto.get("flow_mode"), "elapsed_seconds": auto.get("elapsed_seconds"),
                 "outputs": auto.get("outputs")}],
        "context_stages": ctx_manifest.get("stages"),
        "counts": counts,
        "top_direct_address_matches": best[:100],
        "limitations": [
            "19BE2A.xdf is a VQ40DE donor definition, not a target-native 237109BE2C definition.",
            "The XDF carries addresses, geometry, equations and descriptions but not the donor ROM table payloads.",
            "An exact address and geometry match is structural correspondence only; it does not prove transferred semantics, units or scaling.",
            "Missing direct matches can still be relocated or structurally different; they are not evidence of absence.",
            "Auto-generated XML is a consensus preview and is not ECU flash content or programming approval.",
        ],
    }
    (OUT / "comparison_summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True)+"\n", encoding="utf-8")
    report = [
        "# 237109BE2C BIN vs 19BE2A XDF",
        "",
        f"Target SHA-256: {target_sha}",
        f"Target FID / CPU: {meta.get('fid')} / {meta.get('fid_cpu')}",
        f"XDF SHA-256: {xdf_sha}",
        f"XDF title: {xdf.get('deftitle')}",
        "",
        "## Counts",
    ]
    report += [f"- {k}: {json.dumps(v, sort_keys=True)}" for k, v in counts.items()]
    report += ["", "## Best direct-address calibration-table matches",
               "", "| XDF address | XDF item | confidence | geometry | scanner candidates | geometry matches | auto XML roots |",
               "|---|---|---:|---:|---:|---:|---:|"]
    for r in best[:60]:
        report.append(f"| {r['address_hex']} | {r['core_title']} | {r['confidence']} | "
                      f"{r['rows']}x{r['cols']} U{r['element_bits']} | "
                      f"{r['context_same_address_candidate_count']} | "
                      f"{r['context_same_address_geometry_match_count']} | "
                      f"{r['auto_xml_same_address_root_count']} |")
    report += ["", "## Caveats"] + [f"- {x}" for x in summary["limitations"]] + [""]
    (OUT / "REPORT.md").write_text("\n".join(report), encoding="utf-8")
    print(json.dumps({"out_dir": str(OUT), "counts": counts,
                      "auto_xml": auto_xml, "report": str(OUT / "REPORT.md"),
                      "crosswalk": str(tsv)}, indent=2, sort_keys=True))

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        (OUT / "failure.txt").write_text(f"{type(exc).__name__}: {exc}\n{traceback.format_exc()}", encoding="utf-8")
        raise
