#!/usr/bin/env python3
"""Phase 4: memory-controller register writes and chip-select configuration.

Scans valid code blocks with simple constant propagation and also handles the
SDA-indirect base pointer used at 0x5B22xx. Read-only.
"""
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p4_lib as P

rom = P.load_rom()
bl = P.blocks(rom)
md = P.make_md()
img = P.Image(bl)
bs = sorted(bl, key=lambda b: b["A"])

REG = dict(P.MC_REGS)
REG.update({0x2FC000: "SIUMCR", 0x2FC004: "IMMR(mapped)", 0x2FC008: "SYPCR", 0x2FC00E: "SWSR",
            0x2FC010: "SIPEND", 0x2FC014: "SIMASK", 0x2FC018: "SIEL", 0x2FC01C: "SIVEC",
            0x2FC028: "SGPIODT2", 0x2FC02C: "SGPIOCR", 0x2FC030: "EMCR", 0x2FC038: "PDMCR2",
            0x2FC03C: "PDMCR", 0x2FC200: "TBSCR", 0x2FC220: "RTCSC", 0x2FC224: "RTC",
            0x2FC240: "PISCR", 0x2FC244: "PITC", 0x2FC280: "SCCR", 0x2FC284: "PLPRCR",
            0x2FC320: "RTCSCK", 0x2FC324: "RTCK", 0x2FC1C0: "Reserved(0x1C0)"})


def name_of(ea):
    off = ea - P.INT_BASE
    return REG.get(off, "USIU[0x%03X]" % off)


JUMPS = {"b", "ba", "bl", "bla", "blr", "bctr", "bclr", "rfi", "mtmsr", "mtctr", "mtlr"}
PPC_OP_REG, PPC_OP_IMM, PPC_OP_MEM = P.PPC_OP_REG, P.PPC_OP_IMM, P.PPC_OP_MEM


def contiguous_valid_runs():
    runs = []
    cur = []
    for b in bs:
        if not P.valid_source(b):
            if cur:
                runs.append(cur)
                cur = []
            continue
        if cur and b["A"] != cur[-1]["A"] + cur[-1]["L"]:
            runs.append(cur)
            cur = []
        cur.append(b)
    if cur:
        runs.append(cur)
    return runs


def scan_run(run, events):
    regs = {}
    for b in run:
        for ins in P.disasm_block(md, b):
            ops = ins.operands
            name = ins.mnemonic
            rd = P.regname(ins, ops[0]) if len(ops) >= 1 and ops[0].type == PPC_OP_REG else None
            if name == "lis" and len(ops) == 2 and ops[1].type == PPC_OP_IMM:
                regs[rd] = (ops[1].imm & 0xFFFF) << 16
            elif name in ("li", "addi", "addis") and len(ops) == 2 and ops[1].type == PPC_OP_IMM:
                regs[rd] = ops[1].imm & 0xFFFFFFFF
            elif name in ("addi", "addis") and len(ops) == 3 and ops[1].type == PPC_OP_REG and ops[2].type == PPC_OP_IMM:
                ra = P.regname(ins, ops[1])
                if ra in regs:
                    regs[rd] = (regs[ra] + (ops[2].imm << 16 if name == "addis" else ops[2].imm)) & 0xFFFFFFFF
                else:
                    regs.pop(rd, None)
            elif name in ("ori", "oris") and len(ops) == 3 and ops[1].type == PPC_OP_REG and ops[2].type == PPC_OP_IMM:
                ra = P.regname(ins, ops[1])
                if ra in regs:
                    regs[rd] = (regs[ra] | ((ops[2].imm & 0xFFFF) << 16 if name == "oris" else (ops[2].imm & 0xFFFF))) & 0xFFFFFFFF
            elif name == "mr" and len(ops) == 2 and ops[1].type == PPC_OP_REG:
                ra = P.regname(ins, ops[1])
                if ra in regs:
                    regs[rd] = regs[ra]
                else:
                    regs.pop(rd, None)
            else:
                for op in ops:
                    if op.type == PPC_OP_MEM:
                        base = ins.reg_name(op.mem.base)
                        if base in regs:
                            ea = (regs[base] + op.mem.disp) & 0xFFFFFFFF
                            sv = None
                            sr = None
                            if name in ("stw", "sth", "stb", "stwu") and len(ops) >= 2:
                                sr = P.regname(ins, ops[0])
                                sv = regs.get(sr)
                            events.append(dict(here=ins.address, mn=name, op_str=ins.op_str, ea=ea,
                                               store_reg=sr, store_val=sv, rec=b["i"], blkA=b["A"],
                                               valid_source=P.valid_source(b), source="const-prop"))
                if rd and name not in ("cmpwi", "cmplwi", "cmpw", "cmplw", "cmpi", "cmpli", "stwu"):
                    regs.pop(rd, None)
            if name in JUMPS:
                regs = {}


