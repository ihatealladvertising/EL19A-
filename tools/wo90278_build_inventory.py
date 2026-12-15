"""WO90278 combine step (RECORD_ONLY).

Merges the corrected-xref cross-check with the listing-side access reconcile
into the single published inventory, and prints the evidence counts used in
EVIDENCE/EL19A_WO90278_CORRECTED_EA_INVENTORY_V1.md.
"""
import csv
import sys
from collections import Counter, OrderedDict

XREF = "EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv"
LISTING = "EVIDENCE/EL19A_WO90278_LISTING_ACCESS_RECONCILE_V1.tsv"
OUT = "EVIDENCE/EL19A_WO90278_CORRECTED_EA_INVENTORY_V1.tsv"

TARGETS = OrderedDict([
    ("BANK0_885C", (0xFFFF885C, 0xFFFF88DB)),
    ("BANK1_88DC", (0xFFFF88DC, 0xFFFF895B)),
    ("OUT_WORDS_895C", (0xFFFF895C, 0xFFFF896B)),
    ("ST_+0x50", (0xFFFF19E0, 0xFFFF1A1F)),
    ("ST_+0x90", (0xFFFF1A20, 0xFFFF1A5F)),
    ("ST_+0xDE", (0xFFFF1A6E, 0xFFFF1A7D)),
    ("ST_+0x12E", (0xFFFF1ABE, 0xFFFF1ABF)),
    ("ST_+0x130", (0xFFFF1AC0, 0xFFFF1AC1)),
    ("ST_+0x13E", (0xFFFF1ACE, 0xFFFF1ACF)),
    ("ST_+0x14C", (0xFFFF1ADC, 0xFFFF1ADC)),
    ("ST_+0x150", (0xFFFF1AE0, 0xFFFF1AFF)),
    ("ST_+0x170", (0xFFFF1B00, 0xFFFF1B0F)),
    ("ST_+0x180", (0xFFFF1B10, 0xFFFF1B1F)),
    ("ST_+0x248", (0xFFFF1BD8, 0xFFFF1BDF)),
])


def read_tsv(path):
    with open(path, newline="", encoding="utf-8", errors="replace") as f:
        r = csv.DictReader((l for l in f if not l.startswith("#")), delimiter="\t")
        return list(r)


def main():
    xref = read_tsv(XREF)
    listing = read_tsv(LISTING)
    print("xref_rows=%d" % len(xref))
    print("xref_opcode_validation:", dict(Counter(r["opcode_validation"] for r in xref)))

    # corrected-xref rows per window (span overlap)
    per_x = Counter()
    for r in xref:
        if r["corrected_ea"] in ("?", ""):
            continue
        ea = int(r["corrected_ea"], 16)
        sp = int(r["access_span"])
        for t, (lo, hi) in TARGETS.items():
            if ea <= hi and ea + sp - 1 >= lo:
                per_x[t] += 1
    print("xref_rows_in_windows:", dict(per_x), "total", sum(per_x.values()))

    # xref index by (pc,ea)
    xidx = Counter()
    for r in xref:
        if r["corrected_ea"] in ("?", ""):
            continue
        xidx[(r["pc"].upper(), r["corrected_ea"].upper())] += 1

    cols = ["target", "target_range", "resolution", "corrected_ea", "corrected_end_ea",
            "span", "width", "access", "form", "base_register", "base_value",
            "displacement", "index_register", "index_value", "pc", "function",
            "instruction", "opcode_hex", "rom_opcode_hex", "opcode_match",
            "xref_direct_ea_rows", "xref_status", "effective_span_note"]
    out = []
    for r in listing:
        ea_txt = r["corrected_ea"]
        n = xidx.get((r["pc"].upper(), ea_txt.upper()), 0) if ea_txt.startswith("FFFF") else 0
        out.append({
            "target": r["target"],
            "target_range": r["target_range"],
            "resolution": r["resolution"],
            "corrected_ea": ea_txt,
            "corrected_end_ea": r["corrected_end_ea"],
            "span": r["span"],
            "width": r["width"],
            "access": r["access"],
            "form": r["form"],
            "base_register": r["base_register"],
            "base_value": r["base_value"],
            "displacement": r["displacement"],
            "index_register": r["index_register"],
            "index_value": r["index_value"],
            "pc": r["pc"],
            "function": r["function"],
            "instruction": r["instruction"],
            "opcode_hex": r["opcode_hex"],
            "rom_opcode_hex": r["rom_opcode_hex"],
            "opcode_match": r["opcode_match"],
            "xref_direct_ea_rows": n,
            "xref_status": "PRESENT_IN_CORRECTED_XREF" if n else "NO_DIRECT_EA_ROW_IN_CORRECTED_XREF",
            "effective_span_note": r["effective_span_note"],
        })

    out.sort(key=lambda r: (list(TARGETS).index(r["target"]), r["pc"]))
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, delimiter="\t", lineterminator="\r\n")
        w.writeheader()
        for r in out:
            w.writerow(r)
    print("inventory_rows=%d unique_pcs=%d" % (len(out), len({r["pc"] for r in out})))
    for t in TARGETS:
        sub = [r for r in out if r["target"] == t]
        print("  %-16s rows=%3d xref=%3d  resolved=%3d idx_unres=%3d arg=%3d  read=%3d write=%3d"
              % (t, len(sub), per_x[t],
                 sum(1 for r in sub if r["resolution"] == "EFFECTIVE_RESOLVED"),
                 sum(1 for r in sub if r["resolution"] == "INDEX_UNRESOLVED"),
                 sum(1 for r in sub if r["resolution"] == "ARGUMENT_BASE"),
                 sum(1 for r in sub if r["access"] == "read"),
                 sum(1 for r in sub if r["access"] == "write")))
    print("opcode_match:", dict(Counter(r["opcode_match"] for r in out)))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
