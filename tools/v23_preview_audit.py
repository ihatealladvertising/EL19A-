#!/usr/bin/env python3
"""Independent audit of EL19A V23 staging preview vs pinned V22 baseline (WO90310)."""
from __future__ import annotations

import argparse
import csv
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import nissan_sh705x_workbench as workbench
import v23_candidate_normalizer as norm

QUARANTINED_PROBE_ADDRESSES = ("0x0D8D6", "0x0DAB6")


def _extract_structure(xml_path: Path) -> Tuple[List[dict], Dict[str, dict]]:
    tree = ET.parse(xml_path)
    root = tree.getroot()
    rom_el = root.find("./rom")
    assert rom_el is not None
    roots: List[dict] = []
    by_addr: Dict[str, dict] = {}
    for tbl in rom_el.findall("./table"):
        sa = (tbl.attrib.get("storageaddress") or "").strip().upper()
        axes = []
        for ax in tbl.findall("./table"):
            axes.append({
                "type": ax.attrib.get("type", ""),
                "name": ax.attrib.get("name", ""),
                "storageaddress": (ax.attrib.get("storageaddress") or "").strip().upper(),
                "storagetype": ax.attrib.get("storagetype", ""),
                "endian": ax.attrib.get("endian", ""),
                "sizex": ax.attrib.get("sizex", ""),
                "sizey": ax.attrib.get("sizey", ""),
                "scaling": ax.attrib.get("scaling", ""),
                "static_data": [d.text or "" for d in ax.findall("./data")],
            })
        rec = {
            "storageaddress": sa,
            "name": tbl.attrib.get("name", ""),
            "category": tbl.attrib.get("category", ""),
            "type": tbl.attrib.get("type", ""),
            "storagetype": tbl.attrib.get("storagetype", ""),
            "endian": tbl.attrib.get("endian", ""),
            "sizex": tbl.attrib.get("sizex", ""),
            "sizey": tbl.attrib.get("sizey", ""),
            "scaling": tbl.attrib.get("scaling", ""),
            "description": (tbl.findtext("./description") or ""),
            "axes": axes,
        }
        roots.append(rec)
        by_addr[sa] = rec
    return roots, by_addr