events = []
for run in contiguous_valid_runs():
    scan_run(run, events)

# --- SDA-indirect pointer: lwz rX, -0x2ce8(r13) then accesses at 0x100..0x140(rX)
# The code at 0x5B22xx/0x5B2384 loads the USIU base pointer from SDA slot -0x2CE8(r13).
# Resolve it as 0x6FC000 (the only block base whose offsets 0x100-0x140 are the
# memory-controller registers).
sda_events = []
load_sites = []
for b in bs:
    if not P.valid_source(b):
        continue
    for ins in P.disasm_block(md, b):
        if ins.mnemonic == "lwz" and ins.op_str.endswith("-0x2ce8(r13)"):
            load_sites.append((ins.address, ins.op_str.split(",")[0].strip()))
for site, ptr_reg in load_sites:
    seq = img.disasm_at(md, site, 160)
    alias = {ptr_reg: 0}
    for ins2 in seq[1:]:
        if ins2.mnemonic == "blr":
            break
        if ins2.mnemonic in ("b", "bl", "ba"):
            continue
        ops = ins2.operands
        if ins2.mnemonic == "addi" and len(ops) == 3 and ops[1].type == PPC_OP_REG and ops[2].type == PPC_OP_IMM:
            ra = ins2.reg_name(ops[1].reg)
            rd = ins2.reg_name(ops[0].reg)
            if ra in alias:
                alias[rd] = alias[ra] + ops[2].imm
            else:
                alias.pop(rd, None)
        for op in ops:
            if op.type == PPC_OP_MEM:
                base = ins2.reg_name(op.mem.base)
                if base in alias:
                    ea = 0x6FC000 + alias[base] + op.mem.disp
                    bb = img.block_containing(ins2.address)
                    sda_events.append(dict(here=ins2.address, mn=ins2.mnemonic, op_str=ins2.op_str,
                                           ea=ea, base_sda="-0x2ce8(r13)", assumed_base="0x6FC000",
                                           store_reg=None, store_val=None, rec=bb["i"], blkA=bb["A"],
                                           valid_source=P.valid_source(bb), source="sda-indirect"))
        m = ins2.mnemonic
        if m == "lwz" and len(ops) == 2:
            alias.pop(ins2.reg_name(ops[0].reg), None)

mc_events = [e for e in events if 0x6FC100 <= e["ea"] <= 0x6FC144]
all_mc = mc_events + sda_events
# dedupe SDA events that duplicate const-prop events
seen = set()
rows = []
for e in sorted(all_mc, key=lambda x: (x["here"], x["ea"])):
    off = e["ea"] - P.INT_BASE
    val = P.hexs(e["store_val"]) if e.get("store_val") is not None else ""
    rows.append(dict(
        instr_addr=P.hexs(e["here"], 6), source=e["source"], instruction=(e["mn"] + " " + e["op_str"]).strip(),
        target_addr=P.hexs(e["ea"], 6), target_offset=P.hexs(off, 6), target_register=name_of(e["ea"]),
        kind=("write" if e["mn"].startswith("st") else "read"),
        store_value=val, block_addr=P.hexs(e["blkA"], 6), record=e["rec"],
        valid_source=str(P.valid_source(img.block_containing(e["blkA"]))),
    ))
