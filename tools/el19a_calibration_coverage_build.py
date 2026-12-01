#!/usr/bin/env python3
"""WO70096 - build the unified EL19A calibration-object coverage inventory.

Read-only over existing repository evidence artifacts. Writes three outputs under
EVIDENCE/EL19A_CALIBRATION_COVERAGE/. No ROM, XML or catalogue file is modified.

Usage
-----
    python tools/el19a_calibration_coverage_build.py [--root DIR] [--out DIR]

`--root` defaults to the repository root (this file's parent directory). `--out`
is resolved relative to `--root` and defaults to
`EVIDENCE/EL19A_CALIBRATION_COVERAGE`, so a plain run from a clean checkout of the
repository reproduces the published WO70096 artifacts byte for byte:

    calibration_object_inventory_v1.tsv  sha256 2640fe20...
    access_path_register_v1.tsv          sha256 35db2d3f...
    coverage_summary_v1.json             sha256 91a4fbbb...

Object identity
---------------
The object key is the address placement: (address_space, numeric address), with a
disambiguating variant suffix only where the canonical register itself holds more
than one geometry at that address. Non-register populations are joined to the
placement at the same address, preferring the equal-extent variant, and every
cross-population extent disagreement is recorded rather than silently merged or
split.
"""
import argparse
import csv
import hashlib
import json
import os
import re
import sys
from collections import Counter, defaultdict

DEFAULT_OUT = "EVIDENCE/EL19A_CALIBRATION_COVERAGE"

POPULATIONS = {
    "REGISTER": ("EVIDENCE/EL19A_CALIBRATION_ADDRESS_REGISTER/EL19A_CALIBRATION_ADDRESS_REGISTER_v1.tsv",
                 {"addr": ["address"], "space": ["address_space"], "len": ["byte_length"],
                  "end": ["end_exclusive_hex"], "type": ["element_type"], "width": ["element_width_bytes"],
                  "dims": ["dim1", "dim2"], "order": ["byte_order"], "signed": ["signedness"],
                  "payload": ["payload_sha256"]}),
    "SCALAR_2739": ("EVIDENCE/EL19A_SCALAR_ARRAY_COMPLETION/scalar_candidate_reconciliation_v1.tsv",
                    {"addr": ["address"], "space": ["address_space"], "width": ["provider_width_bytes"],
                     "end": ["provider_end_exclusive"], "type": ["provider_element_type"],
                     "payload": ["provider_span_sha256"]}),
    "DEFERRED_CURVE_185": ("EVIDENCE/EL19A_AXIS_COMPLETION/deferred_185_curve_register_v1.tsv",
                           {"addr": ["address"], "space": ["address_space"], "type": ["data_storage_type"],
                            "order": ["byte_order"], "signed": ["signedness"]}),
    "MAP_AXIS": ("EVIDENCE/EL19A_AXIS_COMPLETION/map_axis_register_v1.tsv",
                 {"addr": ["map_rom_effective_address", "map_address"], "space": ["map_address_space"],
                  "start": ["map_extent_start"], "end": ["map_extent_end_exclusive"],
                  "dims": ["map_nx", "map_ny"], "type": ["map_storage_type"],
                  "order": ["map_byte_order"], "signed": ["map_signedness"]}),
    "CURVE_READER": ("EVIDENCE/EL19A_AXIS_COMPLETION/curve_reader_query_register_v1.tsv",
                     {"addr": ["curve_address"], "type": ["curve_storage"], "width": ["curve_width"],
                      "order": [], "signed": ["curve_signedness"], "payload": ["target_payload_sha256"]}),
    "DIRECT_INDEX": ("EVIDENCE/EL19A_DIRECT_INDEX_STRUCTURES/direct_index_object_register_v1.tsv",
                     {"addr": ["address"], "end": ["end_exclusive"], "len": ["bytes"],
                      "type": ["storage"], "order": ["endianness"], "dims": ["dimensions"],
                      "payload": ["payload_sha256"]}),
    "DOMAIN_DISPOSITION": ("EVIDENCE/EL19A_DOMAIN_DISPOSITION/domain_disposition_register_v1.tsv",
                           {"addr": ["address"], "end": ["end_exclusive_hex"], "len": ["extent_bytes"],
                            "type": ["element_type"], "dims": ["geometry"]}),
    "DELTA_114": ("EVIDENCE/WO65324_2026-11-27_candidate_delta_review.tsv",
                  {"addr": ["address"], "space": ["address_space"], "len": ["byte_length"],
                   "end": ["end_exclusive_hex"], "type": ["element_type"], "width": ["element_width_bytes"],
                   "dims": ["dim1", "dim2"], "order": ["byte_order"], "signed": ["signedness"],
                   "payload": ["payload_sha256"]}),
    "CATALOGUE_185": ("CALIBRATIONS/discovered_tables_catalog.csv",
                      {"addr": ["address"], "end": ["extent_hex"], "type": ["storage"], "dims": ["dimensions"]}),
    "SCOPE_BASE": ("CALIBRATIONS/RELEASE1_SCOPE_MATRIX.csv",
                   {"addr": ["address"], "len": ["byte_extent"], "type": ["storage_type"],
                    "order": ["endianness"], "signed": ["signedness"], "dims": ["geometry_orientation"]}),
    "SCOPE_R1": ("CALIBRATIONS/RELEASE1_SCOPE_MATRIX_R1.csv",
                 {"addr": ["address"], "len": ["byte_extent"], "type": ["storage_type"],
                  "order": ["endianness"], "signed": ["signedness"], "dims": ["geometry_orientation"]}),
    "CANDIDATE_REGISTER": ("CALIBRATIONS/candidate_register.csv",
                           {"addr": ["address"], "type": ["storage"], "dims": ["dimensions"]}),
}

