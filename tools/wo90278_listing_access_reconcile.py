"""WO90278 listing-side access reconcile (RECORD_ONLY).

The WO65803 corrected xref resolves only literal/direct effective addresses.
Every access inside the WO90278 windows is expressed as a computed base
(`@(disp,rN)` after a literal base load) or as a GBR displacement (`@(h'XX,gbr)`),
so the direct-EA census returns no rows for them. This tool walks the pinned
annotated listing, tracks literal register loads and GBR bases, and emits the
access sites whose reconstructed effective span overlaps a WO90278 window.

Each retained site is verified against the raw ROM opcode at its PC.
Python 3 standard library only. Read-only.
"""
import argparse
import csv
import re
from collections import Counter, OrderedDict

VERSION = "WO90278-LISTING-ACCESS-RECONCILE-1.0.0"

TARGETS = OrderedDict([
    ("BANK0_885C", (0xFFFF885C, 0xFFFF88DB, "DMA capture bank 0, 0x80 bytes")),
    ("BANK1_88DC", (0xFFFF88DC, 0xFFFF895B, "DMA capture bank 1, 0x80 bytes")),
    ("OUT_WORDS_895C", (0xFFFF895C, 0xFFFF896B, "eight UWORD conversion outputs")),
    ("ST_+0x50", (0xFFFF19E0, 0xFFFF1A1F, "declared 16 x U32 work array")),
    ("ST_+0x90", (0xFFFF1A20, 0xFFFF1A5F, "declared 16 x U32 work array")),
    ("ST_+0xDE", (0xFFFF1A6E, 0xFFFF1A7D, "8 x UWORD window; extent unresolved")),
    ("ST_+0x12E", (0xFFFF1ABE, 0xFFFF1ABF, "single UWORD accumulator")),
    ("ST_+0x130", (0xFFFF1AC0, 0xFFFF1AC1, "single UWORD accumulator")),
    ("ST_+0x13E", (0xFFFF1ACE, 0xFFFF1ACF, "selector-indexed UWORD base")),
    ("ST_+0x14C", (0xFFFF1ADC, 0xFFFF1ADC, "single state byte")),
    ("ST_+0x150", (0xFFFF1AE0, 0xFFFF1AFF, "declared 8 x U32 candidates")),
    ("ST_+0x170", (0xFFFF1B00, 0xFFFF1B0F, "selector-strided block")),
    ("ST_+0x180", (0xFFFF1B10, 0xFFFF1B1F, "adjacent sibling written by the same +0x170 loop")),
    ("ST_+0x248", (0xFFFF1BD8, 0xFFFF1BDF, "8-byte window; extent unresolved")),
])

CODE_RE = re.compile(r"^([0-9A-F]{8})\s+([0-9A-Fa-f]{2}(?:\s+[0-9A-Fa-f]{2})*)\s+CODE\s+(\S+)(?:\s+(.*))?$")
LABEL_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_@]*):\s*$")
ANN_RE = re.compile(r";\s*h'([0-9A-Fa-f]{1,8})")
DISP_RE = re.compile(r"@\(\s*(h'[0-9A-Fa-f]+|[-+]?\d+|unk_[-0-9A-Fa-f]+)\s*,\s*(r\d+|gbr)\s*\)", re.I)
IDX_RE = re.compile(r"@\(\s*(r0)\s*,\s*(r\d+|gbr)\s*\)", re.I)
IND_RE = re.compile(r"@(r\d+|gbr)\s*$", re.I)
WRITE_MNEM = {"mov.b", "mov.w", "mov.l", "or.b", "or.w", "or.l", "and.b", "and.w", "and.l",
              "xor.b", "xor.w", "xor.l", "tst.b", "tst.w", "tst.l", "add.b", "add.w", "add.l",
              "sub.b", "sub.w", "sub.l"}
FUNC_ENTRY = re.compile(r"^(sub_|INT_|locret_|loc_)", re.I)
FUNC_ENTRY_EXACT = re.compile(r"^(sub_|INT_|prepare_|calculate_|read_|write_)", re.I)