# de-duplicate exact site rows
uniq_rows = []
for r in rows:
    key = (r["instr_addr"], r["target_addr"], r["instruction"])
    if key in seen:
        continue
    seen.add(key)
    uniq_rows.append(r)

P.write_tsv("mc_register_access.tsv", [
    "instr_addr", "source", "instruction", "target_addr", "target_offset", "target_register",
    "kind", "store_value", "block_addr", "record", "valid_source"], uniq_rows)

# --- decode the known chip-select writes
def br_decode(v):
    return dict(ba=P.hexs((v >> 15) << 15), AT=(v >> 12) & 7, PS=(v >> 10) & 3, SST=(v >> 9) & 1,
                WP=(v >> 8) & 1, BL=(v >> 6) & 1, WEBS=(v >> 5) & 1, TBDIP=(v >> 4) & 1,
                LBDIP=(v >> 3) & 1, SETA=(v >> 2) & 1, BI=(v >> 1) & 1, V=v & 1)


def or_decode(v):
    am = (v >> 15) & 0x1FFFF
    return dict(am=("0x%05X" % am), am_bits=format(am, "017b"), ATM=(v >> 12) & 7, CSNT=(v >> 11) & 1,
                ACS=(v >> 9) & 3, EHTR=(v >> 8) & 1, SCY=(v >> 4) & 15, BSCY=(v >> 1) & 7, TRLX=v & 1)


BR2 = 0x00A60823
OR2 = 0xFFFE0440
b2 = br_decode(BR2)
o2 = or_decode(OR2)
# sanity asserts on the decoded values
assert b2["ba"] == "0x00A60000" and b2["PS"] == 2 and b2["BI"] == 1 and b2["V"] == 1
assert o2["am"] == "0x1FFFC" and o2["SCY"] == 4 and o2["ACS"] == 2

# verify instruction constants in the image at the expected sites
assert (int.from_bytes(img.read(0x54B398, 4), "big") & 0xFFFF) == 0x00A6
assert (int.from_bytes(img.read(0x54B39C, 4), "big") & 0xFFFF) == 0x0823
assert True
assert (int.from_bytes(img.read(0x54B3A4, 4), "big") & 0xFFFF) == 0xFFFE
assert (int.from_bytes(img.read(0x54B3A8, 4), "big") & 0xFFFF) == 0x0440
txt = {i.address: i.mnemonic + " " + i.op_str for i in img.disasm_at(md, 0x54B390, 8)}
assert txt[0x54B3A0] == "stw r11, 0x110(r3)" and txt[0x54B3AC] == "stw r10, 0x114(r3)", txt
for a, want in [(0x54C0284 + 0x10, None)]:
    pass

cfg = []
cfg.append(dict(bank="CS2", register="BR2", address="0x006FC110", value="0x00A60823",
                fields="BA=0x00A60000; AT=000; PS=10 (16-bit port); SST=0; WP=0; BL=0; WEBS=1; BI=1; V=1",
                coverage="0x00A60000-0x00A7FFFF (128 Kbytes window: A[0:14] compared, A[15:16] masked by OR2 AM[0:16]=0x1FFFC)",
                evidence="constants at 0x54B398-0x54B3A0 (block 0x54B390, record 12864)", label="CONFIRMED",
                note="written in mode 1 and mode 2 of function 0x54B370"))
cfg.append(dict(bank="CS2", register="OR2", address="0x006FC114", value="0xFFFE0440",
                fields="AM=0x1FFFC (A[0:14] compared, A[15:16] masked); ATM=0; CSNT=0; ACS=10; EHTR=0; SCY=4; BSCY=0; TRLX=0",
                coverage="128 Kbytes window at 0x00A60000; GPCM timing fields ACS=10, SCY=4, BSCY=0",
                evidence="constants at 0x54B3A4-0x54B3AC (block 0x54B390, record 12864)", label="CONFIRMED",
                note="later ANDed with 0xFFDFFFFF in mode 2 (0x5852BC) -> AM[10] cleared"))
