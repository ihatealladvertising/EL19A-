#!/usr/bin/env python3
"""Phase 4: segmentation of the r9 image, gaps, and the 0x840000-0x87C9E4 region."""
import csv
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p4_lib as P

rom = P.load_rom()
bl = P.blocks(rom)
md = P.make_md()
img = P.Image(bl)

trace = []
with (P.P2 / "reconstructed/traceability/r9_addr24_trace.tsv").open(encoding="utf-8") as f:
    for x in csv.DictReader(f, delimiter="\t"):
        trace.append(dict(i=int(x["record_index"]), A=int(x["image_address_hex"], 16), L=int(x["length"]),
                          rl=int(x["record_length"]) if "record_length" in x else None))
assert len(trace) == len(bl) == 21302
for t, b in zip(trace, bl):
    assert t["i"] == b["i"] and t["A"] == b["A"] and t["L"] == b["L"]

# build segments and gaps
segs = []
for t in trace:
    if not segs or t["A"] != segs[-1]["end"]:
        segs.append(dict(sid=len(segs) + 1, start=t["A"], end=t["A"] + t["L"], blocks=[t]))
    else:
        segs[-1]["end"] = t["A"] + t["L"]
        segs[-1]["blocks"].append(t)
gaps = []
for s1, s2 in zip(segs, segs[1:]):
    if s2["start"] > s1["end"]:
        gaps.append(dict(start=s1["end"], end=s2["start"], length=s2["start"] - s1["end"],
                         after=s1["sid"], before=s2["sid"]))
assert sum(g["length"] for g in gaps) + sum(s["end"] - s["start"] for s in segs) == segs[-1]["end"] - segs[0]["start"]


def seg_of(a):
    for s in segs:
        if s["start"] <= a < s["end"]:
            return s
    return None


bl_by_i = {b["i"]: b for b in bl}
refs = P.refs_from_stream()
bt_valid = P.branch_targets(bl, valid_only=True)
bt_all = P.branch_targets(bl, valid_only=False)

refc = Counter()
for r in refs:
    s = seg_of(r["addr"])
    if s:
        refc[s["sid"]] += 1
btc_v = Counter()
for t in bt_valid:
    s = seg_of(t["target"])
    if s:
        btc_v[s["sid"]] += 1
btc_a = Counter()
for t in bt_all:
    s = seg_of(t["target"])
    if s:
        btc_a[s["sid"]] += 1

# Phase 3 known reference counts for the 0xA40000 alias window
refs_A4 = [r for r in refs if r["addr"] == 0xA40000]
refs_ext = [r for r in refs if 0x840000 <= r["addr"] < 0x87C9E4 and seg_of(r["addr"]) is not None]

COPY_NOTE = {
    "ext": "data segment: no branch from valid code targets it; referenced by lis/addi pointers and r2=0x8484C4; copied to 0x00A40000-0x00A7FFFF at 0x585284-0x5852B8",
    "int": "code/data inside the 0x400000-0x5FFFFF internal-block window",
}
srows = []
for s in segs:
    bks = [bl_by_i[t["i"]] for t in s["blocks"]]
    nvalid = sum(1 for b in bks if P.valid_source(b))
    nlike = sum(1 for b in bks if P.code_like(b["body"]))
    cls = "ext_840000" if s["start"] >= 0x840000 else "int_flash_window"
    srows.append(dict(
        segment=s["sid"], start=P.hexs(s["start"], 6), end=P.hexs(s["end"], 6),
        length=s["end"] - s["start"], records=len(s["blocks"]),
        first_record=s["blocks"][0]["i"], last_record=s["blocks"][-1]["i"],
        region_class=cls, valid_source_blocks=nvalid, code_like_blocks=nlike,
        code_like_pct="%.1f" % (100.0 * nlike / len(bks)),
        refs_from_valid_code=refc[s["sid"]], valid_branch_targets=btc_v[s["sid"]],
        all_block_branch_targets=btc_a[s["sid"]], note=COPY_NOTE["ext" if cls == "ext_840000" else "int"]))
P.write_tsv("image_segments_p4.tsv", list(srows[0].keys()), srows)

grows = []
big_note = {
    0x5B5EA4: "largest gap, between last block of the flash-window segment and 0x840000",
    0x54C48C: "large gap inside the flash-window segment list",
    0x4CCB51: "large gap inside the flash-window segment list",
    0x86C97E: "large gap inside the 0x840000 segment list",
}
for k, g in enumerate(gaps, start=1):
    cls = "short (<=16 bytes)" if g["length"] <= 16 else "large (>16 bytes)"
    grows.append(dict(gap=k, start=P.hexs(g["start"], 6), end=P.hexs(g["end"], 6),
                      length=g["length"], class_=cls, after_segment=g["after"], before_segment=g["before"],
                      note=big_note.get(g["start"], "")))
P.write_tsv("image_gaps_p4.tsv", ["gap", "start", "end", "length", "class_", "after_segment",
                                  "before_segment", "note"], grows)

