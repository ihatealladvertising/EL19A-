#!/usr/bin/env python3
"""Phase 4: reset entry, exception relocation table and startup sequence.

Reads only. Writes reset_table.tsv, startup_sequence.tsv and raw/startup.json.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p4_lib as P

rom = P.load_rom()
bl = P.blocks(rom)
md = P.make_md()
img = P.Image(bl)

# Table 4-1 (MPC561/MPC563 Reference Manual Rev 1.2, Section 4.3.1),
# exception relocation page offsets.
EXC_OFFSETS = {
    0x000: ("reserved (0xFFF0 0000)", "Table 4-1"),
    0x008: ("System Reset / NMI (0xFFF0 0100)", "Table 4-1"),
    0x010: ("Machine Check (0xFFF0 0200)", "Table 4-1"),
    0x018: ("Reserved (0xFFF0 0300)", "Table 4-1"),
    0x020: ("Reserved (0xFFF0 0400)", "Table 4-1"),
    0x028: ("External Interrupt (0xFFF0 0500)", "Table 4-1"),
    0x030: ("Alignment (0xFFF0 0600)", "Table 4-1"),
    0x038: ("Program (0xFFF0 0700)", "Table 4-1"),
    0x040: ("Floating-Point Unavailable (0xFFF0 0800)", "Table 4-1"),
    0x048: ("Decrementer (0xFFF0 0900)", "Table 4-1"),
    0x050: ("Reserved (0xFFF0 0A00)", "Table 4-1"),
    0x058: ("Reserved (0xFFF0 0B00)", "Table 4-1"),
    0x060: ("System Call (0xFFF0 0C00)", "Table 4-1"),
    0x068: ("Trace (0xFFF0 0D00)", "Table 4-1"),
    0x070: ("Floating-Point Assist (0xFFF0 0E00)", "Table 4-1"),
    0x078: ("Reserved (0xFFF0 0F00)", "Table 4-1"),
    0x080: ("Implementation-Dependent Software Emulation (0xFFF0 1000)", "Table 4-1"),
    0x088: ("Reserved (0xFFF0 1100)", "Table 4-1"),
    0x090: ("Reserved (0xFFF0 1200)", "Table 4-1"),
    0x098: ("Instruction Storage Protection Error (0xFFF0 1300)", "Table 4-1"),
    0x0A0: ("Data Storage Protection Error (0xFFF0 1400)", "Table 4-1"),
    0x0B8: ("System Reset with compression enabled (MPC562/MPC564 only)", "Table 4-1"),
    0x0E0: ("Data Breakpoint (0xFFF0 1C00)", "Table 4-1"),
    0x0E8: ("Instruction Breakpoint (0xFFF0 1D00)", "Table 4-1"),
    0x0F0: ("Maskable External Breakpoint (0xFFF0 1E00)", "Table 4-1"),
    0x0F8: ("Non-Maskable External Breakpoint (0xFFF0 1F00)", "Table 4-1"),
}

BASE = 0x480000
rows = []
for k in range(32):
    off = 8 * k
    a = BASE + off
    data = img.read(a, 8)
    if data is None:
        raise SystemExit("table slot not covered: 0x%06X" % a)
    w0 = int.from_bytes(data[0:4], "big")
    w1 = int.from_bytes(data[4:8], "big")
    op = w0 >> 26
    li = w0 & 0x03FFFFFC
    if li & 0x02000000:
        li -= 0x04000000
    aa = (w0 >> 1) & 1
    lk = w0 & 1
    tgt = (li if aa else a + li) & 0xFFFFFFFF
    kind = "self" if tgt == a else "target"
    tb = img.block_containing(tgt) if kind == "target" else None
    name, src = EXC_OFFSETS.get(off, ("reserved / not listed in Table 4-1", "Table 4-1"))
    if off == 0x0A8 or off in (0x0B0, 0x0C0, 0x0C8, 0x0D0, 0x0D8):
        name = "reserved / unused slot"
    texts = img.disasm_at(md, tgt, 1) if kind == "target" else []
    first = (texts[0].mnemonic + " " + texts[0].op_str).strip() if texts else ""
    rows.append(dict(slot=k, offset="0x%03X" % off, address=P.hexs(a, 6), exc_vector=name,
                     word0=P.hexs(w0), word1=P.hexs(w1), op=op, aa=aa, kind=kind,
                     target=P.hexs(tgt, 6) if kind == "target" else "",
                     target_record=tb["i"] if tb else "",
                     target_valid_source=str(P.valid_source(tb)) if tb else "",
                     target_first_instr=first, source=src, word1_note=("nop" if w1 == 0x60000000 else "other")))

P.write_tsv("reset_table.tsv", [
    "slot", "offset", "address", "exc_vector", "word0", "word1", "op", "aa", "kind", "target",
    "target_record", "target_valid_source", "target_first_instr", "word1_note", "source"], rows)

# startup sequence: exact instruction trace at 0x585468
ENTRY = 0x585468
seq_ins = img.disasm_at(md, ENTRY, 24)
CALL_NOTES = {
    0x54AEB4: "reads SIPEND (0x6FC010) bit 31; calls 0x5854EC if set",
    0x4A5734: "calls 0x5854DC (SDA -0x75F8 = 0x7FFFFFFF) and 0x5854B8 (SDA pointers 0x7FD830, 0x7FFB00); reads SIPEND",
    0x54A20C: "sets MSR[IP]=1; writes EIBADR (SPR 529)=0x480100; sets BBCMCR[ETRE]=1, OERC=10, EIR=0; clears SIUMCR[EICEN]",
    0x4A5770: "reads IMMR (SPR 638); programs PLPRCR (0x6FC284) in one branch; calls 0x5B0EA8",
    0x54A2A0: "jumps to 0x54AEE8: scans a table at 0x4C910C and checks TPU3 registers",
    0x4A5800: "jumps to 0x4A97C8",
    0x54A160: "copies 120 bytes from 0x4CCABB to CALRAM 0x7F8B40-0x7F8BB7",
    0x4A5804: "calls 0x4A97C8 then jumps to 0x4A97CC",
    0x54A19C: "init chain; indirect call via [0x3FFC58] with r3=0xF, r4=6; PDMCR (0x6FC03C) |= 0x027A",
    0x4A5824: "jumps to 0x4B834C with r3=0x14, r4=0xCCD",
    0x5422E8: "calls 0x542D20(0x520), 0x5430C4/0x543004(0x4E0/0x500/0x520), 0x5B2668",
}
seq_rows = []
order = 0
for ins in seq_ins:
    if ins.mnemonic == "bl":
        order += 1
        t = ins.operands[-1].imm & 0xFFFFFFFF
        seq_rows.append(dict(order=order, addr=P.hexs(ins.address, 6), instr="bl " + P.hexs(t, 6),
                             target=P.hexs(t, 6), note=CALL_NOTES.get(t, "call")))
    elif ins.address == 0x5854B4:
        seq_rows.append(dict(order=order + 1, addr=P.hexs(ins.address, 6),
                             instr=ins.mnemonic + " " + ins.op_str, target=P.hexs(0x5854B4, 6),
                             note="self loop (end of startup routine)"))
P.write_tsv("startup_sequence.tsv", ["order", "addr", "instr", "target", "note"], seq_rows)

# entry register setup: the first instructions at 0x585468
lines = ["%06X  %s %s" % (i.address, i.mnemonic, i.op_str) for i in seq_ins[:8]]
head = seq_ins[:8]
init = dict(
    r1=0x7F8800, r13=0x7FFFF0, r2=0x8484C4,
)
assert any(i.address == 0x585470 and i.mnemonic == "ori" and "0x8800" in i.op_str for i in head)
assert any(i.address == 0x585478 and i.mnemonic == "ori" and "0xfff0" in i.op_str for i in head)
assert any(i.address == 0x585480 and i.mnemonic == "ori" and "0x84c4" in i.op_str for i in head)

# checks on the table
slot1 = [r for r in rows if r["slot"] == 1][0]
assert slot1["kind"] == "target" and slot1["target"] == "0x585468"
assert rows[0]["kind"] == "self"
n_target = sum(1 for r in rows if r["kind"] == "target")
n_self = sum(1 for r in rows if r["kind"] == "self")

out = dict(
    note="reset/exception table decoded from the r9 image; gap bytes are never used",
    table_base="0x480000",
    table_base_derivation="IMMR[ISB]=001 -> ISB offset 0x400000; BBCMCR[OERC]=10 -> +0x80000 => 0x480000 (Table 4-2)",
    table_bytes=256,
    slots=32,
    slots_with_target=n_target,
    slots_self_loop=n_self,
    system_reset_slot=dict(slot=1, address="0x480008", target="0x585468", entry_hex="0x585468"),
    reset_entry_hex="0x585468",
    reset_entry_path="0xFFF00100 (MSR[IP]=1) -> ETR +0x008 -> 0x480008 (ba 0x585468)",
    startup_first_instructions=lines,
    startup_register_setup={k: P.hexs(v) for k, v in init.items()},
    startup_r1_region="CALRAM 0x7F8000-0x7FFFFF (32 KB): r1 = base + 0x800; stack grows down",
    startup_r13_region="CALRAM top: r13 = 0x7FFFF0 (small data area pointer); SDA offsets are negative",
    startup_r2_region="0x8484C4 inside the external segment 0x840000-0x87C9E4 (read-only data pointer, r2)",
    startup_sequence=seq_rows,
    table_rows=rows,
)
P.dump("startup.json", out)
print("startup slots:", len(rows), "targets:", n_target, "self:", n_self)
print("reset entry:", out["reset_entry_path"], "->", out["reset_entry_hex"])
print("init regs:", out["startup_register_setup"])
print("startup calls:", [(r["target"], r["note"][:36]) for r in seq_rows])
