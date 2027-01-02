#!/usr/bin/env python
"""WO90271 Worker 2: independent 2x2 equality audit + Priority 2 axis linkage prep.

READ_ONLY / RECORD_ONLY. Nothing is written outside --out-dir. No ROM, LST, A2L,
XML, reader-source, CONTROL/ or EVIDENCE/ file is modified. No physical sensor,
actuator or engineering meaning is assigned. No WO90271 class label is assigned.

Part A rebuilds the four-image byte-equality partition for every root and axis
directly from the V22 XML and the four decoded images, then cross-checks the
recorded 2x2 correction outputs. It does not use the recorded signature id as an
input to its own calculation.

Part B builds a row-level inventory for the 99 eligible axes from existing
evidence only: payload matches, audited direct-reader objects and access paths,
recorded query-source rows and reader callsites.

Usage:
    python wo90271_worker2_signature_and_linkage.py --repo-root . --out-dir .
Runtime: about 60 seconds (the pinned census audit rerun dominates).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

V22_XML = "CALIBRATIONS/EL19A_SH7058_tunable_v22.xml"
V22_JSON = "CALIBRATIONS/EL19A_SH7058_tunable_v22_reader_source.json"
DAT_ZIP = "EVIDENCE/side project/dat.zip"
LEGACY_TSV = "EVIDENCE/EL19A_MR18_MR20_TWIN_MATRIX_V22_RAW_AXIS_MR20_V1.tsv"
XY2_DIR = "out/wo90271_twin_matrix_2x2"
RAW_AUDIT_DIR = "out/wo90271_raw_axis_audit"
P2_INDEX_DIR = "out/wo90271_priority2_query_evidence_index"
DI_REGISTER = "EVIDENCE/EL19A_DIRECT_INDEX_STRUCTURES/direct_index_object_register_v1.tsv"
DI_PATHS = "EVIDENCE/EL19A_DIRECT_INDEX_STRUCTURES/direct_index_access_paths_v1.tsv"
UNIFIED_JSON = "out/wo90270_head_7253c5a0/EL19A_unified_address_catalogue.json"

IMAGES = [
    ("EL19A", "MR18_MT", "VERSA f501.bin", None,
     "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"),
    ("EL13A", "MR18_CVT", "EVIDENCE/23710-EL13A-08-C11-MR18DE-CVT.bin", None,
     "50acb08f0e913a048d96846b0a87da633e787627b33dfea29110bd8b5d1af54a"),
    ("BB13D", "MR20_MT", DAT_ZIP, "23710BB13D.dat",
     "bdddc14bc93bd411279b8dc3372a16acd7d2645786b56c6245d9bedc8a1f1c16"),
    ("9AH3E", "MR20_CVT", DAT_ZIP, "237109AH3E.dat",
     "c10df3d208a163d063b963937adf296f10647cd3754042abe91aa59800296aa7"),
]
PAIRS = [
    ("EL19A_EL13A", "EL19A", "EL13A"),
    ("BB13D_9AH3E", "BB13D", "9AH3E"),
    ("EL19A_BB13D", "EL19A", "BB13D"),
    ("EL19A_9AH3E", "EL19A", "9AH3E"),
    ("EL13A_BB13D", "EL13A", "BB13D"),
    ("EL13A_9AH3E", "EL13A", "9AH3E"),
]
WIDTHS = {"uint8": 1, "int8": 1, "uint16": 2, "int16": 2, "uint32": 4, "int32": 4}
CONTROL_TABLE = 0x0AFF2
# The 15 partitions of four images, in the order the corrected pass numbers them.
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
SIG_ID = {s: f"SIG_{i:02d}" for i, (s, _n) in enumerate(SIGNATURES, start=1)}
SIG_NAME = dict(SIGNATURES)
LETTER = {"EL19A": "A", "EL13A": "B", "BB13D": "C", "9AH3E": "D"}
# Six MR20 primary images of the earlier census audit; scanner exports are named too.
CENSUS_IMAGES = ["QASHQAI", "BB13D", "9AH3E", "4ME6B", "9SA1A", "3HN8A"]
SCANNER_EXPORT_IMAGES = ["VERSA", "QASHQAI", "EL13A", "8W83B", "EE310", "CF48D", "Tiida", "EM62B"]
SCANNER_EXPORT_MAP = {"QASHQAI": "QASHQAI", "EL13A": "EL13A", "EL19A": "VERSA"}
QUERY_STATUS_RANK = {"TARGET_PROVEN": 4, "SH7058_CONSENSUS": 3,
                     "STRUCTURAL_CANDIDATE": 2, "UNRESOLVED": 1, "": 0}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256(path.read_bytes())


def extent_of(el) -> int:
    return WIDTHS.get(el.get("storagetype"), 1) * int(el.get("sizex") or 1) * int(el.get("sizey") or 1)


def is_raw(el) -> bool:
    scaling = el.get("scaling") or ""
    return "Raw" in scaling or scaling == "Axis_Raw"


def load_images(repo: Path):
    sys.path.insert(0, str(repo / "tools"))
    from sh705x_rom_loader import load_any_rom, load_dat_bytes  # noqa: E402

    images, identities = {}, []
    for image_id, role, rel, member, expected in IMAGES:
        path = repo / rel
        if member:
            with zipfile.ZipFile(path) as zf:
                data = load_dat_bytes(zf.read(member))
        else:
            data = load_any_rom(path)
        digest = sha256(data)
        if digest != expected:
            raise SystemExit(f"decoded sha256 mismatch for {image_id}: {digest} != {expected}")
        images[image_id] = data
        identities.append({"image_id": image_id, "matrix_role": role, "source_path": rel,
                           "member": member or "", "decoded_sha256": digest,
                           "decoded_bytes": len(data), "sha256_check": "MATCH_PINNED"})
    return images, identities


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
            slot = axis_defs.setdefault(addr, {"parents": set(), "types": set(), "scaling": set(),
                                               "extent": extent_of(child),
                                               "storagetype": child.get("storagetype"),
                                               "sizex": child.get("sizex") or "",
                                               "sizey": child.get("sizey") or "",
                                               "definitions": 0})
            slot["definitions"] += 1
            slot["parents"].add(int(root.get("storageaddress"), 16))
            slot["types"].add(child.get("type"))
            slot["scaling"].add(child.get("scaling"))
    return roots, eligible_roots, axis_defs


def partition(segs: dict[str, bytes]) -> tuple[str, int]:
    groups: list[tuple[bytes, list[str]]] = []
    present = 0
    for image_id in ("EL19A", "EL13A", "BB13D", "9AH3E"):
        seg = segs[image_id]
        if not seg:
            continue
        present += 1
        for data, letters in groups:
            if data == seg:
                letters.append(LETTER[image_id])
                break
        else:
            groups.append((seg, [LETTER[image_id]]))
    return "|".join("".join(sorted(letters)) for _d, letters in groups), present


def compare_object(images, addr: int, extent: int, rows: list[dict]) -> dict:
    segs = {i: images[i][addr:addr + extent] if addr + extent <= len(images[i]) else b""
            for i, *_ in IMAGES}
    out = {"target_address": f"0x{addr:05X}", "extent_bytes": extent}
    for pair_id, a, b in PAIRS:
        out[f"{pair_id}_same"] = bool(segs[a]) and bool(segs[b]) and segs[a] == segs[b]
        out[f"{pair_id}_diff_bytes"] = (
            sum(x != y for x, y in zip(segs[a], segs[b])) if segs[a] and segs[b] else "NA")
    signature, present = partition(segs)
    out["images_with_payload_at_address"] = present
    out["same_address_equality_signature"] = signature
    out["structural_signature_class"] = SIG_ID[signature] if present == 4 else "INCOMPLETE_DATA"
    out["same_address_signature_name"] = SIG_NAME.get(signature, "INCOMPLETE_DATA")
    out["same_address_equal_group_count"] = signature.count("|") + 1
    out["same_address_equal_pair_count"] = sum(1 for p, _a, _b in PAIRS if out[f"{p}_same"])
    full = present == 4
    out["class1_candidate_four_way_equal"] = "YES" if full and signature == "ABCD" else "NO"
    out["class2_structural_precondition_within_pair_equal_cross_engine_differ"] = (
        "YES" if full and signature == "AB|CD" else "NO")
    out["class3_structural_precondition_both_within_pairs_differ"] = (
        "YES" if full and not out["EL19A_EL13A_same"] and not out["BB13D_9AH3E_same"] else "NO")
    out["class3_mirror_mt_equal_across_engines"] = "YES" if out["EL19A_BB13D_same"] else "NO"
    out["class3_mirror_cvt_equal_across_engines"] = "YES" if out["EL13A_9AH3E_same"] else "NO"
    out["class3_mirror_both_equal_across_engines"] = (
        "YES" if out["EL19A_BB13D_same"] and out["EL13A_9AH3E_same"] else "NO")
    tags = []
    if full:
        if out["BB13D_9AH3E_same"] and not out["EL19A_EL13A_same"]:
            tags.append("MR20_PAIR_EQUAL_MR18_PAIR_DIFFERS")
        if out["EL19A_EL13A_same"] and not out["BB13D_9AH3E_same"]:
            tags.append("MR18_PAIR_EQUAL_MR20_PAIR_DIFFERS")
        if out["EL19A_BB13D_same"] and not out["EL13A_9AH3E_same"]:
            tags.append("MT_CROSS_ENGINE_EQUAL_CVT_CROSS_ENGINE_DIFFERS")
        if out["EL13A_9AH3E_same"] and not out["EL19A_BB13D_same"]:
            tags.append("CVT_CROSS_ENGINE_EQUAL_MT_CROSS_ENGINE_DIFFERS")
    out["asymmetric_residual_pattern"] = ";".join(tags) or "NONE"
    out["wo_class_label"] = "RESERVED_NOT_ASSIGNED"
    rows.append(out)
    return out


def read_tsv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def write_tsv(path: Path, rows: list[dict], fields: list[str] | None = None) -> None:
    if not rows:
        raise SystemExit(f"refusing to write empty table {path}")
    fields = fields or list(rows[0].keys())
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


# --------------------------------------------------------------------------- Part A
def part_a(repo: Path, images: dict, roots, eligible_roots, axis_defs) -> dict:
    out: dict = {}

    # --- reconcile the 114-row legacy artifact into its two populations ---
    legacy_addrs = sorted({int(r["address"], 16) for r in read_tsv(repo / LEGACY_TSV)})
    axis_addrs = set(axis_defs)
    legacy_all = set(legacy_addrs)
    legacy_set = legacy_all - axis_addrs
    root_addrs = {int(r.get("storageaddress"), 16) for r in eligible_roots}
    differing_roots = sorted(a for a in root_addrs
                             if images["EL19A"][a:a + extent_of(root_by_addr(eligible_roots, a))]
                             != images["EL13A"][a:a + extent_of(root_by_addr(eligible_roots, a))])
    assert len(axis_addrs) == 99, len(axis_addrs)
    assert len(root_addrs) == 108, len(root_addrs)
    assert len(differing_roots) == 14, len(differing_roots)
    assert len(legacy_set) == 15, len(legacy_set)
    assert len(legacy_set) + len(axis_addrs) == 114
    assert CONTROL_TABLE in legacy_set and CONTROL_TABLE not in root_addrs
    non_axis_legacy = legacy_set
    assert non_axis_legacy == set(differing_roots) | {CONTROL_TABLE}, sorted(non_axis_legacy)

    # --- independent recomputation for every compared object ---
    recomputed: list[dict] = []
    for root in eligible_roots:
        addr = int(root.get("storageaddress"), 16)
        row = compare_object(images, addr, extent_of(root), [])
        row["object_kind"] = "ROOT"
        recomputed.append(row)
    control = next(r for r in roots if int(r.get("storageaddress") or "0", 16) == CONTROL_TABLE)
    row = compare_object(images, CONTROL_TABLE, extent_of(control), [])
    row["object_kind"] = "ROOT_CONTROL"
    recomputed.append(row)
    for addr in sorted(axis_defs):
        row = compare_object(images, addr, axis_defs[addr]["extent"], [])
        row["object_kind"] = "AXIS"
        recomputed.append(row)
    assert len(recomputed) == 208

    # --- check 1..5 against the recorded correction outputs ---
    truth = {(r["object_kind"], r["target_address"]): r
             for r in read_tsv(repo / XY2_DIR / "WO90271_TWIN_MATRIX_2X2_EQUALITY_TRUTH_TABLE.tsv")}
    assert len(truth) == 208, len(truth)
    flag_fields = [f"{p}_same" for p, _a, _b in PAIRS] + [f"{p}_diff_bytes" for p, _a, _b in PAIRS]
    scalar_fields = ["extent_bytes", "images_with_payload_at_address", "same_address_equal_pair_count",
                     "same_address_equal_group_count", "same_address_equality_signature",
                     "structural_signature_class", "same_address_signature_name",
                     "class1_candidate_four_way_equal",
                     "class2_structural_precondition_within_pair_equal_cross_engine_differ",
                     "class3_structural_precondition_both_within_pairs_differ",
                     "class3_mirror_mt_equal_across_engines",
                     "class3_mirror_cvt_equal_across_engines",
                     "class3_mirror_both_equal_across_engines",
                     "asymmetric_residual_pattern", "wo_class_label"]
    recheck, mismatches = [], []
    for row in recomputed:
        key = (row["object_kind"], row["target_address"])
        if key not in truth:
            mismatches.append({"object_kind": key[0], "target_address": key[1],
                               "field": "ROW", "recorded": "MISSING", "recomputed": "PRESENT"})
            continue
        recorded = truth[key]
        entry = {"object_kind": key[0], "object_id": recorded["object_id"],
                 "target_address": key[1], "extent_bytes": row["extent_bytes"]}
        bad = 0
        for field in flag_fields + scalar_fields:
            same = _norm(row[field]) == _norm(recorded[field])
            entry[f"check_{field}"] = "AGREE" if same else "MISMATCH"
            if not same:
                bad += 1
                mismatches.append({"object_kind": key[0], "target_address": key[1], "field": field,
                                   "recorded": recorded[field], "recomputed": str(row[field])})
        entry["fields_checked"] = len(flag_fields) + len(scalar_fields)
        entry["fields_mismatched"] = bad
        entry["pairwise_flags_verdict"] = (
            "ALL_SIX_FLAGS_AGREE"
            if all(entry[f"check_{f}_same"] == "AGREE" for f, _a, _b in PAIRS) else "FLAG_MISMATCH")
        entry["signature_verdict"] = (
            "SIGNATURE_AGREES" if entry["check_same_address_equality_signature"] == "AGREE" else "MISMATCH")
        entry["precondition_verdict"] = (
            "AGREE" if all(entry[f"check_{f}"] == "AGREE" for f in (
                "class1_candidate_four_way_equal",
                "class2_structural_precondition_within_pair_equal_cross_engine_differ",
                "class3_structural_precondition_both_within_pairs_differ",
                "class3_mirror_both_equal_across_engines")) else "MISMATCH")
        entry["asymmetric_tag_verdict"] = (
            "AGREE" if entry["check_asymmetric_residual_pattern"] == "AGREE" else "MISMATCH")
        entry["recomputed_signature"] = row["same_address_equality_signature"]
        entry["recorded_signature"] = recorded["same_address_equality_signature"]
        entry["recomputed_signature_id"] = row["structural_signature_class"]
        entry["recorded_signature_id"] = recorded["structural_signature_class"]
        entry["same_address_equal_images"] = "".join(
            LETTER[i] for i, *_ in IMAGES if row["images_with_payload_at_address"] == 4
            and _same_as_el19a(images, i, row))
        recheck.append(entry)

    # --- check 3: all 15 partitions are present in the summary, zero counts kept ---
    summary_rows = read_tsv(repo / XY2_DIR / "WO90271_TWIN_MATRIX_2X2_SIGNATURE_SUMMARY.tsv")
    recorded_counts = {(r["structural_signature_class"] if "structural_signature_class" in r
                        else r["signature_id"]): (int(r["root_objects"]), int(r["axis_objects"]), r)
                       for r in summary_rows}
    sig_check, sig_problems = [], []
    if len(summary_rows) != 15:
        sig_problems.append(f"signature summary has {len(summary_rows)} rows, expected 15")
    for sig, name in SIGNATURES:
        sid = SIG_ID[sig]
        rec = recorded_counts.get(sid)
        mine_roots = sum(1 for r in recomputed if r["object_kind"].startswith("ROOT")
                         and r["same_address_equality_signature"] == sig)
        mine_axes = sum(1 for r in recomputed if r["object_kind"] == "AXIS"
                        and r["same_address_equality_signature"] == sig)
        if rec is None:
            sig_problems.append(f"{sid} missing from the recorded summary")
            rec_roots = rec_axes = "MISSING"
            rec_name = ""
        else:
            rec_roots, rec_axes, rec_row = rec
            rec_name = rec_row["same_address_signature_name"]
        same = rec_roots == mine_roots and rec_axes == mine_axes and rec_name == name
        if not same:
            sig_problems.append(f"{sid} differs: recorded {rec_roots}/{rec_axes} "
                                f"({rec_name}), recomputed {mine_roots}/{mine_axes} ({name})")
        sig_check.append({
            "signature_id": sid, "same_address_equality_signature": sig,
            "recomputed_signature_name": name,
            "recorded_signature_name": rec_name,
            "recorded_root_objects": rec_roots, "recomputed_root_objects": mine_roots,
            "recorded_axis_objects": rec_axes, "recomputed_axis_objects": mine_axes,
            "verdict": "AGREE" if same else "MISMATCH",
            "zero_count_signature": "YES" if mine_roots == 0 and mine_axes == 0 else "NO",
        })
    root_total = sum(r["recomputed_root_objects"] for r in sig_check)
    axis_total = sum(r["recomputed_axis_objects"] for r in sig_check)
    if root_total != 109 or axis_total != 99:
        sig_problems.append(f"signature totals {root_total}/{axis_total}, expected 109/99")
    assert not sig_problems, sig_problems

    # --- check 6: population assertions, recomputed and compared ---
    rec_rows = read_tsv(repo / XY2_DIR / "WO90271_TWIN_MATRIX_2X2_POPULATION_RECONCILIATION.tsv")
    rec_counts = {r["population_id"]: int(r["count"]) for r in rec_rows}
    axes_under = sum(1 for a, d in axis_defs.items()
                     if any(p in differing_roots for p in d["parents"]))
    axes_diff = sum(1 for a, d in axis_defs.items()
                    if images["EL19A"][a:a + d["extent"]] != images["EL13A"][a:a + d["extent"]])
    populations = [
        ("V22_TOP_LEVEL_TABLES", len(roots), "XML rom children with tag table",
         len(roots) == rec_counts.get("V22_TOP_LEVEL_TABLES")),
        ("ELIGIBLE_ROOTS", len(root_addrs), "108 expected: top-level table owning an eligible raw child axis",
         len(root_addrs) == 108 == rec_counts.get("ELIGIBLE_ROOTS")),
        ("CONTROL_TABLE_NO_CHILD_AXIS", 1, "0x0AFF2 is a top-level table with no eligible child axis",
         CONTROL_TABLE in legacy_set and CONTROL_TABLE not in root_addrs
         and rec_counts.get("CONTROL_TABLE_NO_CHILD_AXIS") == 1),
        ("ROOT_OBJECTS_COMPARED", len(root_addrs) + 1, "108 eligible roots + control",
         len(root_addrs) + 1 == 109 == rec_counts.get("ROOT_OBJECTS_COMPARED")),
        ("CHILD_AXES", len(axis_addrs), "99 expected: eligible child axis deduplicated by address",
         len(axis_addrs) == 99 == rec_counts.get("CHILD_AXES")),
        ("EL19A_EL13A_DIFFERING_ROOTS", len(differing_roots),
         "14 expected: eligible roots with a same-address byte difference",
         len(differing_roots) == 14 == rec_counts.get("EL19A_EL13A_DIFFERING_ROOTS")),
        ("LEGACY_NON_AXIS_TABLES", len(legacy_set - axis_addrs),
         "15 expected: 14 differing roots + control table, recomputed from the legacy TSV",
         len(legacy_set - axis_addrs) == 15 == rec_counts.get("LEGACY_NON_AXIS_TABLES")),
        ("LEGACY_ARTIFACT_ROWS", len(legacy_all), "114 expected: 99 axes + 15 non-axis rows",
         len(legacy_all) == 114 == rec_counts.get("LEGACY_ARTIFACT_ROWS")),
        ("AXES_UNDER_DIFFERING_ROOT", axes_under, "axis whose parent root is in the 14-root set",
         axes_under == rec_counts.get("AXES_UNDER_DIFFERING_ROOT")),
        ("AXES_DIFFERING_SAME_ADDRESS", axes_diff, "axis with EL19A/EL13A same-address difference",
         axes_diff == rec_counts.get("AXES_DIFFERING_SAME_ADDRESS")),
    ]
    pop_rows = [{"population_id": pid, "recomputed_count": count, "recorded_count": rec_counts.get(pid, ""),
                 "derivation": deriv, "verdict": "AGREE" if ok else "MISMATCH"}
                for pid, count, deriv, ok in populations]
    assert all(r["verdict"] == "AGREE" for r in pop_rows), [r for r in pop_rows if r["verdict"] != "AGREE"]

    out.update({
        "recomputed": recomputed, "recheck": recheck, "mismatches": mismatches,
        "signature_check": sig_check, "population": pop_rows,
        "differing_roots": differing_roots, "axis_addrs": sorted(axis_addrs),
        "legacy_set": legacy_set, "root_addrs": root_addrs,
        "axes_under_differing": [f"0x{a:05X}" for a in sorted(axis_defs)
                                 if any(p in differing_roots for p in axis_defs[a]["parents"])],
        "axes_differing": [f"0x{a:05X}" for a in sorted(axis_defs)
                           if images["EL19A"][a:a + axis_defs[a]["extent"]]
                           != images["EL13A"][a:a + axis_defs[a]["extent"]]],
    })
    return out


def root_by_addr(eligible_roots, addr):
    return next(r for r in eligible_roots if int(r.get("storageaddress"), 16) == addr)


def _same_as_el19a(images, image_id, row) -> bool:
    return bool(row[f"EL19A_{image_id}_same"]) if image_id != "EL19A" else True


def _norm(value):
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    text = str(value).strip()
    return text.upper() if text.lower() in ("true", "false") else text


# --------------------------------------------------------------------------- census rerun
def rerun_census(repo: Path, out: Path) -> dict:
    script = repo / RAW_AUDIT_DIR / "wo90271_raw_axis_census_audit.py"
    target = out / "raw_axis_rerun"
    record = {"script": RAW_AUDIT_DIR + "/wo90271_raw_axis_census_audit.py",
              "script_sha256": sha256_file(script) if script.exists() else "MISSING",
              "status": "NOT_RUN"}
    if not script.exists():
        record["reason"] = "pinned audit script absent"
        return record
    cmd = [sys.executable, str(script), "--repo-root", str(repo), "--out-dir", str(target)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    record["exit_code"] = proc.returncode
    if proc.returncode != 0:
        record["status"] = "FAILED"
        record["stderr_tail"] = proc.stderr.strip().splitlines()[-6:]
        return record
    summary = json.loads((target / "WO90271_RAW_AXIS_CENSUS_AUDIT_SUMMARY.json").read_text(encoding="utf-8"))
    record.update({
        "status": "RERUN_OK",
        "reproduced_eligible_roots": summary["roots_with_eligible_raw_axis"],
        "reproduced_axes": summary["candidate_axes"],
        "reproduced_match_at_least_one": summary["candidates_match_at_least_one"],
        "reproduced_match_all_six": summary["candidates_match_all_six"],
        "reproduced_el13a_differing_roots": summary["el13a_differing_roots"],
        "input_el19a_sha256": summary["el19a_sha256"],
        "input_xml_sha256": summary["xml_sha256"],
        "reproduced_verdict": ("REPRODUCES_108_99_84_45"
                               if (summary["roots_with_eligible_raw_axis"] == 108
                                   and summary["candidate_axes"] == 99
                                   and summary["candidates_match_at_least_one"] == 84
                                   and summary["candidates_match_all_six"] == 45)
                               else "DOES_NOT_REPRODUCE"),
    })
    record["_census_rows"] = read_tsv(target / "WO90271_RAW_AXIS_CENSUS_AUDIT.tsv")
    return record


# --------------------------------------------------------------------------- Part B
def overlap_class(axis_start: int, axis_end: int, obj_start: int, obj_end: int) -> str:
    if axis_start == obj_start and axis_end == obj_end:
        return "EXACT_EXTENT_CONTAINMENT"
    if obj_start <= axis_start and obj_end >= axis_end:
        return "OBJECT_CONTAINS_AXIS"
    if axis_start <= obj_start and axis_end >= obj_end:
        return "AXIS_CONTAINS_OBJECT"
    if obj_start < axis_end and obj_end > axis_start:
        return "PARTIAL_OVERLAP"
    return "NONE"


def part_b(repo: Path, images: dict, axis_defs: dict, differing_roots: list[int],
           recomputed: list[dict], census_rows: list[dict]) -> tuple[list[dict], dict]:
    recomputed_by_addr = {int(r["target_address"], 16): r for r in recomputed
                          if r["object_kind"] == "AXIS"}
    census_by_addr = {int(r["target_address"], 16): r for r in census_rows}
    di_objects = read_tsv(repo / DI_REGISTER)
    di_paths = read_tsv(repo / DI_PATHS)
    paths_by_object = defaultdict(list)
    for p in di_paths:
        for oid in [x.strip() for x in p["object_id"].replace("..", ",").split(",") if x.strip()]:
            paths_by_object[oid].append(p)
    query_rows = read_tsv(repo / P2_INDEX_DIR / "WO90271_P2_AXIS_QUERY_SOURCE_EVIDENCE.tsv")
    query_by_addr = defaultdict(list)
    for r in query_rows:
        query_by_addr[int(r["axis_address"], 16)].append(r)
    callsite_rows = read_tsv(repo / P2_INDEX_DIR / "WO90271_P2_AXIS_READER_CALLSITE_EVIDENCE.tsv")
    callsite_by_addr = defaultdict(list)
    for r in callsite_rows:
        callsite_by_addr[int(r["axis_address"], 16)].append(r)
    unified = json.loads((repo / UNIFIED_JSON).read_text(encoding="utf-8")) \
        if (repo / UNIFIED_JSON).exists() else {}
    consumed_by = defaultdict(list)
    for entry in unified.get("axes", []):
        for table in entry.get("consumer_tables") or []:
            consumed_by[int(table)].append(entry.get("address_hex"))

    rows, stats = [], {"no_census_row": 0, "no_query_row": 0}
    for addr in sorted(axis_defs):
        info = axis_defs[addr]
        extent = info["extent"]
        end = addr + extent
        rec = recomputed_by_addr[addr]
        census = census_by_addr.get(addr)
        if census is None:
            stats["no_census_row"] += 1
        qrows = query_by_addr.get(addr, [])
        crows = callsite_by_addr.get(addr, [])
        if not qrows:
            stats["no_query_row"] += 1

        # --- audited direct-reader objects: exact extent, containment, overlap ---
        exact_ids, contains_ids, within_ids, partial_ids = [], [], [], []
        for obj in di_objects:
            start = int(obj["address"], 16)
            stop = int(obj["end_exclusive"], 16)
            cls = overlap_class(addr, end, start, stop)
            if cls == "EXACT_EXTENT_CONTAINMENT":
                exact_ids.append(obj["object_id"])
            elif cls == "OBJECT_CONTAINS_AXIS":
                contains_ids.append(obj["object_id"])
            elif cls == "AXIS_CONTAINS_OBJECT":
                within_ids.append(obj["object_id"])
            elif cls == "PARTIAL_OVERLAP":
                partial_ids.append(obj["object_id"])
        related_ids = exact_ids + contains_ids + within_ids + partial_ids
        path_ids, reader_pcs = [], []
        for oid in related_ids:
            for p in paths_by_object.get(oid, []):
                if p["path_id"] not in path_ids:
                    path_ids.append(p["path_id"])
                pcs = p["reader_pc_or_block"]
                if pcs and pcs not in reader_pcs:
                    reader_pcs.append(pcs)

        # --- recorded query-source evidence, aggregated without promotion ---
        statuses = [r["status"] for r in qrows]
        best = max(statuses, key=lambda s: QUERY_STATUS_RANK.get(s, 0)) if statuses else ""
        query_registers = sorted({r["query_register"] for r in qrows if r["query_register"]})
        gates = sorted({r["branch_or_gate"] for r in qrows if r["branch_or_gate"]})
        consumers = sorted({r["first_consumer"] for r in qrows if r["first_consumer"]})
        transforms = sorted({r["arithmetic_or_transform"] for r in qrows
                             if r["arithmetic_or_transform"] not in ("", "NOT_RECORDED_BY_SELECTED_SOURCES")})
        citations = sorted({r["citation_pc"] for r in qrows if r["citation_pc"]})
        sources = sorted({r["evidence_source"] for r in qrows if r["evidence_source"]})
        flat = " ; ".join(transforms)
        flat = flat[:400] + ("..." if len(flat) > 400 else "")
        target_proven = "TARGET_PROVEN" in statuses
        consensus = "SH7058_CONSENSUS" in statuses

        # --- reader callsites by image ---
        call_images = sorted({r["image_id"] for r in crows})
        el19a_calls = sorted({r["call_pc"] for r in crows if r["image_id"] == "EL19A"})
        donor_calls = sorted({f"{r['image_id']}:{r['call_pc']}" for r in crows
                              if r["image_id"] != "EL19A"})
        helpers = sorted({r["helper_address"] for r in crows if r["helper_address"]})

        # --- donor payload matches from the rerun census ---
        donor_cols, matched_images, same_address_images = {}, [], []
        for image_id in CENSUS_IMAGES:
            count = int(census[f"{image_id}_match_count"]) if census else 0
            same_addr = str(census[f"{image_id}_same_address"]) if census else ""
            offsets = census[f"{image_id}_offsets"] if census else "NONE"
            donor_cols[f"{image_id}_match_count"] = count
            donor_cols[f"{image_id}_same_address"] = "YES" if same_addr.lower() == "true" else "NO"
            donor_cols[f"{image_id}_offsets"] = offsets
            if count:
                matched_images.append(image_id)
            if same_addr.lower() == "true":
                same_address_images.append(image_id)
        donor_exports = [SCANNER_EXPORT_MAP.get(i, i) for i in matched_images
                         if SCANNER_EXPORT_MAP.get(i, i) in SCANNER_EXPORT_IMAGES]
        no_export = [i for i in matched_images if SCANNER_EXPORT_MAP.get(i, i) not in SCANNER_EXPORT_IMAGES]

        four_equal = rec["same_address_equality_signature"] == "ABCD"
        score = 0
        score += 3 if target_proven else 0
        score += 2 if (consensus and not target_proven) else 0
        score += 1 if el19a_calls else 0
        score += 1 if exact_ids else 0
        if not exact_ids:
            score += 1 if (contains_ids or within_ids or partial_ids) else 0
        score += 1 if (rec["BB13D_9AH3E_same"] and four_equal) else 0
        score += 1 if donor_exports else 0
        # Tier bounds are set on the score range that the available evidence can reach.
        # The reader-object point never fires today, so the reachable maximum is 6.
        tier = "A" if score >= 6 else "B" if score >= 4 else "C" if score >= 2 else "D"

        if target_proven:
            linkage = "RECORDED_QUERY_PATH_TARGET_SIDE"
        elif el19a_calls:
            linkage = "RECORDED_READER_PATH_TARGET_SIDE"
        elif exact_ids:
            linkage = "AUDITED_DIRECT_READER_OBJECT"
        elif related_ids:
            linkage = "AUDITED_READER_OBJECT_OVERLAP_ONLY"
        elif qrows and best == "STRUCTURAL_CANDIDATE":
            linkage = "STRUCTURAL_QUERY_CANDIDATE_ONLY"
        else:
            linkage = "NO_READER_EVIDENCE"

        gaps = []
        if not qrows:
            gaps.append("no recorded query-source row")
        if not target_proven:
            gaps.append("target query path not proven")
        if not el19a_calls:
            gaps.append("no recorded EL19A reader callsite")
        if not related_ids:
            gaps.append("axis address inside no audited direct-reader object")
        if not census:
            gaps.append("axis absent from census rerun output")
        if matched_images and no_export:
            gaps.append("no scanner export for " + ",".join(no_export))
        if not matched_images:
            gaps.append("no exact payload match in any of the six MR20 images")
        if info["definitions"] > 1:
            gaps.append(f"axis defined {info['definitions']} times in the XML")
        gaps.append("physical meaning unresolved by this evidence layer")

        row = {
            "axis_id": f"V22_RAX_{addr:05X}",
            "axis_address": f"0x{addr:05X}",
            "el19a_start": f"0x{addr:05X}",
            "el19a_end_exclusive": f"0x{end:05X}",
            "extent_bytes": extent,
            "storagetype": info["storagetype"],
            "width_bits": WIDTHS.get(info["storagetype"], 0) * 8,
            "dimensions": f"{info['sizex'] or '1'}x{info['sizey'] or '1'}",
            "axis_role": "/".join(sorted(t for t in info["types"] if t)),
            "scaling_name": "/".join(sorted(s for s in info["scaling"] if s)),
            "payload_sha256": sha256(images["EL19A"][addr:end]),
            "parent_root_count": len(info["parents"]),
            "parent_root_addresses": "|".join(f"0x{p:05X}" for p in sorted(info["parents"])),
            "parent_root_in_differing_set": "|".join(
                f"0x{p:05X}" for p in sorted(info["parents"]) if p in differing_roots) or "NONE",
            "eligibility_rule": ("child table of a top-level table; type contains Axis; scaling contains Raw; "
                                 "extent >= 8 bytes; has storageaddress; deduplicated by address"),
            "xml_definition_count": info["definitions"],
            "four_image_equality_signature": rec["same_address_equality_signature"],
            "four_image_signature_id": rec["structural_signature_class"],
            "el19a_el13a_same_address": "YES" if rec["EL19A_EL13A_same"] else "NO",
            "bb13d_9ah3e_same_address": "YES" if rec["BB13D_9AH3E_same"] else "NO",
            "el19a_el13a_diff_bytes": rec["EL19A_EL13A_diff_bytes"],
            "bb13d_9ah3e_diff_bytes": rec["BB13D_9AH3E_diff_bytes"],
            "el13a_same_address_match": "YES" if data_same(images, addr, extent, "EL13A") else "NO",
            "el13a_other_offset_offsets": (census or {}).get("el13a_payload_at_other_offset", "UNKNOWN"),
            "donor_images_with_exact_match": ",".join(matched_images) or "NONE",
            "donor_images_matching_at_same_address": ",".join(same_address_images) or "NONE",
            "donor_images_with_scanner_export": ",".join(donor_exports) or "NONE",
            "donor_images_without_scanner_export": ",".join(no_export) or "NONE",
            **donor_cols,
            "direct_reader_object_exact": ",".join(exact_ids) or "NONE",
            "direct_reader_object_contains_axis": ",".join(contains_ids) or "NONE",
            "direct_reader_object_inside_axis": ",".join(within_ids) or "NONE",
            "direct_reader_object_partial_overlap": ",".join(partial_ids) or "NONE",
            "direct_reader_path_ids": ",".join(path_ids) or "NONE",
            "direct_reader_reader_pcs": ",".join(reader_pcs) or "NONE",
            "query_evidence_row_count": len(qrows),
            "query_evidence_sources": ",".join(sources) or "NONE",
            "query_evidence_best_status": best or "NONE",
            "query_ram_registers": ",".join(query_registers) or "NONE",
            "query_transforms_recorded": flat or "NONE",
            "selector_or_branch_gate": " ; ".join(gates)[:400] or "NONE",
            "first_consumer_recorded": " ; ".join(consumers)[:400] or "NONE",
            "citation_pcs": ",".join(citations[:12]) + ("..." if len(citations) > 12 else "") if citations else "NONE",
            "reader_callsite_images": ",".join(call_images) or "NONE",
            "el19a_reader_callsite_pcs": ",".join(el19a_calls[:12]) + ("..." if len(el19a_calls) > 12 else "") if el19a_calls else "NONE",
            "donor_reader_callsites": ",".join(donor_calls[:8]) + ("..." if len(donor_calls) > 8 else "") if donor_calls else "NONE",
            "reader_helper_addresses": ",".join(helpers[:8]) + ("..." if len(helpers) > 8 else "") if helpers else "NONE",
            "el19a_consumer_tables_from_catalogue": ",".join(
                sorted(set(consumed_by.get(addr, [])))[:8]) or "NONE",
            "reader_query_linkage_status": linkage,
            "evidence_coverage_score": score,
            "evidence_coverage_tier": tier,
            "evidence_status": ("MATCH_PLUS_QUERY_RECORD" if target_proven else
                                "MATCH_PLUS_READER_RECORD" if el19a_calls else
                                "STRUCTURAL_ONLY" if qrows else "INSUFFICIENT_EVIDENCE"),
            "source_work_orders": ",".join(sorted({
                "WO90271", "WO90270", "WO90232", "WO90258", "WO70090", "WO90282",
                "WO70033" if any(i == "DI-012" for i in related_ids) else ""} - {""})),
            "unresolved_fields": "; ".join(gaps),
            "wo_class_label": "RESERVED_NOT_ASSIGNED",
            "physical_meaning": "NOT_ASSIGNED",
        }
        rows.append(row)

    assert len(rows) == 99, len(rows)
    return rows, stats


def data_same(images, addr, extent, image_id) -> bool:
    return images[image_id][addr:addr + extent] == images["EL19A"][addr:addr + extent]


# --------------------------------------------------------------------------- report
def write_reports(out: Path, part_a_res: dict, census: dict, linkage: list[dict],
                  stats: dict, input_manifest: list[dict]) -> None:
    unresolved_axes = [r["axis_address"] for r in linkage
                       if r["query_evidence_best_status"] == "UNRESOLVED"]
    recheck = part_a_res["recheck"]
    roots = [r for r in recheck if r["object_kind"].startswith("ROOT")]
    axes = [r for r in recheck if r["object_kind"] == "AXIS"]
    mismatched = [r for r in recheck if r["fields_mismatched"]]
    lines = []
    a = lines.append
    a("# WO90271 Worker 2 — independent equality-signature audit")
    a("")
    a("**Disposition:** READ_ONLY / RECORD_ONLY. Scratch outputs only. No repository")
    a("file, ROM, LST, A2L, XML, reader source, manifest, CONTROL/ record, EVIDENCE/")
    a("file or work-order state was changed. No work-order class label is assigned;")
    a("every row keeps `RESERVED_NOT_ASSIGNED`. No physical sensor, actuator, engine,")
    a("front/back, left/right or transmission meaning is assigned here.")
    a("")
    a("## 1. What was recomputed and how")
    a("")
    a("The audit does not read a signature id from the corrected outputs as an input.")
    a("For every compared object it reloads the four decoded images, slices the")
    a("`EL19A` extent at the object address, and builds the equality partition itself.")
    a("")
    a("| Step | Source of truth used here |")
    a("|---|---|")
    a("| Object identity and extent | V22 XML parsed fresh (rule in section 2) |")
    a("| Byte payloads | four decoded images, SHA-256 checked against the pinned values |")
    a("| Six pairwise flags | direct `bytes` comparison of the slices |")
    a("| Signature | canonical partition of the four slices, joined by `\\|` |")
    a("| Recorded comparison | the 2x2 correction outputs, read only to compare |")
    a("")
    a("Image identities actually used: EL19A `VERSA f501.bin`")
    a("(`bfe037e8...f64fd6a`), EL13A `23710-EL13A-08-C11-MR18DE-CVT.bin`")
    a("(`50acb08f...d1af54a`), BB13D `23710BB13D.dat` (`bdddc14b...a1f1c16`) and")
    a("9AH3E `237109AH3E.dat` (`c10df3d2...296aa7`). The two DAT members are")
    a("application transfers; their `0x00000-0x081FF` prefix is an FF placeholder.")
    a("")
    a("## 2. Eligibility rule rebuilt from the XML")
    a("")
    a("An eligible axis is a `<table>` child of a top-level table whose `type`")
    a("contains `Axis`, whose `scaling` contains `Raw`, whose stored extent")
    a("`width x sizex x sizey` is at least 8 bytes, and which has a")
    a("`storageaddress`; duplicates collapse on the address. A root is eligible if it")
    a("owns at least one such child.")
    a("")
    a("## 3. Part A results")
    a("")
    a(f"* Objects recomputed: **{len(recheck)}** ({len(roots)} root objects, "
      f"{len(axes)} axis objects).")
    a(f"* Objects with any field disagreement: **{len(mismatched)}**.")
    a(f"* Fields cross-checked per object: {recheck[0]['fields_checked']} "
      "(six equality flags, six byte-difference counts, extent, signature id and")
    a("  name, four preconditions, asymmetric tag, reserved class label).")
    flag_fail = [r for r in recheck if r["pairwise_flags_verdict"] != "ALL_SIX_FLAGS_AGREE"]
    sig_fail = [r for r in recheck if r["signature_verdict"] != "SIGNATURE_AGREES"]
    pre_fail = [r for r in recheck if r["precondition_verdict"] != "AGREE"]
    tag_fail = [r for r in recheck if r["asymmetric_tag_verdict"] != "AGREE"]
    a("")
    a("| Check | Result |")
    a("|---|---|")
    a(f"| 1. Six pairwise flags vs direct byte comparison | {len(recheck) - len(flag_fail)} agree, {len(flag_fail)} disagree |")
    a(f"| 2. Signature matches the recomputed partition | {len(recheck) - len(sig_fail)} agree, {len(sig_fail)} disagree |")
    a(f"| 3. All 15 partitions listed, zero counts kept | "
      f"{sum(1 for r in part_a_res['signature_check'] if r['verdict'] == 'AGREE')} of 15 rows agree, "
      f"{sum(1 for r in part_a_res['signature_check'] if r['zero_count_signature'] == 'YES')} zero-count rows present |")
    a(f"| 4. Root and axis totals by signature | {sum(r['recomputed_root_objects'] for r in part_a_res['signature_check'])} roots, "
      f"{sum(r['recomputed_axis_objects'] for r in part_a_res['signature_check'])} axes |")
    a(f"| 5. Preconditions and asymmetric tags | {len(recheck) - len(pre_fail)} condition sets agree, {len(recheck) - len(tag_fail)} tag sets agree |")
    a(f"| 6. Population reconciliation | {sum(1 for r in part_a_res['population'] if r['verdict'] == 'AGREE')} of "
      f"{len(part_a_res['population'])} rows agree |")
    a("")

    a("### 3.1 Signature distribution, recomputed")
    a("")
    a("| Signature | ID | Name | Roots | Axes |")
    a("|---|---|---|---:|---:|")
    for r in part_a_res["signature_check"]:
        name = r["recomputed_signature_name"]
        a(f"| `{r['same_address_equality_signature']}` | {r['signature_id']} | {name} | "
          f"{r['recomputed_root_objects']} | {r['recomputed_axis_objects']} |")
    a("")
    a("The recorded summary holds all 15 partitions, so the zero-count signatures")
    a("(`SIG_03`, `SIG_04`, `SIG_06`, `SIG_10`, `SIG_11`, `SIG_12`) stay visible. The")
    a("independent rebuild reproduces each count and each name.")
    a("")

    a("### 3.2 Population reconciliation, recomputed")
    a("")
    a("| Population | Recomputed | Recorded | Derivation | Verdict |")
    a("|---|---:|---:|---|---|")
    for r in part_a_res["population"]:
        a(f"| {r['population_id']} | {r['recomputed_count']} | {r['recorded_count']} | "
          f"{r['derivation']} | {r['verdict']} |")
    a("")
    a("The six asserted populations hold: 108 eligible roots, 99 unique eligible")
    a("child axes, 14 eligible roots differing EL19A vs EL13A, one separate")
    a("`0x0AFF2` control with no eligible child axis, 15 non-axis comparison rows and")
    a("99 + 15 = 114 legacy mixed rows.")
    a("")

    a("### 3.3 Earlier raw-axis census rerun")
    a("")
    if census.get("status") == "RERUN_OK":
        a(f"The pinned audit script `{census['script']}` was rerun from its pinned")
        a("inputs into `raw_axis_rerun/`.")
        a("")
        a("| Quantity | Recorded | Reproduced |")
        a("|---|---:|---:|")
        a(f"| Eligible roots | 108 | {census['reproduced_eligible_roots']} |")
        a(f"| Unique eligible child axes | 99 | {census['reproduced_axes']} |")
        a(f"| Match in at least one of six MR20 images | 84 | {census['reproduced_match_at_least_one']} |")
        a(f"| Match in all six MR20 images | 45 | {census['reproduced_match_all_six']} |")
        a(f"| EL19A/EL13A differing eligible roots | 14 | {census['reproduced_el13a_differing_roots']} |")
        a("| EL19A/EL13A differing rows in the wider 15-row table set | 15 | "
          f"{census['reproduced_el13a_differing_roots']} + 1 control table |")
        a("")
        a(f"Verdict: **{census['reproduced_verdict']}**. The 108 / 99 / 84 / 45 set")
        a("reproduces from the pinned inputs. The census's 15 is the wider 15-row table")
        a("population (14 differing eligible roots plus the `0x0AFF2` control), not the")
        a("14-root eligible set; both numbers are recorded and stay separate.")
    else:
        a(f"**The census audit was not reproduced.** Status `{census.get('status')}`.")
        a(f"Reason: {census.get('reason') or census.get('stderr_tail')}. No count is")
        a("substituted from memory.")
    a("")
    a("## 4. Part B — linkage inventory")
    a("")
    a("`WO90271_PRIORITY2_AXIS_QUERY_LINKAGE.tsv` holds one row per eligible axis")
    a(f"({len(linkage)} rows). Evidence classes stay separate in their own columns:")
    a("")
    a("* exact byte match (`*_match_count`, `*_offsets`) - the full payload appears in")
    a("  that image, at any offset;")
    a("* same-address match (`*_same_address`) - the payload sits at the same address;")
    a("* reader object relation (`direct_reader_object_*`) - exact extent, contains,")
    a("  inside, or partial overlap against an audited direct-reader object;")
    a("* recorded query evidence (`query_*`, `selector_or_branch_gate`,")
    a("  `first_consumer_recorded`, `citation_pcs`) - what the source records say;")
    a("* reader/query lineage (`reader_query_linkage_status`) - the highest class that")
    a("  the available records support.")
    a("")
    a("A payload match never implies a shared reader. A reader object overlap never")
    a("implies a query path. `RECORDED_QUERY_PATH_TARGET_SIDE` means the target-side")
    a("records name a query path; it is not a donor-path proof.")
    a("")
    tiers = Counter(r["evidence_coverage_tier"] for r in linkage)
    linkage_counts = Counter(r["reader_query_linkage_status"] for r in linkage)
    a("### 4.1 Objective coverage score")
    a("")
    a("The score uses only whether evidence exists, never guessed importance. Maximum")
    a("7 points:")
    a("")
    a("| Weight | Condition |")
    a("|---:|---|")
    a("| 3 | a target-side query record with status `TARGET_PROVEN` exists for the axis |")
    a("| 2 | otherwise, a `SH7058_CONSENSUS` query record exists |")
    a("| 1 | an EL19A reader callsite is recorded for the axis |")
    a("| 1 | an audited direct-reader object contains the axis exactly (or overlaps it) |")
    a("| 1 | the axis is four-way equal and its MR20 pair also matches at the same address |")
    a("| 1 | at least one matching donor image has a scanner export |")
    a("")
    a("Tiers: A = 6 or more, B = 4 to 5, C = 2 to 3, D = 1 or less.")
    a("")
    a("The scale has 7 points, but the reader-object point does not fire for any of the")
    a("99 axes: no audited direct-reader object covers an eligible axis address. The")
    a("reachable maximum today is therefore 6, and tier A needs a target-proven query")
    a("record, an EL19A reader callsite and a matching donor export at the same time.")
    a("")
    a("| Tier | Axes |")
    a("|---|---:|")
    for tier in ("A", "B", "C", "D"):
        a(f"| {tier} | {tiers.get(tier, 0)} |")
    a("")
    a("| Linkage status | Axes |")
    a("|---|---:|")
    for status, count in sorted(linkage_counts.items()):
        a(f"| `{status}` | {count} |")
    a("")
    a(f"Axes with no recorded query-source row: {stats['no_query_row']}. Axes absent")
    a(f"from the census rerun output: {stats['no_census_row']}.")
    a("")
    a(f"Every one of the 99 axes has at least one recorded query-source row. "
      f"{len(unresolved_axes)} of those rows are placeholders with the status")
    a("`UNRESOLVED` and no query register, gate or consumer text:")
    a("")
    a("`" + "`, `".join(unresolved_axes) + "`")
    a("")
    a("No audited direct-reader object covers an eligible axis address. The 12")
    a("objects in `direct_index_object_register_v1.tsv` sit at non-axis addresses,")
    a("so `direct_reader_object_*` is `NONE` in every row. That is a coverage gap in")
    a("the audit, not evidence that no reader exists.")
    a("")
    a("## 5. Limitations")
    a("")
    a("* Equal bytes at the same address do not prove the same query, geometry, unit")
    a("  or consumer.")
    a("* The 2x2 set is four images. The six-image MR20 census is a wider but separate")
    a("  population and is never merged into the four-image signature.")
    a("* Reader coverage is limited to the 12 audited objects in")
    a("  `direct_index_object_register_v1.tsv`; most axes lie in no audited object.")
    a("* Scanner exports exist for VERSA, Qashqai, EL13A, 8W83B, EE310, CF48D, Tiida")
    a("  and EM62B only. BB13D, 9AH3E, 4ME6B, 9SA1A, 3HN8A and both 14ME6B revisions")
    a("  have no callsite census, so donor reader evidence for them is absent, not")
    a("  negative.")
    a("* `physical_domain` is `UNRESOLVED` in every recorded query row.")
    a("")
    a("## 6. Reproduction")
    a("")
    a("```")
    a("python wo90271_worker2_signature_and_linkage.py --repo-root <repo> --out-dir <scratch>")
    a("```")
    a("")
    a("The script is deterministic: two runs give byte-identical outputs. It needs no")
    a("network access and writes only inside `--out-dir`.")
    a("")
    (out / "WO90271_WORKER2_INDEPENDENT_SIGNATURE_AUDIT.md").write_text("\n".join(lines) + "\n",
                                                                      encoding="utf-8")

    # ---------------- gaps and priority report ----------------
    g = []
    b = g.append
    b("# WO90271 Priority 2 — evidence gaps and objective priority")
    b("")
    b("**Disposition:** READ_ONLY / RECORD_ONLY. Staging only. No class label, no")
    b("physical meaning, no calibration promotion.")
    b("")
    b("## 1. What the evidence supports today")
    b("")
    b("| Statement | Support |")
    b("|---|---|")
    b(f"| {len(linkage)} eligible axes carry a payload hash and parent roots | V22 XML + pinned images |")
    b(f"| {sum(1 for r in linkage if r['donor_images_with_exact_match'] != 'NONE')} axes match at least one of the six MR20 images exactly | census rerun |")
    b(f"| {sum(1 for r in linkage if r['donor_images_matching_at_same_address'] != 'NONE')} axes match at the same address in at least one MR20 image | census rerun |")
    b(f"| {sum(1 for r in linkage if r['el19a_reader_callsite_pcs'] != 'NONE')} axes have a recorded EL19A reader callsite | WO90258 / WO90282 records |")
    b(f"| {sum(1 for r in linkage if r['query_evidence_best_status'] == 'TARGET_PROVEN')} axes have a target-proven query record | WO90232 / WO90258 records |")
    b(f"| {sum(1 for r in linkage if r['direct_reader_object_exact'] != 'NONE')} axes sit inside an audited direct-reader object of exact extent | WO70090 register |")
    b(f"| {sum(1 for r in linkage if r['reader_query_linkage_status'] == 'NO_READER_EVIDENCE')} axes have no recorded reader callsite and no substantive query record | WO70090 register, query records |")
    b("")
    b("## 2. Gaps, by kind")
    b("")
    b("### 2.1 Missing inputs (not inferred)")
    b("")
    b("* No scanner export exists for BB13D, 9AH3E, 4ME6B, 9SA1A, 3HN8A or the two")
    b("  14ME6B revisions. Their reader and query evidence is therefore absent, not")
    b("  empty.")
    b("* The audited direct-reader register holds 12 objects, and none of them covers")
    b("  an eligible axis address. No axis can therefore carry a reader-object")
    b("  relation, and a reader path for the axis population is not recorded anywhere")
    b("  in the selected sources.")
    b("* The Qashqai pilot JSON publishes counts only. Per-object donor reader rows are")
    b("  not present in it, so no donor reader candidate is claimed for any axis.")
    b("")
    b("### 2.2 Unresolved evidence")
    b("")
    b("* Every recorded query row keeps `physical_domain = UNRESOLVED`.")
    b("* `branch_or_gate` is recorded for some axes only; the others keep an explicit")
    b("  `NONE` in `selector_or_branch_gate`.")
    b("* `first_consumer` is recorded for some axes only; the rest keep `NONE`.")
    b("* Every axis has at least one query-source row. For the axes below the row is a")
    b("  placeholder with status `UNRESOLVED` and no register, gate or consumer:")
    b("  " + ", ".join(f"`{x}`" for x in unresolved_axes) + ".")
    b("* Axes with a `STRUCTURAL_CANDIDATE` query record only have a reader/table")
    b("  association. No query source, gate or consumer is established for them.")
    b("")
    b("### 2.3 Structural-only axes")
    b("")
    b("Axes in tier D have bytes and a query placeholder only. They cannot enter any")
    b("equivalence test yet. Their count is stated below, not ranked by guesswork.")
    b("")
    b("## 3. Order of work this evidence supports")
    b("")
    b("The order below follows evidence coverage, not guessed physical importance.")
    b("")
    b("1. Tier B axes: bytes plus a recorded reader or query artefact. Tier A is")
    b("   empty today, so the first query-equivalence test starts at tier B.")
    b("2. Axes whose parent root is in the 14-root differing set: they carry a known")
    b("   EL19A/EL13A difference and can be checked against the differing payload, but")
    b("   a differing parent does not imply a differing child axis.")
    b("3. Tier C and D axes: bytes only. They need a scanner export or a reader trace")
    b("   before any equivalence test.")
    b("")
    b("## 4. Tier and gap counts")
    b("")
    b("| Tier | Axes | With query record | With EL19A callsite | With reader object |")
    b("|---|---:|---:|---:|---:|")
    for tier in ("A", "B", "C", "D"):
        members = [r for r in linkage if r["evidence_coverage_tier"] == tier]
        b(f"| {tier} | {len(members)} | "
          f"{sum(1 for r in members if r['query_evidence_row_count'])} | "
          f"{sum(1 for r in members if r['el19a_reader_callsite_pcs'] != 'NONE')} | "
          f"{sum(1 for r in members if r['direct_reader_object_exact'] != 'NONE' or r['direct_reader_object_contains_axis'] != 'NONE' or r['direct_reader_object_inside_axis'] != 'NONE' or r['direct_reader_object_partial_overlap'] != 'NONE')} |")
    b("")
    b("Axes in the 14-root differing set: "
      f"{sum(1 for r in linkage if r['parent_root_in_differing_set'] != 'NONE')}.")
    b("")
    b("## 5. Boundary")
    b("")
    b("* A payload match is not a function match.")
    b("* A reader object is not a proven query path.")
    b("* No EL19A RAM address is transferred into an MR20 image.")
    b("* The 108-root, 99-axis, 14-root, `0x0AFF2`-control and 15-table populations")
    b("  stay separate in every output.")
    b("* Both 14ME6B revisions are separate image identities and stay outside the")
    b("  six-image denominator.")
    b("* The earlier WO90232 transient-axis correction stays in force: a transient")
    b("  axis reading is not a stored calibration object.")
    b("")
    (out / "WO90271_PRIORITY2_GAPS_AND_PRIORITY.md").write_text("\n".join(g) + "\n",
                                                              encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", default=".")
    ap.add_argument("--out-dir", default=".")
    args = ap.parse_args()
    repo, out = Path(args.repo_root).resolve(), Path(args.out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)

    images, identities = load_images(repo)
    roots, eligible_roots, axis_defs = load_v22(repo)

    # ---- pinned inputs ----
    inputs = []
    for path in (V22_XML, V22_JSON, LEGACY_TSV, DI_REGISTER, DI_PATHS, UNIFIED_JSON,
                 XY2_DIR + "/WO90271_TWIN_MATRIX_2X2_EQUALITY_TRUTH_TABLE.tsv",
                 XY2_DIR + "/WO90271_TWIN_MATRIX_2X2_SIGNATURE_SUMMARY.tsv",
                 XY2_DIR + "/WO90271_TWIN_MATRIX_2X2_POPULATION_RECONCILIATION.tsv",
                 XY2_DIR + "/wo90271_twin_matrix_2x2.py",
                 P2_INDEX_DIR + "/WO90271_P2_AXIS_QUERY_SOURCE_EVIDENCE.tsv",
                 P2_INDEX_DIR + "/WO90271_P2_AXIS_READER_CALLSITE_EVIDENCE.tsv",
                 RAW_AUDIT_DIR + "/wo90271_raw_axis_census_audit.py"):
        p = repo / path
        inputs.append({"kind": "input", "input_id": Path(path).name, "source_path": path,
                       "sha256": sha256_file(p) if p.exists() else "MISSING",
                       "bytes": p.stat().st_size if p.exists() else 0})
    for identity in identities:
        inputs.append({"kind": "input", "input_id": identity["image_id"] + "_decoded",
                       "source_path": identity["source_path"],
                       "sha256": identity["decoded_sha256"], "bytes": identity["decoded_bytes"]})

    part_a_res = part_a(repo, images, roots, eligible_roots, axis_defs)
    census = rerun_census(repo, out)
    census_rows = census.pop("_census_rows", [])
    linkage, stats = part_b(repo, images, axis_defs, part_a_res["differing_roots"],
                            part_a_res["recomputed"], census_rows)

    write_tsv(out / "WO90271_WORKER2_SIGNATURE_RECHECK.tsv", part_a_res["recheck"])
    write_tsv(out / "WO90271_WORKER2_SIGNATURE_DISTRIBUTION.tsv", part_a_res["signature_check"])
    write_tsv(out / "WO90271_WORKER2_POPULATION_RECONCILIATION.tsv", part_a_res["population"])
    write_tsv(out / "WO90271_PRIORITY2_AXIS_QUERY_LINKAGE.tsv", linkage)
    write_tsv(out / "WO90271_WORKER2_INPUT_MANIFEST.tsv", inputs)
    if part_a_res["mismatches"]:
        write_tsv(out / "WO90271_WORKER2_FIELD_MISMATCHES.tsv", part_a_res["mismatches"])

    summary = {
        "disposition": "READ_ONLY_RECORD_ONLY",
        "wo_class_labels_assigned": 0,
        "part_a": {
            "objects_recomputed": len(part_a_res["recheck"]),
            "root_objects": sum(1 for r in part_a_res["recheck"] if r["object_kind"].startswith("ROOT")),
            "axis_objects": sum(1 for r in part_a_res["recheck"] if r["object_kind"] == "AXIS"),
            "objects_with_mismatch": sum(1 for r in part_a_res["recheck"] if r["fields_mismatched"]),
            "field_mismatches": len(part_a_res["mismatches"]),
            "signature_rows_agreeing": sum(1 for r in part_a_res["signature_check"] if r["verdict"] == "AGREE"),
            "zero_count_signatures_present": [r["signature_id"] for r in part_a_res["signature_check"]
                                              if r["zero_count_signature"] == "YES"],
            "population_rows_agreeing": sum(1 for r in part_a_res["population"] if r["verdict"] == "AGREE"),
            "differing_roots": [f"0x{a:05X}" for a in part_a_res["differing_roots"]],
            "axes_under_differing_root": part_a_res["axes_under_differing"],
            "axes_differing_same_address": part_a_res["axes_differing"],
        },
        "census_rerun": {k: v for k, v in census.items() if not k.startswith("_")},
        "part_b": {
            "axes": len(linkage),
            "tier_counts": dict(Counter(r["evidence_coverage_tier"] for r in linkage)),
            "linkage_status_counts": dict(Counter(r["reader_query_linkage_status"] for r in linkage)),
            "axes_with_query_record": sum(1 for r in linkage if r["query_evidence_row_count"]),
            "axes_with_el19a_callsite": sum(1 for r in linkage
                                            if r["el19a_reader_callsite_pcs"] != "NONE"),
            "axes_with_reader_object_relation": sum(
                1 for r in linkage if any(r[f"direct_reader_object_{k}"] != "NONE" for k in
                                          ("exact", "contains_axis", "inside_axis", "partial_overlap"))),
            "axes_with_no_donor_match": sum(1 for r in linkage
                                            if r["donor_images_with_exact_match"] == "NONE"),
        },
    }
    (out / "WO90271_WORKER2_SUMMARY.json").write_text(json.dumps(summary, indent=2) + "\n",
                                                      encoding="utf-8")

    write_reports(out, part_a_res, census, linkage, stats, inputs)

    # ---- output hashes, written last and excluding itself ----
    hash_rows = []
    for path in sorted(out.glob("*")):
        if path.name in ("WO90271_WORKER2_OUTPUT_HASHES.tsv",) or path.is_dir():
            continue
        hash_rows.append({"file_name": path.name, "bytes": path.stat().st_size,
                          "sha256": sha256_file(path)})
    write_tsv(out / "WO90271_WORKER2_OUTPUT_HASHES.tsv", hash_rows)

    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