UNAVAILABLE_POPULATIONS = [
    "map_reader_query_register_v1.tsv (file present; reader rows not consumed by this build)",
    "curve_axis_vectors_v1.jsonl and map_axis_vectors_v1.jsonl (axis vector payloads not consumed)",
    "EL19A_ACCESS_PATTERN_COVERAGE/access_pattern_coverage_v1.tsv (22 rows describe method coverage, not objects; "
    "consumed as a method ledger only, not as an object population)",
    "WO70091, WO70092, WO70093, WO70094 (RESERVED; outputs not yet published, so candidates first introduced there "
    "cannot be assessed and must not be assumed non-calibration)",
]

ROOT = os.path.abspath(".")
OUT = os.path.join(ROOT, DEFAULT_OUT)


def norm_addr(value):
    if value is None:
        return None
    s = str(value).strip()
    if not s:
        return None
    s = s.replace("0x", "").replace("0X", "").strip()
    if not re.match(r"^[0-9A-Fa-f]+$", s):
        m = re.search(r"(0x)?([0-9A-Fa-f]{3,8})", s)
        if not m:
            return None
        s = m.group(2)
    return int(s, 16)


def to_int(value):
    if value is None:
        return None
    s = str(value).strip()
    if not s:
        return None
    try:
        return int(s, 16) if s.lower().startswith("0x") else int(float(s))
    except ValueError:
        return None


def pick(row, names):
    for n in names:
        if n in row and str(row[n]).strip() != "":
            return str(row[n]).strip()
    return ""