def norm(s):
    return re.sub(r"\s+", " ", (s or "").strip())


def imm_value(tok):
    t = tok.strip().lower()
    if t.startswith("#h'"):
        return int(t[3:].rstrip("'"), 16)
    if t.startswith("#unk_"):
        return int(t[5:], 16)
    if t.startswith("#"):
        t2 = t[1:]
        if re.fullmatch(r"-?\d+", t2):
            return int(t2) & 0xFFFFFFFF
        return None
    return None


def disp_value(tok):
    t = tok.strip().lower()
    if t.startswith("h'"):
        return int(t[2:].rstrip("'"), 16)
    if re.fullmatch(r"-?\d+", t):
        return int(t)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lst", required=True)
    ap.add_argument("--rom", default="VERSA f501.bin")
    ap.add_argument("--out", default="EVIDENCE/EL19A_WO90278_LISTING_ACCESS_RECONCILE_V1.tsv")
    args = ap.parse_args()

    with open(args.rom, "rb") as f:
        rom = f.read()

    regs = {}
    argregs = set()
    func = ""
    gbr = None
    gbr_from = ""
    label = ""
    rows = []
    anchors = []
    stats = Counter()

    with open(args.lst, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            m = LABEL_RE.match(line)
            if m:
                label = m.group(1)
                if FUNC_ENTRY_EXACT.match(label):
                    func = label
                    regs.clear()
                    argregs.clear()
                    gbr = None
                    gbr_from = ""
                continue
            m = CODE_RE.match(line)
            if not m:
                continue
            pc = int(m.group(1), 16)
            op = m.group(2).replace(" ", "").upper()
            mnem = m.group(3).lower()
            ops = norm(m.group(4) or "")
            ann = ANN_RE.search(ops)
            ann_val = int(ann.group(1), 16) if ann else None
            ops = ops.split(";")[0].strip()

            # --- register/gbr state update -------------------------------------
            parts = [p.strip() for p in ops.split(",")]
            if mnem in ("rts", "rte"):
                regs.clear()
                argregs.clear()
                gbr = None
                gbr_from = ""
                continue
            if mnem == "ldc" and len(parts) == 2 and parts[1].lower() == "gbr":
                src = parts[0].lower()
                gbr = regs.get(src)
                gbr_from = "%s<-r%s" % (label, src)
            elif mnem == "stc" and len(parts) == 2 and parts[0].lower() == "gbr":
                dst = parts[1].lower()
                if gbr is None:
                    regs.pop(dst, None)
                else:
                    regs[dst] = gbr
            elif mnem == "mov" and len(parts) == 2 and parts[0].startswith("#"):
                v = imm_value(parts[0])
                dst = parts[1].lower()
                if v is None:
                    regs.pop(dst, None)
                else:
                    regs[dst] = v
            elif mnem in ("mov.w", "mov.l", "mova") and ann_val is not None and len(parts) == 2 \
                    and not parts[1].lower().startswith("@"):
                regs[parts[1].lower()] = ann_val
            elif mnem == "mov" and len(parts) == 2 and re.fullmatch(r"r\d+", parts[1].lower()):
                src, dst = parts[0].lower(), parts[1].lower()
                if src in regs:
                    regs[dst] = regs[src]
                else:
                    regs.pop(dst, None)
                    if src == "r4":
                        argregs.add(dst)
            elif mnem in ("add", "sub") and len(parts) == 2:
                a, dst = parts[0].lower(), parts[1].lower()
                if a.startswith("#"):
                    v = imm_value(a)
                    if v is None or dst not in regs:
                        regs.pop(dst, None)
                    else:
                        regs[dst] = (regs[dst] + (v if mnem == "add" else -v)) & 0xFFFFFFFF
                elif a in regs and dst in regs:
                    v = regs[a] if mnem == "add" else -regs[a]
                    regs[dst] = (regs[dst] + v) & 0xFFFFFFFF
                else:
                    regs.pop(dst, None)
            elif mnem in ("extu.b", "extu.w") and len(parts) == 2:
                src, dst = parts[0].lower(), parts[1].lower()
                if src in regs:
                    mask = 0xFF if mnem == "extu.b" else 0xFFFF
                    regs[dst] = regs[src] & mask
                else:
                    regs.pop(dst, None)
            elif mnem in ("shll", "shll2", "shll8", "shll16", "shlr", "shlr2", "shlr8", "shlr16") \
                    and len(parts) == 1:
                r = parts[0].lower()
                n = {"shll": 1, "shll2": 2, "shll8": 8, "shll16": 16,
                     "shlr": 1, "shlr2": 2, "shlr8": 8, "shlr16": 16}[mnem]
                if r in regs:
                    v = regs[r] << n if mnem.startswith("shll") else regs[r] >> n
                    regs[r] = v & 0xFFFFFFFF
                else:
                    regs.pop(r, None)
            elif mnem.startswith("mul"):
                for p in parts:
                    regs.pop(p.lower(), None)
            elif re.match(r"@r\d+\+", ops):
                r = ops[1:ops.index("+")].lower()
                if r in regs:
                    regs[r] = (regs[r] + (1 if mnem.endswith(".b") else 2 if mnem.endswith(".w") else 4)) & 0xFFFFFFFF
                md = re.search(r",\s*(r\d+)\s*$", ops)
                if md:
                    regs.pop(md.group(1).lower(), None)
            elif ops.startswith("@") and re.search(r",\s*(r\d+)\s*$", ops):
                # memory load: destination comes from memory, not from the LST constant
                regs.pop(re.search(r",\s*(r\d+)\s*$", ops).group(1).lower(), None)
            # any other instruction that writes a register with unknown data:
            elif len(parts) == 2 and re.fullmatch(r"r\d+", parts[1].lower()) and not parts[0].lower().startswith("@"):
                regs.pop(parts[1].lower(), None)

            # --- memory access emission ---------------------------------------
            access = None
            disp = None
            base = None
            form = None
            di = DISP_RE.search(ops)
            ii = IDX_RE.search(ops)
            if di:
                form = "base_disp"
                disp = disp_value(di.group(1))
                base = di.group(2).lower()
            elif ii:
                form = "base_indexed"
                base = ii.group(2).lower()
            elif re.match(r"@(r\d+|gbr)\+?", ops):
                form = "indirect"
                base = re.match(r"@(r\d+|gbr)", ops).group(1).lower()
            elif re.search(r"@(r\d+|gbr)\s*$", ops):
                form = "indirect_store"
                base = re.search(r"@(r\d+|gbr)\s*$", ops).group(1).lower()

            if form and mnem.split(".")[0] in {"mov", "or", "and", "xor", "tst", "add", "sub"}:
                store = bool(re.search(r"@(?:\([^)]*\)|r\d+)\s*$", ops))
                access = "write" if store else "read"
                base_val = gbr if base == "gbr" else regs.get(base)
                width = 1 if mnem.endswith(".b") else 2 if mnem.endswith(".w") else 4
                idx_reg = ii.group(1).lower() if ii else None
                idx_val = regs.get(idx_reg) if idx_reg else None
                if base_val is None:
                    _off_ok = disp is None or 0 <= ((disp or 0) + (idx_val or 0)) < 0x80
                    if (base in argregs and func == "sub_425B0" and _off_ok
                            and ({"BANK0_885C", "BANK1_88DC"} & set(TARGETS))):
                        rom_op = rom[pc:pc + len(op) // 2].hex().upper()
                        off = None
                        if disp is not None and (not idx_reg or idx_val is not None):
                            off = disp + (idx_val or 0)
                        for t in ("BANK0_885C", "BANK1_88DC"):
                            lo, hi, basis = TARGETS[t]
                            rows.append({
                                "target": t,
                                "target_range": "%08X-%08X" % (lo, hi),
                                "resolution": "ARGUMENT_BASE",
                                "corrected_ea": "BANK+0x%s" % ("?" if off is None else "%X" % off),
                                "corrected_end_ea": "-",
                                "span": "-",
                                "width": mnem.split(".")[-1],
                                "access": access,
                                "form": form,
                                "base_register": base,
                                "base_value": "ARGUMENT(r4)",
                                "displacement": "?" if disp is None else "%X" % disp,
                                "index_register": idx_reg or "-",
                                "index_value": "?" if (idx_reg and idx_val is None) else ("%X" % (idx_val or 0) if idx_reg else "-"),
                                "pc": "%08X" % pc,
                                "function": func,
                                "instruction": norm(mnem + " " + ops),
                                "opcode_hex": op,
                                "rom_opcode_hex": rom_op,
                                "opcode_match": "MATCH" if rom_op == op else "MISMATCH",
                                "effective_span_note": "BANK_RELATIVE_BASE_FROM_ARGUMENT",
                            })
                        stats["argument_base_rows"] += 1
                        continue
                    stats["unresolved_base"] += 1
                    continue
                if idx_reg and idx_val is None:
                    # Base is known but the index is dynamic: bound the site to the
                    # window that contains the base; the per-iteration EA is unresolved.
                    resolution = "INDEX_UNRESOLVED"
                    ea = base_val & 0xFFFFFFFF
                    span_hi = None
                    hits = [t for t, (lo, hi, _) in TARGETS.items() if lo <= ea <= hi]
                    if not hits:
                        stats["index_unresolved_outside_windows"] += 1
                        continue
                else:
                    resolution = "EFFECTIVE_RESOLVED"
                    ea = (base_val + (disp or 0) + (idx_val or 0)) & 0xFFFFFFFF
                    hits = [t for t, (lo, hi, _) in TARGETS.items()
                            if ea <= hi and ea + width - 1 >= lo]
                    span_hi = ea + width - 1
                rom_op = rom[pc:pc + len(op) // 2].hex().upper()
                for t in hits:
                    lo, hi, basis = TARGETS[t]
                    rows.append({
                        "target": t,
                        "target_range": "%08X-%08X" % (lo, hi),
                        "resolution": resolution,
                        "corrected_ea": "%08X" % ea,
                        "corrected_end_ea": "-" if span_hi is None else "%08X" % span_hi,
                        "span": "-" if span_hi is None else width,
                        "width": mnem.split(".")[-1],
                        "access": access,
                        "form": form,
                        "base_register": base,
                        "base_value": "%08X" % base_val,
                        "displacement": "?" if disp is None else "%X" % disp,
                        "index_register": idx_reg or "-",
                        "index_value": "?" if (idx_reg and idx_val is None) else ("%X" % (idx_val or 0) if idx_reg else "-"),
                        "pc": "%08X" % pc,
                        "function": func,
                        "instruction": norm(mnem + " " + ops),
                        "opcode_hex": op,
                        "rom_opcode_hex": rom_op,
                        "opcode_match": "MATCH" if rom_op == op else "MISMATCH",
                        "effective_span_note": ("EFFECTIVE_RESOLVED" if span_hi is not None
                                                else "BASE_IN_WINDOW_INDEX_DYNAMIC"),
                    })
                    if ea <= 0xFFFF8FFF or 0xFFFF1900 <= ea <= 0xFFFF1CFF:
                        anchors.append((t, "%08X" % pc, "%08X" % ea))

    rows.sort(key=lambda r: (list(TARGETS).index(r["target"]), r["corrected_ea"], r["pc"]))
    cols = list(rows[0].keys()) if rows else ["target"]
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, delimiter="\t", lineterminator="\r\n")
        w.writeheader()
        for r in rows:
            w.writerow(r)

    print("retained_rows=%d unique_pcs=%d" % (len(rows), len({r["pc"] for r in rows})))
    for t in TARGETS:
        print("  %-16s %3d" % (t, sum(1 for r in rows if r["target"] == t)))
    print("opcode_match:", dict(Counter(r["opcode_match"] for r in rows)))
    print("access:", dict(Counter(r["access"] for r in rows)))
    print("form:", dict(Counter(r["form"] for r in rows)))
    print("unresolved_base_skipped:", stats["unresolved_base"])
    print("wrote", args.out)


if __name__ == "__main__":
    main()