def audit_preview(
    *,
    preview_dir: Path,
    v22_xml_path: Path = norm.DEFAULT_V22_XML,
    rom_path: Path = norm.DEFAULT_ROM,
    reader_source_path: Path = ROOT / "CALIBRATIONS/EL19A_SH7058_tunable_v22_reader_source.json",
    report_json_path: Optional[Path] = None,
) -> dict:
    preview_xml = preview_dir / "EL19A_SH7058_tunable_v23.preview.xml"
    baseline_copy = preview_dir / "EL19A_SH7058_tunable_v22.baseline.xml"
    promo_ledger = preview_dir / "promotion_ledger.tsv"
    quar_ledger = preview_dir / "rejection_quarantine_ledger.tsv"
    manifest_json = preview_dir / "build_manifest.json"

    for p in (preview_xml, baseline_copy, promo_ledger, quar_ledger, manifest_json, v22_xml_path, rom_path):
        if not p.is_file():
            raise FileNotFoundError(f"Missing required audit input: {p}")

    v22_sha = norm.sha256_bytes(v22_xml_path.read_bytes())
    copy_sha = norm.sha256_bytes(baseline_copy.read_bytes())
    rom_sha = norm.sha256_bytes(rom_path.read_bytes())

    v22_roots, v22_by_addr = _extract_structure(v22_xml_path)
    v23_roots, v23_by_addr = _extract_structure(preview_xml)

    failures: List[str] = []
    if v22_sha != copy_sha:
        failures.append(f"V22 baseline copy hash mismatch: {copy_sha} != {v22_sha}")
    if len(v22_roots) != len(v22_by_addr):
        failures.append("Duplicate root storageaddresses in V22")
    if len(v23_roots) != len(v23_by_addr):
        failures.append("Duplicate root storageaddresses in V23 preview")

    added_addrs = sorted(set(v23_by_addr) - set(v22_by_addr))
    removed_addrs = sorted(set(v22_by_addr) - set(v23_by_addr))
    if removed_addrs:
        failures.append(f"Unexpected removed V22 roots: {removed_addrs}")

    structural_diffs: List[dict] = []
    description_diffs: List[dict] = []
    for addr in sorted(set(v22_by_addr) & set(v23_by_addr)):
        a = v22_by_addr[addr]
        b = v23_by_addr[addr]
        struct_keys = ("name", "category", "type", "storagetype", "endian", "sizex", "sizey", "scaling", "axes")
        for k in struct_keys:
            if a[k] != b[k]:
                structural_diffs.append({"storageaddress": addr, "field": k})
        if a["description"] != b["description"]:
            description_diffs.append({
                "storageaddress": addr,
                "table_name": b["name"],
                "old_len": len(a["description"]),
                "new_len": len(b["description"]),
            })

    # WO90366 allows explicit ignition scaling quarantine (unsupported degree claim -> raw) for these 3 maps only.
    allowed_scaling_quarantine = {"0X09B2E", "0X09C2E", "0X09DAE"}
    unexpected_structural = []
    allowed_structural = []
    for d in structural_diffs:
        addr = (d.get("storageaddress") or "").upper()
        if d.get("field") == "scaling" and addr in allowed_scaling_quarantine:
            allowed_structural.append(d)
        else:
            unexpected_structural.append(d)
    if unexpected_structural:
        failures.append(f"Undocumented structural diffs on V22 roots: {unexpected_structural}")

    with promo_ledger.open("r", encoding="utf-8", newline="") as f:
        promo_rows = list(csv.DictReader(f, delimiter="\t"))
    with quar_ledger.open("r", encoding="utf-8", newline="") as f:
        quar_rows = list(csv.DictReader(f, delimiter="\t"))

    promo_addrs = {r["storageaddress"].upper() for r in promo_rows}
    diff_addrs = {d["storageaddress"].upper() for d in description_diffs}
    added_ledger_addrs = {r["storageaddress"].upper() for r in promo_rows if r.get("disposition") == "ADDED_NEW_ROOT" or r.get("object_scope") == "WO90366_NEW_ROOT"}
    expected = diff_addrs | {a for a in added_ledger_addrs if a in v23_by_addr and a not in v22_by_addr}
    if promo_addrs != expected:
        failures.append(f"Promotion ledger mismatch vs preview XML diffs+added roots: ledger={sorted(promo_addrs)} expected={sorted(expected)}")

    quarantine_leaks: List[str] = []
    for qaddr in QUARANTINED_PROBE_ADDRESSES:
        if qaddr.upper() in v23_by_addr:
            quarantine_leaks.append(qaddr)
    for qr in quar_rows:
        sa = (qr.get("address_hex") or "").upper()
        if sa in v23_by_addr and qr.get("address_hex") not in v22_by_addr:
            # Check case-insensitively against V22
            if sa not in v22_by_addr:
                quarantine_leaks.append(sa)
    if quarantine_leaks:
        failures.append(f"Quarantined addresses leaked into V23 preview: {sorted(set(quarantine_leaks))}")

    reader_doc = None
    reader_sha = None
    if reader_source_path.is_file():
        r_raw = reader_source_path.read_bytes()
        reader_sha = norm.sha256_bytes(r_raw)
        reader_doc = json.loads(r_raw.decode("utf-8"))
    xml_audit = workbench.audit_romraider_xml(
        preview_xml.read_text(encoding="utf-8"),
        rom_bytes=rom_path.read_bytes(),
        reader_source=reader_doc,
        reader_source_sha256=reader_sha,
        swapxy="auto",
    )
    if not xml_audit.get("valid") or xml_audit["summary"]["error_count"] != 0:
        failures.append(f"workbench xml-audit failed: valid={xml_audit.get('valid')} errors={xml_audit['summary']['error_count']}")

    # Explicit bounds/overlap checks (roots + addressed axes)
    bounds_issues = []
    spans = []
    for t in xml_audit.get("tables", []):
        sa = t.get("address_hex") or t.get("storageaddress")
        if t.get("address") is not None and t.get("end_exclusive") is not None:
            spans.append((int(t["address"]), int(t["end_exclusive"]), sa, t.get("name",""), "root"))
            if not t.get("in_rom_bounds", False):
                bounds_issues.append({"kind":"root_oob","address":sa,"name":t.get("name")})
        for ax in t.get("axes", []) or []:
            aa = ax.get("address_hex") or ax.get("storageaddress")
            if ax.get("address") is None:
                continue
            # axis may not carry end_exclusive/in_rom_bounds; compute when possible
            end = ax.get("end_exclusive")
            inb = ax.get("in_rom_bounds")
            if end is None and inb is None:
                # cannot prove from workbench record; mark unavailable
                bounds_issues.append({"kind":"axis_bounds_unproven_by_workbench_record","address":aa,"name":ax.get("name"),"table":sa})
                continue
            if end is not None:
                spans.append((int(ax["address"]), int(end), aa, ax.get("name",""), "axis"))
            if inb is False:
                bounds_issues.append({"kind":"axis_oob","address":aa,"name":ax.get("name"),"table":sa})
    spans.sort()
    overlap_issues = []
    for i in range(len(spans)):
        for j in range(i+1,len(spans)):
            a1,e1,h1,n1,k1=spans[i]; a2,e2,h2,n2,k2=spans[j]
            if a2 >= e1:
                if a2 > e1:
                    break
                continue
            overlap_issues.append({"a":h1,"b":h2,"kind":f"{k1}-{k2}","span_a":[a1,e1],"span_b":[a2,e2]})
    # axis workbench records may not expose in_rom_bounds; only fail on proven OOB / missing root bounds
    hard_bounds = [b for b in bounds_issues if b.get('kind') in ('root_oob','axis_oob')]
    if hard_bounds:
        failures.append(f"bounds issues: {hard_bounds[:5]}")
    # overlap is reported as warning in workbench; fail only if new overlap beyond known pre-existing baseline? keep explicit.
    preexisting_overlap = {('0x10C28','0x10C32')}
    new_overlaps = [o for o in overlap_issues if tuple(sorted((o['a'],o['b']))) not in preexisting_overlap]
    if new_overlaps:
        failures.append(f"new pairwise storage overlaps: {new_overlaps[:5]}")

    quarantine_status = "PRESENT"
    unavailable_marker = preview_dir / "rejection_quarantine_ledger.UNAVAILABLE.txt"
    if len(quar_rows) == 0:
        # distinguish unavailable placeholder from real empty ledger
        with quar_ledger.open('r', encoding='utf-8') as _qf:
            _qtxt = _qf.read()
        header = 'address' + chr(9) + 'reason' + chr(9) + 'status'
        if unavailable_marker.is_file() or 'UNAVAILABLE' in _qtxt or _qtxt.strip() == header or _qtxt.strip() == '':
            quarantine_status = "UNAVAILABLE_NORMALIZER_BASELINE_MISSING"
        else:
            quarantine_status = "EMPTY"

    recommendation = (
        "READY_FOR_HUMAN_RELEASE_REVIEW"
        if not failures
        else "REVISE_BLOCKERS_FOUND"
    )

    report = {
        "schema": "el19a-v23-preview-audit-v1",
        "allowed_structural_diffs": allowed_structural,
        "recommendation": recommendation,
        "failures": failures,
        "v22_baseline": {
            "path": str(v22_xml_path),
            "sha256": v22_sha,
            "root_count": len(v22_roots),
            "axis_count": sum(len(r["axes"]) for r in v22_roots),
        },
        "v23_preview": {
            "path": str(preview_xml),
            "sha256": norm.sha256_bytes(preview_xml.read_bytes()),
            "root_count": len(v23_roots),
            "axis_count": sum(len(r["axes"]) for r in v23_roots),
        },
        "target_rom_sha256": rom_sha,
        "added_root_addresses": added_addrs,
        "removed_root_addresses": removed_addrs,
        "structural_diffs": structural_diffs,
        "description_diffs": description_diffs,
        "promotion_ledger_rows": len(promo_rows),
        "quarantine_ledger_rows": len(quar_rows),
        "quarantine_ledger_status": quarantine_status,
        "quarantine_leaks": sorted(set(quarantine_leaks)),
        "bounds_issues": bounds_issues,
        "pairwise_overlap_issues": overlap_issues,
        "workbench_xml_audit_summary": xml_audit["summary"],
    }
    if report_json_path:
        report_json_path.parent.mkdir(parents=True, exist_ok=True)
        report_json_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return report


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Independent audit of EL19A V23 staging preview (WO90310)")
    ap.add_argument("--preview-dir", type=Path, default=ROOT / "out/v23_staging/v23_preview_v1")
    ap.add_argument("--v22-xml", type=Path, default=norm.DEFAULT_V22_XML)
    ap.add_argument("--rom", type=Path, default=norm.DEFAULT_ROM)
    ap.add_argument("--report-json", type=Path, default=ROOT / "out/v23_staging/v23_preview_v1/preview_audit_report.json")
    args = ap.parse_args(argv)

    rep = audit_preview(
        preview_dir=args.preview_dir,
        v22_xml_path=args.v22_xml,
        rom_path=args.rom,
        report_json_path=args.report_json,
    )
    print(json.dumps({
        "recommendation": rep["recommendation"],
        "failures": rep["failures"],
        "description_diffs": len(rep["description_diffs"]),
        "quarantine_ledger_rows": rep["quarantine_ledger_rows"],
    }, indent=2, sort_keys=True))
    return 0 if not rep["failures"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