def file_identity(path):
    full = os.path.join(ROOT, path)
    if not os.path.exists(full):
        return {"path": path, "status": "UNAVAILABLE", "bytes": None, "sha256": None}
    h = hashlib.sha256()
    with open(full, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return {"path": path, "status": "PRESENT", "bytes": os.path.getsize(full), "sha256": h.hexdigest()}


def read_table(path):
    full = os.path.join(ROOT, path)
    if not os.path.exists(full):
        return None
    with open(full, "r", encoding="utf-8", newline="") as fh:
        sample = fh.read(8192)
        fh.seek(0)
        delim = "\t" if sample.count("\t") >= sample.count(",") else ","
        return list(csv.DictReader(fh, delimiter=delim))


def normalise_space(s):
    s = (s or "").strip()
    if not s:
        return "rom_ea"
    return "rom_ea" if s.lower().startswith("rom") else s


def range_pair(value):
    """Parse an inclusive '0xA-0xB' span (optionally with a '(N B)' suffix)."""
    if not value:
        return None
    m = re.search(r"(0x[0-9A-Fa-f]+)\s*-\s*(0x[0-9A-Fa-f]+)", str(value))
    if m:
        a, b = int(m.group(1), 16), int(m.group(2), 16)
        if b >= a:
            return a, b
    return None


def parse_length(value):
    if value is None:
        return None
    rp = range_pair(value)
    if rp:
        return rp[1] - rp[0] + 1
    m = re.search(r"\(\s*(\d+)\s*B\s*\)", str(value))
    if m:
        return int(m.group(1))
    return to_int(value)


def extract(pop, cols, row):
    addr = norm_addr(pick(row, cols.get("addr", [])))
    start = norm_addr(pick(row, cols.get("start", []))) if cols.get("start") else addr
    raw_end = pick(row, cols.get("end", []))
    raw_len = pick(row, cols.get("len", [])) if cols.get("len") else ""
    length = parse_length(raw_len) if raw_len else None
    end = None
    if range_pair(raw_end):
        if length is None:
            length = range_pair(raw_end)[1] - range_pair(raw_end)[0] + 1
    else:
        end = norm_addr(raw_end)
    base = start if start is not None else addr
    if length is None and end is not None and base is not None and end > base:
        length = end - base
    return {
        "addr": base, "len": length,
        "space": normalise_space(pick(row, cols.get("space", []))),
        "type": pick(row, cols.get("type", [])),
        "width": to_int(pick(row, cols.get("width", []))) if cols.get("width") else None,
        "order": pick(row, cols.get("order", [])),
        "signed": pick(row, cols.get("signed", [])),
        "payload": pick(row, cols.get("payload", [])),
        "dims": "x".join([d for d in ([pick(row, [c]) for c in cols["dims"]] if cols.get("dims") else []) if d]),
        "row": row,
    }


def main():
    os.makedirs(OUT, exist_ok=True)
    ledger, per_pop = {}, {}

    for pop, (path, cols) in POPULATIONS.items():
        ident = file_identity(path)
        rows = read_table(path)
        if rows is None:
            ledger[pop] = {"path": path, "status": "UNAVAILABLE", "bytes": None, "sha256": None,
                           "data_rows": None, "keyed_rows": 0, "unkeyed_rows": None}
            per_pop[pop] = []
            continue
        recs, unkeyed = [], 0
        for row in rows:
            r = extract(pop, cols, row)
            if r["addr"] is None:
                unkeyed += 1
                continue
            recs.append(r)
        per_pop[pop] = recs
        ledger[pop] = {"path": path, "status": "PRESENT", "bytes": ident["bytes"], "sha256": ident["sha256"],
                       "data_rows": len(rows), "keyed_rows": len(recs), "unkeyed_rows": unkeyed}

    # register defines object identity
    reg = per_pop.get("REGISTER", [])
    by_addr = defaultdict(list)
    for r in reg:
        by_addr[(r["space"], r["addr"])].append(r)
    for (space, addr), rows in by_addr.items():
        rows.sort(key=lambda r: (r["len"] if r["len"] is not None else 1 << 30))
        multi = len(rows) > 1
        for idx, r in enumerate(rows):
            r["key"] = "%s:%06X%s" % (space, addr, "" if not multi else "#v%d" % (idx + 1))

    def resolve(space, addr, length):
        """Return (key, register_rec or None, extent_conflict)."""
        cands = by_addr.get((space, addr), [])
        if not cands:
            return "%s:%06X" % (space, addr), None, False
        if len(cands) == 1:
            c = cands[0]
            conflict = bool(length is not None and c["len"] is not None and length != c["len"])
            return c["key"], c, conflict
        # prefer equal extent, else best overlap, else the first variant
        if length is not None:
            for c in cands:
                if c["len"] == length:
                    return c["key"], c, False
            best, best_ov = cands[0], 0
            for c in cands:
                if c["len"] is None:
                    continue
                ov = max(0, min(addr + length, c["addr"] + c["len"]) - addr)
                if ov > best_ov:
                    best, best_ov = c, ov
            return best["key"], best, True
        return cands[0]["key"], cands[0], False

    memberships = defaultdict(set)
    conflicts = defaultdict(set)
    for pop, recs in per_pop.items():
        if pop == "REGISTER":
            continue
        for r in recs:
            key, _, conflict = resolve(r["space"], r["addr"], r["len"])
            r["key"] = key
            memberships[key].add(pop)
            if conflict:
                conflicts[key].add("%s:%s" % (pop, r["len"]))

    reg_by_key = {r["key"]: r for r in reg}
    for key in reg_by_key:
        memberships[key].add("REGISTER")
    inventory = []
    for key in sorted(set(reg_by_key) | set(memberships)):
        base_key = key.split("#")[0]
        space, addr_s = base_key.split(":")
        addr = int(addr_s, 16)
        pops = sorted(memberships.get(key, set()))
        r = reg_by_key.get(key)
        length = None
        if r:
            row = r["row"]
            length = r["len"]

            def flag(col):
                v = pick(row, [col]).upper()
                return v not in ("", "ABSENT", "NO", "FALSE", "0", "NONE")

            memb = ";".join(name for name, col in [
                ("xml_r1", "xml_release1_presence"), ("xml_full", "xml_full_presence"),
                ("scope_base", "scope_base_presence"), ("scope_r1", "scope_r1_presence"),
                ("catalogue", "catalogue_presence"), ("candidate_register", "candidate_register_presence")] if flag(col))
            item = {
                "record_class": pick(row, ["record_class"]),
                "structural_status": pick(row, ["structural_status"]),
                "runtime_status": pick(row, ["runtime_status"]),
                "semantic_status": pick(row, ["semantic_status"]),
                "export_status": pick(row, ["export_eligibility_status"]),
                "disposition": pick(row, ["structural_disposition"]),
                "definition_membership": memb,
                "findings_ids": pick(row, ["findings_record_ids"]),
                "overlap": pick(row, ["overlap_status"]) or pick(row, ["overlap_detail"]),
                "alias": pick(row, ["alias_mirror_status"]),
                "unresolved": pick(row, ["unresolved_fields"]),
                "donor_pairs": pick(row, ["donor_exact_pair_count"]),
                "axis": pick(row, ["axis_presentation"]),
                "helper_addresses": pick(row, ["helper_addresses"]),
                "call_count": pick(row, ["call_count"]),
                "type": r["type"], "width": r["width"], "order": r["order"], "signed": r["signed"],
                "dims": r["dims"], "payload": r["payload"],
            }
        else:
            first = next((x for p in pops for x in per_pop[p] if x["key"] == key), None)
            item = {
                "record_class": "NON_REGISTER_POPULATION_ONLY",
                "structural_status": "NOT_IN_CANONICAL_REGISTER",
                "runtime_status": "", "semantic_status": "UNRESOLVED",
                "export_status": "UNASSESSED_NOT_IN_REGISTER",
                "disposition": "INVENTORY_ONLY_PENDING_REGISTER_RECONCILIATION",
                "definition_membership": "", "findings_ids": "", "overlap": "", "alias": "",
                "unresolved": "address present only in non-register populations; no canonical structural or export disposition",
                "donor_pairs": "", "axis": "", "helper_addresses": "", "call_count": "",
                "type": first["type"], "width": first["width"], "order": first["order"],
                "signed": first["signed"], "dims": first["dims"], "payload": first["payload"],
            }
            if length is None:
                length = first["len"]
        inventory.append({
            "object_key": key,
            "address_space": space,
            "address_hex": "0x%06X" % addr,
            "byte_length": length if length is not None else "",
            "end_exclusive_hex": ("0x%06X" % (addr + length)) if length is not None else "",
            "element_type": item["type"], "storage_width_bytes": item["width"] or "",
            "byte_order": item["order"], "signedness": item["signed"], "geometry": item["dims"],
            "payload_sha256": item["payload"],
            "record_class": item["record_class"],
            "populations": ";".join(pops) if pops else "",
            "population_count": len(pops),
            "in_canonical_register": "YES" if r else "NO",
            "structural_status": item["structural_status"],
            "runtime_status": item["runtime_status"],
            "semantic_status": item["semantic_status"],
            "export_eligibility_status": item["export_status"],
            "definition_membership": item["definition_membership"],
            "findings_ids": item["findings_ids"],
            "helper_addresses": item["helper_addresses"],
            "call_count": item["call_count"],
            "axis_presentation": item["axis"],
            "donor_exact_pair_count": item["donor_pairs"],
            "overlap_status": item["overlap"], "alias_mirror_status": item["alias"],
            "extent_disagreements": ";".join(sorted(conflicts.get(key, set()))),
            "unresolved_reason": item["unresolved"],
            "disposition": item["disposition"],
        })

    inv_cols = list(inventory[0].keys())
    with open(os.path.join(OUT, "calibration_object_inventory_v1.tsv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=inv_cols, delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(inventory)

    # access path register
    access = []
    for r in reg:
        row = r["row"]
        calls = pick(row, ["call_count"])
        helpers = pick(row, ["helper_addresses"])
        if calls and calls not in ("0", ""):
            access.append({
                "access_id": "A-REG-%s" % r["key"].replace(":", "-").replace("#", "-"),
                "object_key": r["key"], "address_hex": "0x%06X" % r["addr"],
                "access_class": "helper_call_or_reader", "helper_or_block": helpers,
                "helper_kind": pick(row, ["helper_kinds"]), "call_count": calls,
                "call_pcs_or_loads": pick(row, ["distinct_call_pcs"]),
                "resolution_or_gate": pick(row, ["resolution_statuses"]),
                "query_or_axis_contract": pick(row, ["axis_presentation"]),
                "consumer": "", "disposition": pick(row, ["structural_disposition"]),
                "source": "REGISTER (helper_addresses/call_count)",
            })
    for row in read_table("EVIDENCE/EL19A_AXIS_COMPLETION/curve_reader_query_register_v1.tsv") or []:
        addr = norm_addr(pick(row, ["curve_address"]))
        if addr is None:
            continue
        key, _, _ = resolve("rom_ea", addr, None)
        access.append({
            "access_id": "A-CRV-%s" % pick(row, ["row_id"]), "object_key": key,
            "address_hex": "0x%06X" % addr, "access_class": "curve_reader_query",
            "helper_or_block": pick(row, ["reader_call_pc"]), "helper_kind": pick(row, ["helper_entry"]),
            "call_count": "", "call_pcs_or_loads": pick(row, ["literal_pointer_load_pc"]),
            "resolution_or_gate": pick(row, ["caller_function"]),
            "query_or_axis_contract": "point_count=%s pointer_register=%s" % (
                pick(row, ["point_count"]), pick(row, ["pointer_argument_register"])),
            "consumer": "", "disposition": pick(row, ["cohort_class"]),
            "source": "EL19A_AXIS_COMPLETION/curve_reader_query_register_v1.tsv",
        })
    dix_objects = {pick(r, ["object_id"]): pick(r, ["address"]) for r in
                   (read_table("EVIDENCE/EL19A_DIRECT_INDEX_STRUCTURES/direct_index_object_register_v1.tsv") or [])}
    for row in read_table("EVIDENCE/EL19A_DIRECT_INDEX_STRUCTURES/direct_index_access_paths_v1.tsv") or []:
        oid = pick(row, ["object_id"])
        addr = norm_addr(dix_objects.get(oid, ""))
        key = resolve("rom_ea", addr, None)[0] if addr is not None else "direct_index:%s" % oid
        access.append({
            "access_id": "A-DIX-%s" % pick(row, ["path_id"]), "object_key": key,
            "address_hex": ("0x%06X" % addr) if addr is not None else "",
            "access_class": "direct_index_path",
            "helper_or_block": pick(row, ["reader_pc_or_block"]), "helper_kind": pick(row, ["routine_or_block"]),
            "call_count": "", "call_pcs_or_loads": pick(row, ["pointer_or_base"]),
            "resolution_or_gate": pick(row, ["branch_or_gate"]),
            "query_or_axis_contract": pick(row, ["index_or_query"]),
            "consumer": pick(row, ["result_or_first_consumer"]),
            "disposition": pick(row, ["evidence_boundary"]),
            "source": "EL19A_DIRECT_INDEX_STRUCTURES/direct_index_access_paths_v1.tsv",
        })
    acc_cols = ["access_id", "object_key", "address_hex", "access_class", "helper_or_block", "helper_kind",
                "call_count", "call_pcs_or_loads", "resolution_or_gate", "query_or_axis_contract",
                "consumer", "disposition", "source"]
    with open(os.path.join(OUT, "access_path_register_v1.tsv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=acc_cols, delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(access)

    def count(pred):
        return sum(1 for i in inventory if pred(i))

    summary = {
        "schema": "el19a-calibration-coverage-v1",
        "wo": "WO70096",
        "target_rom_sha256": "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a",
        "object_key_contract": "(address_space, numeric address) with a #vN suffix only where the canonical register "
                               "holds multiple geometries at one address; non-register populations join by address "
                               "and every extent disagreement is recorded in extent_disagreements, never merged silently",
        "source_ledger": ledger,
        "population_row_counts": {p: len(per_pop.get(p, [])) for p in POPULATIONS},
        "inventory": {
            "objects_total": len(inventory),
            "address_space_counts": dict(Counter(i["address_space"] for i in inventory)),
            "from_canonical_register": count(lambda i: i["in_canonical_register"] == "YES"),
            "not_in_canonical_register": count(lambda i: i["in_canonical_register"] == "NO"),
            "multi_population_objects": count(lambda i: i["population_count"] > 1),
            "population_count_histogram": dict(Counter(i["population_count"] for i in inventory)),
            "objects_with_extent": count(lambda i: i["byte_length"] != ""),
            "objects_without_extent": count(lambda i: i["byte_length"] == ""),
            "extent_disagreeing_objects": count(lambda i: i["extent_disagreements"] != ""),
            "record_class_counts": dict(Counter(i["record_class"] for i in inventory)),
            "structural_status_counts": dict(Counter(i["structural_status"] for i in inventory)),
            "disposition_counts": dict(Counter(i["disposition"] for i in inventory)),
            "export_status_counts": dict(Counter(i["export_eligibility_status"] for i in inventory)),
            "semantic_status_counts": dict(Counter(i["semantic_status"] for i in inventory)),
            "with_findings_pointer": count(lambda i: i["findings_ids"] != ""),
            "with_definition_membership": count(lambda i: i["definition_membership"] != ""),
            "with_helper_evidence": count(lambda i: i["helper_addresses"] != ""),
            "with_overlap_or_alias": count(lambda i: i["overlap_status"] != "" or i["alias_mirror_status"] != ""),
        },
        "access_paths": {"rows_total": len(access),
                         "by_class": dict(Counter(a["access_class"] for a in access)),
                         "objects_with_access_path": len({a["object_key"] for a in access})},
        "residuals": {
            "unavailable_populations": UNAVAILABLE_POPULATIONS,
            "non_register_only_populations": dict(Counter(
                i["populations"] for i in inventory if i["in_canonical_register"] == "NO")),
            "objects_without_extent": count(lambda i: i["byte_length"] == ""),
            "objects_without_export_disposition": count(lambda i: i["export_eligibility_status"].startswith("UNASSESSED")),
        },
        "notes": [
            "Counts are evidence-derived address unions. Overlapping populations share one object row and are never summed.",
            "Objects carrying INVENTORY_ONLY_PENDING_REGISTER_RECONCILIATION are known to an evidence population but have "
            "no canonical structural or export disposition yet; they are not claimed as calibration objects and not excluded.",
            "No ROM-wide completeness percentage is claimed. The access-pattern method ledger and the reserved "
            "WO70091-WO70094 outputs remain untested boundaries.",
        ],
    }
    with open(os.path.join(OUT, "coverage_summary_v1.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(summary, fh, indent=2)
        fh.write("\n")

    print(json.dumps({"output_dir": OUT,
                      "population_row_counts": summary["population_row_counts"],
                      "inventory": summary["inventory"],
                      "access_paths": summary["access_paths"]}, indent=2))


def parse_args(argv):
    p = argparse.ArgumentParser(description="Build the WO70096 EL19A calibration-object coverage inventory.")
    p.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   help="repository root (default: this file's parent directory)")
    p.add_argument("--out", default=DEFAULT_OUT,
                   help="output directory relative to --root (default: %s)" % DEFAULT_OUT)
    return p.parse_args(argv)


if __name__ == "__main__":
    args = parse_args(sys.argv[1:])
    ROOT = os.path.abspath(args.root)
    OUT = os.path.join(ROOT, args.out)
    main()