cfg.append(dict(bank="CS1", register="OR1", address="0x006FC10C", value="RMW (value not constant)",
                fields="clears bit 0x00200000 (AM[10] = address bit A10, value bit 21) at 0x5852CC-0x5852D4",
                coverage="if BR1 base is 0x00A40000 this makes bank 1 also match 0x00840000 (A10 ignored); BR1/OR1 base not in package",
                evidence="0x5852CC/0x5852D4 block 0x5852B0 rec 13396; mask 0xFFDFFFFF built at 0x5852BC", label="HYPOTHESIS",
                note="BR1/OR1 were not written anywhere in the package"))
cfg.append(dict(bank="CS2", register="OR2", address="0x006FC114", value="RMW (value not constant)",
                fields="clears bit 0x00200000 (AM[10] = address bit A10, value bit 21) at 0x5852D8-0x5852E0; in mode 2 (0x54B408-0x54B410) also clears AM[9:10] (mask keeps bits 11..31,0..8 = AND with 0xFF9FFFFF)",
                coverage="makes bank 2 also match 0x00860000-0x0087FFFF (A10 ignored)",
                evidence="0x5852D8/0x5852E0 block 0x5852B0/0x5852E0 rec 13396-13397", label="CONFIRMED",
                note="OR2 was set to 0xFFFE0440 earlier in the same code path"))
cfg.append(dict(bank="CS0", register="OR0", address="0x006FC104", value="RMW (bit 8 of OR0 = 0x00800000 = AM[8] = address bit A8, value bit 23)",
                fields="0x4C0280: OR0 |= 0x00800000 when r3=0x00A40000; 0x4C02C4: OR0 &= ~0x00800000 when r3=0x00840000; 0x4C02F4: OR0 |= 0x00800000",
                coverage="selects whether A23 is compared; helper 0x4C0314 returns 0x00A40000 when flag -0x7644(r13)=0, else 0x00840000",
                evidence="0x4C0294-0x4C0310 (blocks 0x4C0294/0x4C02C4/0x4C02F4/0x4C0314)", label="SUPPORTED",
                note="BR0 base and the other OR0 bits are not in the package; base of CS0 is OPEN"))
cfg.append(dict(bank="CS0..CS3", register="BR0/BR1/BR2/BR3", address="0x006FC100/108/110/118", value="RMW (bit 0x40 = BL set in all four)",
                fields="0x5B22F8-0x5B2334: BR0,BR1,BR2,BR3 |= 0x00000040 (BL: burst length up to 8 words)",
                coverage="does not change any base address; OR0 SCY field and bits 0x8/0x2 of SIUMCR are also changed at 0x5B2340-0x5B239C",
                evidence="0x5B22E4-0x5B23A0 (function 0x5B2234; r4 loaded from SDA -0x2CE8(r13), offsets 0x100-0x118)", label="SUPPORTED",
                note="four base registers are read-modify-written, so the hardware uses all four banks"))
cfg.append(dict(bank="CS0", register="BR0/OR0", address="0x006FC100/104", value="no full write in package",
                fields="base address (BA) and address mask of the region that holds 0x480000-0x5B5EA4 are not written anywhere in the package",
                coverage="0x480000-0x5B5EA4 (inside the flash-allocated window 0x400000-0x5FFFFF)",
                evidence="no instruction in the package writes BR0/OR0/BR1/OR1 with a base constant; only RMW bit changes listed above",
                label="OPEN", note="boot code that sets these bases is not in the package (see report)"))
cfg.append(dict(bank="boot", register="global CS0", address="n/a (reset configuration)", value="documented reset mode",
                fields="after reset CS0 is the global chip select and responds to every address, on both instruction and data accesses, until the first write to any ORx (manual 10.7)",
                coverage="can serve 0x480000 at reset without any BRx/ORx write; after the first ORx write a BRx/ORx range is required",
                evidence="MPC561RM Rev 1.2 Section 10.7, Table 10-5, Table 10-6; reset values in Table 10-9", label="SUPPORTED",
                note="package writes ORx at 0x54B3AC (OR2) and earlier/elsewhere; if those run, CS0 has a range programmed in missing boot code"))
