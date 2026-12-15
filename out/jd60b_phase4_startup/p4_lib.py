#!/usr/bin/env python3
"""Shared read-only helpers for JD60B Phase 4 (startup and external memory).

Reads the input, Phase 2 r9 blocks and the Phase 3 results. Never writes to the
input, Phase 0, Phase 1, Phase 2 or Phase 3 outputs.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
P3 = HERE.parent / "jd60b_phase3_memmap"
P2 = HERE.parent / "jd60b_phase2_revised"
sys.path.insert(0, str(P3))
import p3_lib as P3L  # noqa: E402

OUT = HERE
RAW = OUT / "raw"
ROM_PATH = P3L.ROM

from capstone import CS_ARCH_PPC, CS_MODE_32, CS_MODE_BIG_ENDIAN, Cs  # noqa: E402
from capstone.ppc import PPC_OP_IMM, PPC_OP_MEM, PPC_OP_REG  # noqa: E402

INT_BASE = 0x00400000
INTERNAL_SIZE = 0x00400000
USIU = (0x2FC000, 0x2FC7FF)
MC_REGS = {
    0x2FC100: "BR0", 0x2FC104: "OR0", 0x2FC108: "BR1", 0x2FC10C: "OR1",
    0x2FC110: "BR2", 0x2FC114: "OR2", 0x2FC118: "BR3", 0x2FC11C: "OR3",
    0x2FC140: "DMBR", 0x2FC144: "DMOR",
}
USIU_REGS = {
    0x2FC000: "SIUMCR", 0x2FC004: "SIU_ID", 0x2FC008: "SYPCR", 0x2FC00C: "SIVEC?",
}


def load_rom():
    return P3L.load_rom()


def blocks(rom):
    """Blocks of the r9 image, one per record, with traceability fields."""
    return P3L.blocks(rom)


def code_like(body):
    return P3L.code_like(body)


def zone(record):
    return P3L.zone(record)


def valid_source(b):
    return (b["A"] % 4 == 0) and code_like(b["body"]) and zone(b["i"]) == "code_zone"


def refs_from_stream():
    stream = (P2 / "reconstructed" / "r6_no_addr_no_tail48.bin").read_bytes()
    return P3L.refs_from_stream(stream)


def make_md():
    md = Cs(CS_ARCH_PPC, CS_MODE_BIG_ENDIAN | CS_MODE_32)
    md.detail = True
    return md


def disasm_block(md, b):
    return list(md.disasm(b["body"], b["A"]))


def regname(ins, op):
    return ins.reg_name(op.reg)


def mem_ea(ins):
    """Return (base_reg_name, disp) for a memory operand, else None."""
    for op in ins.operands:
        if op.type == PPC_OP_MEM:
            return ins.reg_name(op.mem.base), op.mem.disp
    return None


def dump(name, obj):
    RAW.mkdir(parents=True, exist_ok=True)
    (RAW / name).write_text(json.dumps(obj, indent=1) + "\n", encoding="utf-8")


def hexs(a, w=8):
    return "0x%0*X" % (w, a & 0xFFFFFFFF)


def write_tsv(name, cols, rows):
    with (OUT / name).open("w", encoding="utf-8", newline="\n") as f:
        f.write("\t".join(cols) + "\n")
        for r in rows:
            f.write("\t".join(str(r.get(c, "")) for c in cols) + "\n")


class Image:
    """Covered bytes of the r9 image only. Gap bytes are absent (not zero-filled)."""

    def __init__(self, bl):
        self.bl = sorted(bl, key=lambda b: b["A"])
        self.cov = {}          # address -> byte
        self.block_at = {}     # address -> block
        for b in self.bl:
            for k in range(b["L"]):
                self.cov[b["A"] + k] = b["body"][k]
            for k in range(b["L"]):
                self.block_at[b["A"] + k] = b
        self.starts = [b["A"] for b in self.bl]

    def covered(self, a):
        return a in self.cov

    def read(self, a, n):
        """Read n bytes if all bytes are covered, else None."""
        out = bytearray()
        for i in range(n):
            x = self.cov.get(a + i)
            if x is None:
                return None
            out.append(x)
        return bytes(out)

    def block_containing(self, a):
        return self.block_at.get(a)

    def disasm_at(self, md, a, n=16):
        """Disassemble at most n instructions starting at exact address a."""
        data = bytearray()
        for i in range(n * 4):
            x = self.cov.get(a + i)
            if x is None:
                break
            data.append(x)
        out = []
        if len(data) < 4:
            return out
        for ins in md.disasm(bytes(data), a):
            out.append(ins)
            if len(out) >= n:
                break
        return out


def branch_targets(bl, valid_only=False):
    """Direct branches from block words (same rule as Phase 3)."""
    out = []
    for br in P3L.branches_from_blocks(bl):
        b = br["block"]
        if valid_only and not valid_source(b):
            continue
        out.append(dict(target=br["target"], here=br["here"], op=br["op"],
                        word=br["word"], block=b))
    return out