inside = [s for s in segs if s["start"] < 0x800000]
ext = [s for s in segs if s["start"] >= 0x800000]
out = dict(
    span_start="0x480000", span_end="0x87C9E4", span_bytes=segs[-1]["end"] - segs[0]["start"],
    covered_bytes=sum(s["end"] - s["start"] for s in segs),
    gap_count=len(gaps), gap_bytes=sum(g["length"] for g in gaps),
    segment_count=len(segs),
    flash_window=dict(segments=len(inside), start=P.hexs(inside[0]["start"], 6), end=P.hexs(inside[-1]["end"], 6),
                      bytes=sum(s["end"] - s["start"] for s in inside), records=sum(len(s["blocks"]) for s in inside)),
    ext_840000=dict(segments=len(ext), start=P.hexs(ext[0]["start"], 6), end=P.hexs(ext[-1]["end"], 6),
                    bytes=sum(s["end"] - s["start"] for s in ext), records=sum(len(s["blocks"]) for s in ext),
                    valid_source_blocks=sum(1 for b in bl if b["A"] >= 0x840000 and P.valid_source(b)),
                    code_like_blocks=sum(1 for b in bl if b["A"] >= 0x840000 and P.code_like(b["body"])),
                    valid_branch_targets=sum(btc_v[s["sid"]] for s in ext),
                    all_block_branch_targets=sum(btc_a[s["sid"]] for s in ext),
                    refs_from_valid_code=sum(refc[s["sid"]] for s in ext)),
    short_gaps=sum(1 for g in gaps if g["length"] <= 16),
    large_gaps=sum(1 for g in gaps if g["length"] > 16),
    refs_0xA40000=len(refs_A4),
    refs_0xA40000_rows=refs_A4,
    segments=srows, gaps=grows,
)

# constant-address memory operations into the 0x840000-0x87FFFF window and its alias 0xA40000-0xA7FFFF
from capstone.ppc import PPC_OP_IMM, PPC_OP_MEM, PPC_OP_REG  # noqa: E402
ext_ops = []
for b in bl:
    if not P.valid_source(b):
        continue
    regs = {}
    for ins in P.disasm_block(md, b):
        ops = ins.operands
        nm = ins.mnemonic
        rd = ins.reg_name(ops[0].reg) if ops and ops[0].type == PPC_OP_REG else None
        if nm == "lis" and len(ops) == 2 and ops[1].type == PPC_OP_IMM:
            regs[rd] = (ops[1].imm & 0xFFFF) << 16
        elif nm == "addi" and len(ops) == 3 and ops[1].type == PPC_OP_REG and ops[2].type == PPC_OP_IMM:
            ra = ins.reg_name(ops[1].reg)
            if ra in regs:
                regs[rd] = (regs[ra] + ops[2].imm) & 0xFFFFFFFF
            else:
                regs.pop(rd, None)
        else:
            for op in ops:
                if op.type == PPC_OP_MEM:
                    base = ins.reg_name(op.mem.base)
                    if base in regs:
                        ea = (regs[base] + op.mem.disp) & 0xFFFFFFFF
                        if 0x840000 <= ea < 0x880000 or 0xA40000 <= ea < 0xA80000:
                            win = "0x840000" if ea < 0x880000 else "0xA40000"
                            ext_ops.append(dict(here=P.hexs(ins.address, 6), instruction=(nm + " " + ins.op_str).strip(),
                                                kind=("write" if nm.startswith("st") else "read"),
                                                target=P.hexs(ea, 6), window=win, block=P.hexs(b["A"], 6)))
            if rd and nm not in ("cmpwi", "cmplwi", "stwu"):
                regs.pop(rd, None)
P.write_tsv("ext_region_access.tsv", ["here", "instruction", "kind", "target", "window", "block"], ext_ops)
ec = Counter((o["kind"], o["window"]) for o in ext_ops)
ecp = Counter((o["kind"], o["window"], int(o["target"], 16) >> 12) for o in ext_ops)
out["ext_region_access"] = dict(reads_840000=ec[("read", "0x840000")], reads_A40000=ec[("read", "0xA40000")],
                                writes_840000=ec[("write", "0x840000")], writes_A40000=ec[("write", "0xA40000")],
                                read_pages_840000={"0x%X000" % k: v for (kind, win, k), v in sorted(ecp.items())
                                                   if kind == "read" and win == "0x840000"},
                                write_rows=[o for o in ext_ops if o["kind"] == "write"])
P.dump("segments.json", out)
print("segments:", len(segs), "inside:", len(inside), "ext:", len(ext))
print("covered:", out["covered_bytes"], "gaps:", out["gap_count"], out["gap_bytes"])
print("ext840000:", {k: out["ext_840000"][k] for k in ("segments", "bytes", "records", "valid_source_blocks",
                                                         "code_like_blocks", "valid_branch_targets", "all_block_branch_targets",
                                                         "refs_from_valid_code")})
print("refs to 0xA40000:", len(refs_A4), refs_A4)
print("ext access:", {k: v for k, v in out["ext_region_access"].items() if k != "read_pages_840000"})
print("read pages 840000:", out["ext_region_access"]["read_pages_840000"])