P.write_tsv("chipselect_config.tsv", [
    "bank", "register", "address", "value", "fields", "coverage", "evidence", "label", "note"], cfg)

# alias / mode logic of function 0x54B370
mode_rows = [
    dict(item="memory test 0x00A40000", code="0x54B37C-0x54B38C: lis r3,0xA4; bl 0x541E1C; if result!=0",
         meaning="tests memory at 0x00A40000 (function 0x541E1C writes patterns 0xAAAA,0x5555,0x0000,0xFFFF,0xA55A and reads them back)", label="CONFIRMED"),
    dict(item="mode 1", code="0x54B390-0x54B3AC: BR2=0x00A60823; OR2=0xFFFE0440",
         meaning="memory present at 0x00A40000: configure CS2 128 KB at 0x00A60000 (mode byte SDA -0x6C(r13)=1)", label="CONFIRMED"),
    dict(item="memory test 0x00E40000", code="0x54B3B8-0x54B3C8: lis r3,0xE4; bl 0x541E1C",
         meaning="if 0x00A40000 fails, tests memory at 0x00E40000 (mode byte=2)", label="CONFIRMED"),
    dict(item="mode 2 copy", code="0x585284-0x5852B8 (called from 0x54B3F0 via 0x58525C)",
         meaning="copies 0x00840000-0x0087FFFF to 0x00A40000-0x00A7FFFF (256 Kbytes, word loop)", label="CONFIRMED"),
    dict(item="mode 2 remap", code="0x5852BC-0x5852EC and 0x54B400-0x54B41C",
         meaning="clears OR1/OR2 AM[10] (A21), sets OR0 AM[8] (A23); aliases the 0x0084xxxx window to the 0xA4xxxx/0xA6xxxx RAM banks", label="SUPPORTED"),
    dict(item="mode 2 flag write", code="0x54B420-0x54B428: lis r12,0x88; li r11,0; sth r11,-0x37c0(r12)",
         meaning="writes halfword 0 to 0x0087C840, an address inside the 0x840000-0x87C9E4 data block list (visible end of the 0x840000 window)", label="CONFIRMED"),
    dict(item="pointer switch", code="0x4C0314: returns 0x00A40000 if SDA -0x7644(r13)=0 else 0x00840000; 0x4C0280/0x4C02F4 set the flag and OR0 AM[8]",
         meaning="software chooses between the 0xA40000 and 0x840000 window names for the same data", label="SUPPORTED"),
]
P.write_tsv("mapping_mode_logic.tsv", ["item", "code", "meaning", "label"], mode_rows)

out = dict(
    memory_controller_register_accesses=len(uniq_rows),
    access_rows=uniq_rows,
    sources=dict(const_prop=sum(1 for r in uniq_rows if r["source"] == "const-prop"),
                 sda_indirect=sum(1 for r in uniq_rows if r["source"] == "sda-indirect")),
    registers_written=sorted(set(r["target_register"] for r in uniq_rows if r["kind"] == "write")),
    br2=dict(value=P.hexs(BR2), decode=b2),
    or2=dict(value=P.hexs(OR2), decode=o2),
    chipselect_config=cfg,
    mapping_mode_logic=mode_rows,
    cs2_coverage="0x00A60000-0x00A7FFFF",
    region_480000_coverage="OPEN: no BRx/ORx base write for 0x480000-0x5B5EA4 in the package; global CS0 covers all addresses at reset until the first ORx write",
)
P.dump("chipselect.json", out)
print("MC access rows:", len(uniq_rows), "sources:", out["sources"])
print("registers written:", out["registers_written"])
print("BR2 decode:", b2)
print("OR2 decode:", o2)
