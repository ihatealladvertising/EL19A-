#!/usr/bin/env python3
"""Build provisional A2L function anchors and address-order brackets.

This utility reuses WO70017 donor metadata and, optionally, WO70094 target-linked
donor rows. It does not parse or reparse A2Ls, does not transfer donor names,
units, axes or conversions to EL19A, and emits only provisional local-prior
evidence.
"""

import argparse
import csv
import hashlib
import json
import os
from collections import defaultdict, Counter


def clean(v):
    return str(v if v is not None else "").replace("\t", " ").replace("\r", " ").replace("\n", " ").strip()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def read_tsv(path):
    with open(path, encoding="utf-8", errors="replace", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def norm_addr(v):
    return "0x%X" % int(str(v), 16)


def normalize_family_args(families, rows):
    """Resolve family names against donor metadata and remove repeated CLI inputs."""
    canonical = {}
    for row in rows:
        name = clean(row.get("donor_rom", ""))
        if name:
            canonical.setdefault(name.casefold(), name)
    selected = []
    seen = set()
    for raw in families:
        key = clean(raw).casefold()
        if not key:
            continue
        if key not in canonical:
            raise ValueError("unknown donor family: %s" % clean(raw))
        family = canonical[key]
        if family.casefold() not in seen:
            seen.add(family.casefold())
            selected.append(family)
    if not selected:
        raise ValueError("at least one known donor family is required")
    return selected


def build_anchors(rows, families, crosswalk_rows):
    by_family_symbol = defaultdict(lambda: defaultdict(list))
    for r in crosswalk_rows:
        by_family_symbol[r["donor_family"]][r["donor_symbol"]].append(r)

    anchors = []
    brackets = []
    for family in families:
        fam_rows = [r for r in rows if r["donor_rom"] == family or r["donor_rom"].lower() == family.lower()]
        groups = defaultdict(list)
        for r in fam_rows:
            fg = r.get("function_group", "").strip()
            if fg:
                groups[fg].append(r)

        for fg, members in sorted(groups.items()):
            members_sorted = sorted(members, key=lambda r: (int(r["address"], 16), r["object_name"]))
            addresses = [int(r["address"], 16) for r in members_sorted]
            amin, amax = min(addresses), max(addresses)
            names = [r["object_name"] for r in members_sorted]
            adjacent_total = len(members_sorted) - 1
            nondecreasing = sum(1 for i in range(adjacent_total) if names[i] <= names[i + 1])
            name_order_fraction = (nondecreasing / adjacent_total) if adjacent_total else 1.0

            # Held-out: remove each symbol and test whether its name is locally
            # consistent with its neighbours in address order.
            insertion_consistent = 0
            heldout_fractions = []
            for i in range(len(members_sorted)):
                rest = members_sorted[:i] + members_sorted[i + 1:]
                rest_names = [r["object_name"] for r in rest]
                rest_total = len(rest) - 1
                rest_nd = sum(1 for j in range(rest_total) if rest_names[j] <= rest_names[j + 1])
                heldout_fractions.append((rest_nd / rest_total) if rest_total else 1.0)
                left_name = members_sorted[i - 1]["object_name"] if i > 0 else None
                right_name = members_sorted[i + 1]["object_name"] if i + 1 < len(members_sorted) else None
                name = members_sorted[i]["object_name"]
                consistent = True
                if left_name is not None and name < left_name:
                    consistent = False
                if right_name is not None and name > right_name:
                    consistent = False
                if consistent:
                    insertion_consistent += 1

            heldout_mean = (sum(heldout_fractions) / len(heldout_fractions)) if heldout_fractions else 1.0

            # Nearest-group bracket assignment accuracy for symbols in this family.
            intervals = [(fg, amin, amax)]
            # (computed globally below)
            cw = by_family_symbol.get(family, {})
            target_rows_for_group = []
            target_addresses = []
            for r in members_sorted:
                for cr in cw.get(r["object_name"], []):
                    if norm_addr(cr["donor_address"]) == norm_addr(r["address"]):
                        target_rows_for_group.append(cr)
                        target_addresses.append(cr["target_address"])

            anchor = {
                "donor_family": family,
                "function_group": fg,
                "symbol_count": len(members_sorted),
                "address_min": "0x%X" % amin,
                "address_max": "0x%X" % amax,
                "span_bytes": amax - amin + max(1, int(members_sorted[-1].get("byte_extent") or 1)),
                "adjacent_pair_count": adjacent_total,
                "name_order_fraction": round(name_order_fraction, 6),
                "insertion_consistent_count": insertion_consistent,
                "insertion_consistent_fraction": round(insertion_consistent / len(members_sorted), 6) if members_sorted else 0.0,
                "heldout_name_order_mean": round(heldout_mean, 6),
                "target_crosswalk_rows": len(target_rows_for_group),
                "target_addresses": sorted(set(target_addresses)),
                "evidence_class": "donor_function_group_anchor",
                "is_target_proof": False,
            }
            anchors.append(anchor)

            for pos, r in enumerate(members_sorted):
                left = members_sorted[pos - 1]["object_name"] if pos > 0 else ""
                right = members_sorted[pos + 1]["object_name"] if pos + 1 < len(members_sorted) else ""
                left_addr = "0x%X" % int(members_sorted[pos - 1]["address"], 16) if pos > 0 else ""
                right_addr = "0x%X" % int(members_sorted[pos + 1]["address"], 16) if pos + 1 < len(members_sorted) else ""
                target_count = sum(1 for cr in cw.get(r["object_name"], []) if norm_addr(cr["donor_address"]) == norm_addr(r["address"]))
                brackets.append({
                    "donor_family": family,
                    "function_group": fg,
                    "symbol_name": r["object_name"],
                    "object_kind": r.get("object_kind", ""),
                    "address": norm_addr(r["address"]),
                    "byte_extent": r.get("byte_extent", ""),
                    "storage_type": r.get("storage_type", ""),
                    "conversion": r.get("value_conversion", ""),
                    "unit": r.get("value_units", ""),
                    "formula": r.get("raw_formula", ""),
                    "axis_1": r.get("axis_1_ref", ""),
                    "axis_2": r.get("axis_2_ref", ""),
                    "bracket_position": pos + 1,
                    "bracket_min": "0x%X" % amin,
                    "bracket_max": "0x%X" % amax,
                    "left_neighbor": left,
                    "left_neighbor_address": left_addr,
                    "right_neighbor": right,
                    "right_neighbor_address": right_addr,
                    "target_crosswalk_rows": target_count,
                    "source_a2l_sha256": r.get("source_hash", ""),
                    "source_identity": "WO70017@" + r.get("source_hash", ""),
                })

    # Nearest-group bracket assignment accuracy across all groups in family.
    # A symbol is "correctly bracketed" if its own group interval is the unique
    # smallest interval containing it.
    family_groups = defaultdict(list)
    for a in anchors:
        if a["donor_family"] == family:
            family_groups[a["function_group"]] = (int(a["address_min"], 16), int(a["address_max"], 16))
    # Rebuild per-symbol correctness using brackets.
    for b in brackets:
        if b["donor_family"] != family:
            continue
        addr = int(b["address"], 16)
        own_fg = b["function_group"]
        own_span = family_groups[own_fg][1] - family_groups[own_fg][0]
        candidates = [fg for fg, (lo, hi) in family_groups.items() if lo <= addr <= hi]
        smallest = min((family_groups[fg][1] - family_groups[fg][0], fg) for fg in candidates) if candidates else (None, None)
        b["nearest_group_correct"] = "TRUE" if smallest[1] == own_fg else "FALSE"

    return anchors, brackets


def write_outputs(out_dir, stem, anchors, brackets, crosswalk_rows, input_hashes):
    os.makedirs(out_dir, exist_ok=True)
    jsonl_path = os.path.join(out_dir, stem + "_anchors.jsonl")
    bracket_path = os.path.join(out_dir, stem + "_brackets.tsv")
    crosswalk_path = os.path.join(out_dir, stem + "_donor_target_crosswalk.tsv")
    summary_path = os.path.join(out_dir, stem + "_summary.json")

    with open(jsonl_path, "w", encoding="utf-8", newline="\n") as f:
        for a in anchors:
            f.write(json.dumps(a, sort_keys=True) + "\n")

    bracket_headers = list(brackets[0].keys()) if brackets else []
    with open(bracket_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=bracket_headers, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_MINIMAL)
        w.writeheader()
        for b in brackets:
            w.writerow({k: clean(v) for k, v in b.items()})

    cw_headers = ["target_address", "donor_family", "donor_symbol", "donor_address", "rank_tier", "match_basis", "donor_payload_sha256"]
    with open(crosswalk_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cw_headers, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_MINIMAL)
        w.writeheader()
        for r in crosswalk_rows:
            w.writerow({k: clean(r[k]) for k in cw_headers})

    # held-out / bracket metrics
    total_symbols = len(brackets)
    correct = sum(1 for b in brackets if b.get("nearest_group_correct") == "TRUE")
    summary = {
        "schema": "a2l-function-anchors-v1",
        "families": sorted({a["donor_family"] for a in anchors}),
        "anchor_count": len(anchors),
        "bracket_row_count": len(brackets),
        "total_symbols": total_symbols,
        "nearest_group_correct_count": correct,
        "nearest_group_accuracy": round(correct / total_symbols, 6) if total_symbols else 0.0,
        "name_order_fraction_mean": round(sum(a["name_order_fraction"] for a in anchors) / len(anchors), 6) if anchors else 0.0,
        "insertion_consistent_mean": round(sum(a["insertion_consistent_fraction"] for a in anchors) / len(anchors), 6) if anchors else 0.0,
        "heldout_name_order_mean": round(sum(a["heldout_name_order_mean"] for a in anchors) / len(anchors), 6) if anchors else 0.0,
        "crosswalk_rows": len(crosswalk_rows),
        "input_hashes": input_hashes,
        "output_hashes": {
            "anchors_jsonl": sha256_file(jsonl_path),
            "brackets_tsv": sha256_file(bracket_path),
            "crosswalk_tsv": sha256_file(crosswalk_path),
        },
    }
    with open(summary_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(summary, f, indent=2, sort_keys=True)
        f.write("\n")
    return summary


def main():
    ap = argparse.ArgumentParser(description="Build provisional A2L function anchors and brackets")
    ap.add_argument("--donor-metadata", required=True)
    ap.add_argument("--family", action="append", required=True)
    ap.add_argument("--crosswalk", default=None)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--stem", required=True)
    ap.add_argument("--min-group-size", type=int, default=2)
    args = ap.parse_args()

    rows = read_tsv(args.donor_metadata)
    try:
        families = normalize_family_args(args.family, rows)
    except ValueError as exc:
        ap.error(str(exc))
    crosswalk_rows = read_tsv(args.crosswalk) if args.crosswalk else []
    family_keys = {family.casefold() for family in families}
    selected_crosswalk = [
        r for r in crosswalk_rows
        if str(r.get("donor_family") or "").casefold() in family_keys
    ]

    input_hashes = {
        "donor_metadata": sha256_file(args.donor_metadata),
    }
    if args.crosswalk:
        input_hashes["donor_crosswalk"] = sha256_file(args.crosswalk)

    all_anchors = []
    all_brackets = []
    for family in families:
        anchors, brackets = build_anchors(rows, [family], selected_crosswalk)
        # filter small groups
        anchors = [a for a in anchors if a["symbol_count"] >= args.min_group_size]
        allowed = {a["function_group"] for a in anchors}
        brackets = [b for b in brackets if b["function_group"] in allowed]
        all_anchors.extend(anchors)
        all_brackets.extend(brackets)

    summary = write_outputs(args.out_dir, args.stem, all_anchors, all_brackets, selected_crosswalk, input_hashes)
    print(json.dumps({k: v for k, v in summary.items() if k != "input_hashes"}, indent=2))


if __name__ == "__main__":
    main()