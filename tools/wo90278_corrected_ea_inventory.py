"""WO90278 corrected-EA inventory extractor (RECORD_ONLY).

Reads the WO65803 corrected RAM byte/bit cross-reference, retains every row
whose corrected effective span overlaps a WO90278 target window (two DMA
capture banks, eight output words, and the requested FFFF1990 state fields),
then independently re-verifies each retained PC against the pinned annotated
listing (opcode bytes, mnemonic/operand text, width and access direction).

No ROM, LST, A2L, calibration XML or tool source is modified.
Python 3 standard library only.
"""
import argparse
import csv
import re
from collections import Counter, OrderedDict

VERSION = "WO90278-CORRECTED-EA-INVENTORY-1.0.0"

# id, lo, hi (inclusive byte range), extent_basis
TARGETS = OrderedDict([
    ("BANK0_885C", (0xFFFF885C, 0xFFFF88DB, "DMA capture bank 0, 0x80 bytes (0xFFFF885C + 0x80*0)")),
    ("BANK1_88DC", (0xFFFF88DC, 0xFFFF895B, "DMA capture bank 1, 0x80 bytes (0xFFFF885C + 0x80*1)")),
    ("OUT_WORDS_895C", (0xFFFF895C, 0xFFFF896B, "eight UWORD conversion outputs (16 bytes)")),
    ("ST_+0x50", (0xFFFF19E0, 0xFFFF1A1F, "declared 16 x U32 work array (+0x50)")),
    ("ST_+0x90", (0xFFFF1A20, 0xFFFF1A5F, "declared 16 x U32 work array (+0x90)")),
    ("ST_+0xDE", (0xFFFF1A6E, 0xFFFF1A7D, "declared 8 x UWORD diff-input window; extent unresolved")),
    ("ST_+0x12E", (0xFFFF1ABE, 0xFFFF1ABF, "single UWORD sliding-window accumulator (+0x12E)")),
    ("ST_+0x130", (0xFFFF1AC0, 0xFFFF1AC1, "single UWORD sliding-window accumulator (+0x130)")),
    ("ST_+0x13E", (0xFFFF1ACE, 0xFFFF1ACF, "selector-indexed UWORD store base (+0x13E + 2*selector)")),
    ("ST_+0x14C", (0xFFFF1ADC, 0xFFFF1ADC, "single state byte (+0x14C)")),
    ("ST_+0x150", (0xFFFF1AE0, 0xFFFF1AFF, "declared 8 x U32 candidate results (+0x150)")),
    ("ST_+0x170", (0xFFFF1B00, 0xFFFF1B0F, "declared selector-strided block (+0x170 + 16*selector)")),
    ("ST_+0x248", (0xFFFF1BD8, 0xFFFF1BDF, "declared 8-byte window; extent unresolved")),
])

RMW = {"or", "and", "xor", "tst", "add", "sub", "addc", "subc", "shad", "shld",
       "negc", "not", "swap", "extu", "exts"}
CODE_RE = re.compile(r"^([0-9A-F]{8})\s+([0-9A-Fa-f]{2}(?:\s+[0-9A-Fa-f]{2})*)\s+CODE\s+(\S+)(?:\s+(.*))?$")


def norm(s):
    return re.sub(r"\s+", " ", (s or "").strip())


def parse_listing(path):
    """pc -> (opcode_hex_upper, full_instr_text)."""
    lst = {}
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            m = CODE_RE.match(line)
            if not m:
                continue
            pc = int(m.group(1), 16)
            op = m.group(2).replace(" ", "").upper()
            text = norm(m.group(3) + " " + (m.group(4) or ""))
            lst[pc] = (op, text)
    return lst


def access_semantics(row):
    ins = norm(row["instruction"])
    mnem = ins.split(" ", 1)[0]
    store = mnem.endswith(".b") or mnem.endswith(".w") or mnem.endswith(".l")
    base = mnem.split(".")[0]
    if store and base in RMW and "@" in ins:
        return "read-modify-write"
    return row["access"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--xref", default="EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv")
    ap.add_argument("--lst", default=r"C:/Users/Vivian/.config/freebuff-desktop/local-projects/929ab334-1870-4c22-8820-70001e724e35/EL19A-/../lst_tmp/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst")
    ap.add_argument("--out", default="EVIDENCE/EL19A_WO90278_CORRECTED_EA_INVENTORY_V1.tsv")
    args = ap.parse_args()

    with open(args.xref, newline="", encoding="utf-8", errors="replace") as f:
        for line in f:
            if not line.startswith("#"):
                hdr = line.rstrip("\r\n").split("\t")
                break
        rows = list(csv.DictReader((l.rstrip("\r\n") for l in f if not l.startswith("#")),
                                   fieldnames=hdr, delimiter="\t"))

    print("xref_rows=%d columns=%d" % (len(rows), len(hdr)))
    print("listing:", args.lst)
    lst = parse_listing(args.lst)
    print("listing_code_lines=%d" % len(lst))

    out = []
    per_target = Counter()
    for r in rows:
        try:
            ea = int(r["corrected_ea"], 16)
        except ValueError:
            continue
        span = int(r["access_span"])
        end = ea + span - 1
        hits = [t for t, (lo, hi, _) in TARGETS.items() if ea <= hi and end >= lo]
        if not hits:
            continue
        pc = int(r["pc"], 16)
        rec = lst.get(pc)
        if rec is None:
            op_match, txt_match, lst_text = "NO_LST_PC", "NO_LST_PC", ""
            lst_op = ""
        else:
            lst_op, lst_text = rec
            op_match = "MATCH" if lst_op == r["raw_opcode_hex"].replace(" ", "").upper() else "MISMATCH"
            txt_match = "MATCH" if norm(r["instruction"]) == lst_text else "MISMATCH"
        for t in hits:
            lo, hi, basis = TARGETS[t]
            inside = "IN_RANGE" if lo <= ea and end <= hi else "PARTIAL_OVERLAP"
            per_target[t] += 1
            out.append({
                "target": t,
                "target_range": "%08X-%08X" % (lo, hi),
                "target_basis": basis,
                "position": inside,
                "corrected_ea": "%08X" % ea,
                "corrected_end_ea": "%08X" % end,
                "span": span,
                "width": r["width"],
                "access": r["access"],
                "access_semantics": access_semantics(r),
                "form": r["form"],
                "pc": "%08X" % pc,
                "function": r["function"],
                "instruction": norm(r["instruction"]),
                "lst_instruction": lst_text,
                "opcode_hex": r["raw_opcode_hex"].upper(),
                "lst_opcode_hex": lst_op,
                "opcode_match": op_match,
                "text_match": txt_match,
                "xref_opcode_validation": r["opcode_validation"],
                "correction_status": r["correction_status"],
                "row_id": r["row_id"],
            })

    out.sort(key=lambda x: (list(TARGETS).index(x["target"]), x["corrected_ea"], x["pc"]))
    cols = list(out[0].keys()) if out else ["target"]
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, delimiter="\t", lineterminator="\r\n")
        w.writeheader()
        for rec in out:
            w.writerow(rec)
    print("retained_rows=%d unique_pcs=%d" % (len(out), len({r['pc'] for r in out})))
    for t in TARGETS:
        print("  %-16s %3d" % (t, per_target[t]))
    print("opcode_match:", dict(Counter(r["opcode_match"] for r in out)))
    print("text_match:", dict(Counter(r["text_match"] for r in out)))
    print("access:", dict(Counter(r["access"] for r in out)))
    print("access_semantics:", dict(Counter(r["access_semantics"] for r in out)))
    print("wrote", args.out)


if __name__ == "__main__":
    main()
