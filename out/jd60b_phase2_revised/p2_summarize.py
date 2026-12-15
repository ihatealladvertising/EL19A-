#!/usr/bin/env python3
"""Phase 2: merge measured results into reconstruction_comparison.tsv.

Read-only with respect to the input and to the reconstructions; rewrites only
reconstruction_comparison.tsv, adding the architecture compatibility and
branch-target columns from raw/arch.json and raw/branch.json.
"""
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p2_lib as L

out = L.outdir()
arch = json.loads((out / "raw" / "arch.json").read_text(encoding="utf-8"))["bins"]
branch = json.loads((out / "raw" / "branch.json").read_text(encoding="utf-8"))["aggregate_full_stream"]
recon = json.loads((out / "raw" / "reconstruction.json").read_text(encoding="utf-8"))
recom = json.loads((out / "raw" / "reconstruction.json").read_text(encoding="utf-8"))

# read the base table that p2_reconstruct.py wrote
with (out / "reconstruction_comparison.tsv").open(encoding="utf-8", newline="") as f:
    rows = list(csv.DictReader(f, delimiter="\t"))
cols = list(rows[0].keys())


def arch_text(b):
    a = arch.get(b)
    if not a:
        return ""
    p = a["ppc_phase0"]
    s = a["sh2_phase0"]
    return ("where_r1_is_supported; ppc common_opcode %.2f%% prologue %d epilogue %d; "
            "sh2 prologue %d epilogue %d; code_like_256w %.2f%%" % (
                p["common_opcode_pct"], p["idioms"]["prologue_stwu_then_mflr"],
                p["idioms"]["epilogue_addi_r1_then_blr"],
                s["idioms"]["prologue_sts_then_add_r15"],
                s["idioms"]["epilogue_lds_then_rts"],
                a["code_like_windows_ppc"]["code_like_pct"]))


def branch_text(b):
    pp = branch.get(b + "|ppc32_be")
    sh = branch.get(b + "|sh2_be")
    if not pp:
        return ""
    return ("ppc direct %d inside %.2f%% aligned %.2f%%; sh2 direct %d inside %.2f%%" % (
        pp.get("direct", 0), L.rate(pp.get("inside", 0), pp.get("direct", 0)),
        L.rate(pp.get("aligned", 0), pp.get("direct", 0)),
        sh.get("direct", 0), L.rate(sh.get("inside", 0), sh.get("direct", 0))))


for r in rows:
    rid = r["rule_id"]
    r["architecture_compatibility"] = arch_text(rid)
    r["branch_target_consistency"] = branch_text(rid)
    if rid == "r8_sparse_address_map" and "r8_sparse_address_map" in recon:
        r["architecture_compatibility"] = "map only; not decoded"

with (out / "reconstruction_comparison.tsv").open("w", encoding="utf-8", newline="\n") as f:
    w = csv.DictWriter(f, fieldnames=cols, delimiter="\t", lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow(r)
print("updated", out / "reconstruction_comparison.tsv", len(rows), "rows")
