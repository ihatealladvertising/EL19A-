#!/usr/bin/env python3
"""Automated SH-2 CFG query/gate/consumer, direct-reader, and peripheral sweep for EL19A.

Read-only evidence generator (RECORD_ONLY). Does not modify ROMs, LSTs, V22 XMLs,
or baseline scanner outputs. Reuses the canonical Stage-1 CFG helper call anchors
(`1,074` events) and optionally the Stage-2 direct ROM reader (`sh705x_direct.py`)
to expand query provenance, branch gates, post-call result sinks, direct-read
scalars/tables, and SH7058 peripheral MMIO contracts across EL19A.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter, defaultdict, deque
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lib.romtool.processors.sh705x import (  # noqa: E402
    build_bounded_cfg,
    is_bsr,
    is_indirect_jmp,
    is_indirect_jsr,
    resolve_pc_relative_pool,
    s8,
    s12,
    u16,
    u32,
)
from lib.romtool.processors.sh705x_cfg import _function_start  # noqa: E402
from lib.romtool.processors.sh705x_direct import discover_direct_rom_reads  # noqa: E402
from lib.romtool.profiles.nissan_sh705x import discover_helpers, infer_layout  # noqa: E402
from tools import sh7058_cross_rom_scanner as scanner  # noqa: E402


PINNED_EL19A_SHA256 = "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"
PINNED_V22_SHA256 = "82a279cafe45fe5313ae3c14b7bdf275e36f34debb62a1d1d36de4b241f9b553"
RAM_EXPRESSION_RE = re.compile(r"FFFF[0-9A-F]{4}")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def extract_ram_tokens(expr: Optional[str]) -> List[str]:
    if not expr:
        return []
    seen: List[str] = []
    for tok in RAM_EXPRESSION_RE.findall(expr.upper()):
        if tok not in seen:
            seen.append(tok)
    return seen


def classify_sh7058_peripheral(ea: int) -> str:
    """Classify an SH7058 high-memory MMIO address (0xFFFFE000..0xFFFFFFFF)."""
    if 0xFFFFEC00 <= ea <= 0xFFFFECFF:
        return "DMAC"
    if 0xFFFFED00 <= ea <= 0xFFFFEDFF:
        return "INTC"
    if 0xFFFFF000 <= ea <= 0xFFFFF1FF:
        return "SCI"
    if 0xFFFFF400 <= ea <= 0xFFFFF6FF:
        return "ATU_II_TIMER"
    if 0xFFFFF700 <= ea <= 0xFFFFF7FF:
        return "PORT_PFC_IO"
    if 0xFFFFF800 <= ea <= 0xFFFFF87F:
        return "ADC"
    if 0xFFFFE800 <= ea <= 0xFFFFEBFF:
        return "HCAN_OR_PERIPH"
    if 0xFFFFE000 <= ea <= 0xFFFFFFFF:
        return "SH7058_ONCHIP_REG"
    return "RAM"


def _branch_target(pc: int, word: int) -> int:
    if (word >> 12) in (0xA, 0xB):
        return pc + 4 + s12(word & 0x0FFF) * 2
    return pc + 4 + s8(word & 0xFF) * 2


def _fmt_ea(ea: int, width_bytes: int, signed: bool = False) -> str:
    prefix = {1: ("S8" if signed else "U8"), 2: ("S16" if signed else "U16"), 4: "U32"}.get(width_bytes, "MEM")
    return f"{prefix}[{ea:08X}]"


def _simplify_add(base_val: Optional[int], base_prov: str, delta: int) -> Tuple[Optional[int], str]:
    if base_val is not None:
        new_val = (base_val + delta) & 0xFFFFFFFF
        if 0xFFFF0000 <= new_val <= 0xFFFFFFFF or base_prov.startswith("0x"):
            return new_val, f"0x{new_val:08X}"
        return new_val, f"0x{new_val:05X}"
    if delta == 0:
        return None, base_prov
    sign = "+" if delta >= 0 else "-"
    return None, f"({base_prov}{sign}0x{abs(delta):X})"


def _step_symbolic_insn(
    rom: bytes,
    pc: int,
    word: int,
    regs: Tuple[Optional[int], ...],
    prov: Tuple[str, ...],
    sp_delta: int,
    stack: Tuple[Tuple[int, Optional[int], str], ...],
    last_t: Optional[str],
    rom_size: int,
) -> Tuple[
    Tuple[Optional[int], ...],
    Tuple[str, ...],
    int,
    Tuple[Tuple[int, Optional[int], str], ...],
    Optional[str],
    List[dict],
]:
    """Execute one non-control-flow SH-2 instruction over numeric+symbolic state."""
    r = list(regs)
    p = list(prov)
    stk = {off: (val, pr) for off, val, pr in stack}
    mem_events: List[dict] = []

    n = (word >> 8) & 0x0F
    m = (word >> 4) & 0x0F
    top = word >> 12

    def read_mem(ea: Optional[int], base_p: str, width: int, disp: int = 0, idx_p: str = "") -> Tuple[Optional[int], str]:
        if ea is not None and 0xFFFF0000 <= ea <= 0xFFFFFFFF:
            mem_events.append({"pc": pc, "access": "read", "ea": ea, "width": width})
            return None, _fmt_ea(ea, width)
        if ea is not None and 0 <= ea + width <= rom_size and ea < 0x20000:
            if width == 1:
                val = rom[ea]
            elif width == 2:
                val = u16(rom, ea)
            else:
                val = u32(rom, ea)
            return val, f"ROM_{_fmt_ea(ea, width)}"
        if idx_p:
            return None, f"U{width*8}[{base_p}+{idx_p}]"
        if disp:
            return None, f"U{width*8}[{base_p}+0x{disp:X}]"
        return None, f"U{width*8}[{base_p}]"

    def write_mem(ea: Optional[int], base_p: str, width: int, val_p: str, disp: int = 0, idx_p: str = "") -> None:
        if ea is not None and 0xFFFF0000 <= ea <= 0xFFFFFFFF:
            mem_events.append({"pc": pc, "access": "write", "ea": ea, "width": width, "val_prov": val_p})
        elif "GBR" in base_p:
            target = f"{base_p}+0x{disp:X}" if disp else base_p
            mem_events.append({"pc": pc, "access": "write_gbr", "ea": None, "target": target, "width": width, "val_prov": val_p})
        elif idx_p or disp:
            target = f"{base_p}+{idx_p or hex(disp)}"
            mem_events.append({"pc": pc, "access": "write_sym", "ea": None, "target": target, "width": width, "val_prov": val_p})

    if top == 0xD:  # MOV.L @(disp,PC),Rn
        val = resolve_pc_relative_pool(rom, pc, word)
        r[n] = val
        p[n] = f"0x{val:08X}" if val is not None else "pool_oob"
    elif top == 0x9:  # MOV.W @(disp,PC),Rn
        val = resolve_pc_relative_pool(rom, pc, word)
        r[n] = val
        p[n] = f"0x{val:08X}" if val is not None else "pool_oob"
    elif top == 0xE:  # MOV #imm,Rn
        val = s8(word & 0xFF) & 0xFFFFFFFF
        r[n] = val
        p[n] = f"#{s8(word & 0xFF)}"
    elif (word & 0xF00F) == 0x6003:  # MOV Rm,Rn
        r[n] = r[m]
        p[n] = p[m]
    elif (word & 0xF00F) == 0x600C:  # EXTU.B Rm,Rn
        r[n] = None if r[m] is None else (r[m] & 0xFF)
        p[n] = p[m] if (p[m].startswith(("U8[", "S8[")) or "RET(" in p[m]) else f"extu.b({p[m]})"
    elif (word & 0xF00F) == 0x600D:  # EXTU.W Rm,Rn
        r[n] = None if r[m] is None else (r[m] & 0xFFFF)
        p[n] = p[m] if (p[m].startswith(("U16[", "S16[")) or "RET(" in p[m]) else f"extu.w({p[m]})"
    elif (word & 0xF00F) == 0x600E:  # EXTS.B Rm,Rn
        v = None if r[m] is None else (r[m] & 0xFF)
        r[n] = None if v is None else ((v - 0x100 if v & 0x80 else v) & 0xFFFFFFFF)
        p[n] = p[m] if "RET(" in p[m] else f"exts.b({p[m]})"
    elif (word & 0xF00F) == 0x600F:  # EXTS.W Rm,Rn
        v = None if r[m] is None else (r[m] & 0xFFFF)
        r[n] = None if v is None else ((v - 0x10000 if v & 0x8000 else v) & 0xFFFFFFFF)
        p[n] = p[m] if "RET(" in p[m] else f"exts.w({p[m]})"
    elif top == 0x7:  # ADD #imm,Rn
        imm = s8(word & 0xFF)
        if n == 15:
            sp_delta += imm
        r[n], p[n] = _simplify_add(r[n], p[n], imm)
    elif top == 0x3 and (word & 0xF) == 0xC:  # ADD Rm,Rn
        if r[n] is not None and r[m] is not None:
            delta = r[m] - 0x100000000 if r[m] >= 0x80000000 else r[m]
            r[n], p[n] = _simplify_add(r[n], p[n], delta)
        elif r[m] is not None:
            r[n], p[n] = _simplify_add(None, p[n], r[m])
        elif r[n] is not None:
            r[n], p[n] = _simplify_add(None, p[m], r[n])
        else:
            r[n] = None
            p[n] = f"({p[n]}+{p[m]})"
    elif top == 0x3 and (word & 0xF) == 0x8:  # SUB Rm,Rn
        if r[n] is not None and r[m] is not None:
            val = (r[n] - r[m]) & 0xFFFFFFFF
            r[n] = val
            p[n] = f"0x{val:08X}"
        else:
            r[n] = None
            p[n] = f"({p[n]}-{p[m]})"
    elif (word & 0xF0FF) in (0x4000, 0x4001, 0x4008, 0x4009, 0x4018, 0x4019, 0x4028, 0x4029):
        # SHLL/SHLR/SHLL2/8/16 / SHLR2/8/16
        shift_map = {
            0x4000: ("<<", 1), 0x4008: ("<<", 2), 0x4018: ("<<", 8), 0x4028: ("<<", 16),
            0x4001: (">>", 1), 0x4009: (">>", 2), 0x4019: (">>", 8), 0x4029: (">>", 16),
        }
        op, sh = shift_map[word & 0xF0FF]
        if r[n] is not None:
            r[n] = ((r[n] << sh) if op == "<<" else (r[n] >> sh)) & 0xFFFFFFFF
            p[n] = f"0x{r[n]:X}"
        else:
            p[n] = f"({p[n]}{op}{sh})"
    elif (word & 0xF00F) in (0x6000, 0x6001, 0x6002):  # MOV.B/W/L @Rm,Rn
        width = {0: 1, 1: 2, 2: 4}[word & 0xF]
        if m == 15 and sp_delta in stk:
            r[n], p[n] = stk[sp_delta]
        else:
            r[n], p[n] = read_mem(r[m], p[m], width)
    elif (word & 0xF00F) in (0x6004, 0x6005, 0x6006):  # MOV.B/W/L @Rm+,Rn
        width = {4: 1, 5: 2, 6: 4}[word & 0xF]
        if m == 15:
            r[n], p[n] = stk.get(sp_delta, (None, f"stack[{sp_delta}]"))
            sp_delta += width
        else:
            r[n], p[n] = read_mem(r[m], p[m], width)
            if r[m] is not None:
                r[m] = (r[m] + width) & 0xFFFFFFFF
                p[m] = f"0x{r[m]:08X}"
    elif (word & 0xFF00) in (0x8400, 0x8500):  # MOV.B/W @(disp,Rm),R0
        width = 1 if (word & 0xFF00) == 0x8400 else 2
        disp = (word & 0xF) * width
        if m == 15:
            slot = sp_delta + disp
            r[0], p[0] = stk.get(slot, (None, f"stack[{slot}]"))
        else:
            ea = (r[m] + disp) & 0xFFFFFFFF if r[m] is not None else None
            r[0], p[0] = read_mem(ea, p[m], width, disp=disp)
    elif top == 0x5:  # MOV.L @(disp*4,Rm),Rn
        disp = (word & 0xF) * 4
        if m == 15:
            slot = sp_delta + disp
            r[n], p[n] = stk.get(slot, (None, f"stack[{slot}]"))
        else:
            ea = (r[m] + disp) & 0xFFFFFFFF if r[m] is not None else None
            r[n], p[n] = read_mem(ea, p[m], 4, disp=disp)
    elif (word & 0xF00F) in (0x000C, 0x000D, 0x000E):  # MOV.B/W/L @(R0,Rm),Rn
        width = {0xC: 1, 0xD: 2, 0xE: 4}[word & 0xF]
        ea = (r[0] + r[m]) & 0xFFFFFFFF if (r[0] is not None and r[m] is not None) else None
        r[n], p[n] = read_mem(ea, p[m], width, idx_p=p[0])
    elif (word & 0xFF00) in (0xC400, 0xC500, 0xC600):  # MOV.B/W/L @(disp,GBR),R0
        width = {0xC400: 1, 0xC500: 2, 0xC600: 4}[word & 0xFF00]
        disp = (word & 0xFF) * width
        ea = (r[16] + disp) & 0xFFFFFFFF if r[16] is not None else None
        r[0], p[0] = read_mem(ea, p[16], width, disp=disp)
    elif (word & 0xF0FF) == 0x0012:  # STC GBR,Rn
        r[n], p[n] = r[16], p[16]
    elif (word & 0xF0FF) == 0x401E:  # LDC Rn,GBR
        r[16], p[16] = r[n], p[n]
    elif (word & 0xF00F) in (0x2000, 0x2001, 0x2002):  # MOV.B/W/L Rm,@Rn
        width = {0: 1, 1: 2, 2: 4}[word & 0xF]
        if n == 15:
            stk[sp_delta] = (r[m], p[m])
        else:
            write_mem(r[n], p[n], width, p[m])
    elif (word & 0xF00F) in (0x2004, 0x2005, 0x2006):  # MOV.B/W/L Rm,@-Rn
        width = {4: 1, 5: 2, 6: 4}[word & 0xF]
        if n == 15:
            sp_delta -= width
            stk[sp_delta] = (r[m], p[m])
        else:
            if r[n] is not None:
                r[n] = (r[n] - width) & 0xFFFFFFFF
                p[n] = f"0x{r[n]:08X}"
            write_mem(r[n], p[n], width, p[m])
    elif (word & 0xFF00) in (0x8000, 0x8100):  # MOV.B/W R0,@(disp,Rn) (Rn is in bits 7..4 = m)
        width = 1 if (word & 0xFF00) == 0x8000 else 2
        disp = (word & 0xF) * width
        if m == 15:
            stk[sp_delta + disp] = (r[0], p[0])
        else:
            ea = (r[m] + disp) & 0xFFFFFFFF if r[m] is not None else None
            write_mem(ea, p[m], width, p[0], disp=disp)
    elif top == 0x1:  # MOV.L Rm,@(disp*4,Rn)
        disp = (word & 0xF) * 4
        if n == 15:
            stk[sp_delta + disp] = (r[m], p[m])
        else:
            ea = (r[n] + disp) & 0xFFFFFFFF if r[n] is not None else None
            write_mem(ea, p[n], 4, p[m], disp=disp)
    elif (word & 0xF00F) in (0x0004, 0x0005, 0x0006):  # MOV.B/W/L Rm,@(R0,Rn)
        width = {4: 1, 5: 2, 6: 4}[word & 0xF]
        ea = (r[0] + r[n]) & 0xFFFFFFFF if (r[0] is not None and r[n] is not None) else None
        write_mem(ea, p[n], width, p[m], idx_p=p[0])
    elif (word & 0xFF00) in (0xC000, 0xC100, 0xC200):  # MOV.B/W/L R0,@(disp,GBR)
        width = {0xC000: 1, 0xC100: 2, 0xC200: 4}[word & 0xFF00]
        disp = (word & 0xFF) * width
        ea = (r[16] + disp) & 0xFFFFFFFF if r[16] is not None else None
        write_mem(ea, p[16], width, p[0], disp=disp)
    elif (word & 0xFF00) == 0xC800:  # TST #imm,R0
        last_t = f"({p[0]} & 0x{word & 0xFF:02X}) == 0"
    elif (word & 0xF00F) == 0x2008:  # TST Rm,Rn
        last_t = f"({p[n]} & {p[m]}) == 0"
    elif (word & 0xFF00) == 0x8800:  # CMP/EQ #imm,R0
        last_t = f"{p[0]} == {s8(word & 0xFF)}"
    elif top == 0x3 and (word & 0xF) in (0x0, 0x2, 0x3, 0x6, 0x7):
        cmp_op = {0: "==", 2: ">=u", 3: ">=s", 6: ">u", 7: ">s"}[word & 0xF]
        last_t = f"{p[n]} {cmp_op} {p[m]}"
    elif (word & 0xF0FF) in (0x4011, 0x4015):  # CMP/PZ, CMP/PL
        last_t = f"{p[n]} >= 0" if (word & 0xF0FF) == 0x4011 else f"{p[n]} > 0"
    elif (word & 0xF0FF) in (0x402B, 0x400B) or top in (0xA, 0xB) or (word & 0xFF00) in (0x8900, 0x8B00, 0x8D00, 0x8F00):
        pass
    elif (word & 0xF00F) == 0x300D:  # DMULS/other or unknown write to Rn
        pass

    stk_tuple = tuple(sorted((k, v[0], v[1]) for k, v in stk.items()))
    return tuple(r), tuple(p), sp_delta, stk_tuple, last_t, mem_events


def _extract_stack_arg5(sp_delta: int, stack: Tuple[Tuple[int, Optional[int], str], ...]) -> str:
    """Resolve big-endian stack argument 5 written at @(0..3, R15) right before JSR."""
    stk_map = {off - sp_delta: (val, pr) for off, val, pr in stack}
    for off in (3, 2, 0, 1):
        if off in stk_map:
            val, pr = stk_map[off]
            if val is not None and pr == "unknown":
                return f"0x{val:X}"
            return pr
    return "UNRESOLVED"


def _trace_post_call_consumers(
    rom: bytes,
    resume_pc: int,
    regs_after_slot: Tuple[Optional[int], ...],
    prov_after_slot: Tuple[str, ...],
    sp_delta: int,
    stack: Tuple[Tuple[int, Optional[int], str], ...],
    call_pc: int,
    helper_addr: int,
    max_steps: int = 40,
) -> Tuple[List[str], List[str]]:
    """Follow linear/branch-local fallthrough after a helper call to record RET stores/callees."""
    r = list(regs_after_slot)
    p = list(prov_after_slot)
    ret_tag = f"RET(0x{helper_addr:05X}@0x{call_pc:05X})"
    for i in range(8):
        r[i] = None
        p[i] = "clobbered" if i != 0 else ret_tag
    stk = tuple(stack)
    last_t = None
    stores: List[str] = []
    consumers: List[str] = []
    pc = resume_pc
    rom_size = len(rom)

    for _ in range(max_steps):
        if pc < 0 or pc + 2 > rom_size:
            break
        w = u16(rom, pc)
        if w in (0x000B, 0x002B):  # RTS/RTE
            break
        top = w >> 12
        bhi = w & 0xFF00
        if bhi in (0x8900, 0x8B00):  # BT/BF
            if last_t and "RET(" in last_t:
                consumers.append(f"cond@0x{pc:05X}:{last_t}")
            pc += 2
            continue
        if bhi in (0x8D00, 0x8F00):  # BT/S, BF/S
            if last_t and "RET(" in last_t:
                consumers.append(f"cond@0x{pc:05X}:{last_t}")
            slot = u16(rom, pc + 2)
            r_t, p_t, sp_delta, stk, last_t, evs = _step_symbolic_insn(
                rom, pc + 2, slot, tuple(r), tuple(p), sp_delta, stk, last_t, rom_size
            )
            r, p = list(r_t), list(p_t)
            for ev in evs:
                if "RET(" in str(ev.get("val_prov", "")):
                    if ev["access"] == "write":
                        stores.append(f"0x{ev['ea']:08X}@{pc+2:05X}")
                    else:
                        stores.append(f"{ev.get('target')}@{pc+2:05X}")
            pc += 4
            continue
        if top == 0xA:  # BRA
            slot = u16(rom, pc + 2)
            r_t, p_t, sp_delta, stk, last_t, evs = _step_symbolic_insn(
                rom, pc + 2, slot, tuple(r), tuple(p), sp_delta, stk, last_t, rom_size
            )
            r, p = list(r_t), list(p_t)
            for ev in evs:
                if "RET(" in str(ev.get("val_prov", "")):
                    if ev["access"] == "write":
                        stores.append(f"0x{ev['ea']:08X}@{pc+2:05X}")
                    else:
                        stores.append(f"{ev.get('target')}@{pc+2:05X}")
            pc = _branch_target(pc, w)
            continue
        if top == 0xB:  # BSR
            target = pc + 4 + s12(w & 0x0FFF) * 2
            consumers.append(f"bsr:0x{target:05X}@0x{pc:05X}")
            break
        if is_indirect_jsr(w, (w >> 8) & 0x0F):
            treg = (w >> 8) & 0x0F
            tgt = r[treg]
            if tgt is not None:
                consumers.append(f"jsr:0x{tgt:05X}@0x{pc:05X}")
            else:
                consumers.append(f"jsr:R{treg}@0x{pc:05X}")
            break
        if is_indirect_jmp(w, (w >> 8) & 0x0F):
            break

        r_t, p_t, sp_delta, stk, last_t, evs = _step_symbolic_insn(
            rom, pc, w, tuple(r), tuple(p), sp_delta, stk, last_t, rom_size
        )
        r, p = list(r_t), list(p_t)
        for ev in evs:
            vp = str(ev.get("val_prov", ""))
            if "RET(" in vp:
                if ev["access"] == "write":
                    stores.append(f"0x{ev['ea']:08X}@{pc:05X}")
                else:
                    stores.append(f"{ev.get('target')}@{pc:05X}")
        pc += 2

    return stores, consumers


def trace_routine_context(
    rom: bytes,
    function_start: int,
    helpers: dict,
    scan_start: int = 0x20000,
    max_states: int = 25000,
    max_depth: int = 2048,
) -> Tuple[Dict[Tuple[int, int, Optional[int], Optional[int], Optional[int]], dict], List[dict]]:
    """Run symbolic+numeric path-sensitive SH-2 trace from `function_start`."""
    rom_size = len(rom)
    helper_set = set(helpers)
    init_regs = tuple([None] * 17)
    init_prov = tuple([f"arg_R{i}" if i in (4, 5, 6, 7) else ("GBR_init" if i == 16 else "unknown") for i in range(17)])
    queue = deque([(function_start, init_regs, init_prov, 0, tuple(), None, tuple(), 0)])
    visited = set()
    states = 0

    call_contexts: Dict[Tuple[int, int, Optional[int], Optional[int], Optional[int]], dict] = {}
    mmio_events: List[dict] = []

    while queue and states < max_states:
        pc, regs, prov, sp_delta, stack, last_t, branch_conds, depth = queue.popleft()
        if depth >= max_depth or pc < scan_start or pc + 4 > rom_size:
            continue
        vkey = (pc, regs, sp_delta)
        if vkey in visited:
            continue
        visited.add(vkey)
        states += 1

        w = u16(rom, pc)
        if w in (0x000B, 0x002B):  # RTS/RTE
            continue
        top = w >> 12
        bhi = w & 0xFF00

        if bhi in (0x8900, 0x8B00):  # BT/BF
            is_bf = (bhi == 0x8B00)
            t_lbl = f"0x{pc:05X}:T[{last_t}]" if last_t else f"0x{pc:05X}:T"
            f_lbl = f"0x{pc:05X}:F[{last_t}]" if last_t else f"0x{pc:05X}:F"
            taken_lbl = f_lbl if is_bf else t_lbl
            fall_lbl = t_lbl if is_bf else f_lbl
            queue.append((_branch_target(pc, w), regs, prov, sp_delta, stack, last_t, (branch_conds + (taken_lbl,))[-6:], depth + 2))
            queue.append((pc + 2, regs, prov, sp_delta, stack, last_t, (branch_conds + (fall_lbl,))[-6:], depth + 1))
            continue

        if bhi in (0x8D00, 0x8F00):  # BT/S, BF/S
            is_bf = (bhi == 0x8F00)
            slot = u16(rom, pc + 2)
            r2, p2, sp2, stk2, t2, evs = _step_symbolic_insn(rom, pc + 2, slot, regs, prov, sp_delta, stack, last_t, rom_size)
            for ev in evs:
                if ev.get("ea") and ev["ea"] >= 0xFFFFE000:
                    mmio_events.append({"function_start": function_start, **ev})
            t_lbl = f"0x{pc:05X}:T[{last_t}]" if last_t else f"0x{pc:05X}:T"
            f_lbl = f"0x{pc:05X}:F[{last_t}]" if last_t else f"0x{pc:05X}:F"
            taken_lbl = f_lbl if is_bf else t_lbl
            fall_lbl = t_lbl if is_bf else f_lbl
            queue.append((_branch_target(pc, w), r2, p2, sp2, stk2, t2, (branch_conds + (taken_lbl,))[-6:], depth + 2))
            queue.append((pc + 4, r2, p2, sp2, stk2, t2, (branch_conds + (fall_lbl,))[-6:], depth + 2))
            continue

        if top == 0xA:  # BRA
            slot = u16(rom, pc + 2)
            r2, p2, sp2, stk2, t2, evs = _step_symbolic_insn(rom, pc + 2, slot, regs, prov, sp_delta, stack, last_t, rom_size)
            for ev in evs:
                if ev.get("ea") and ev["ea"] >= 0xFFFFE000:
                    mmio_events.append({"function_start": function_start, **ev})
            queue.append((_branch_target(pc, w), r2, p2, sp2, stk2, t2, branch_conds, depth + 2))
            continue

        if top == 0xB or is_indirect_jsr(w, (w >> 8) & 0x0F):
            slot = u16(rom, pc + 2)
            target = (pc + 4 + s12(w & 0x0FFF) * 2) if top == 0xB else regs[(w >> 8) & 0x0F]
            r2, p2, sp2, stk2, t2, evs = _step_symbolic_insn(rom, pc + 2, slot, regs, prov, sp_delta, stack, last_t, rom_size)
            for ev in evs:
                if ev.get("ea") and ev["ea"] >= 0xFFFFE000:
                    mmio_events.append({"function_start": function_start, **ev})
            if target in helper_set:
                spec = helpers[target]
                key = (pc, target, r2[4], r2[5], r2[6])
                if spec.kind == "2D_IMPL":
                    q1, q2 = p2[5], ""
                elif spec.kind == "2D_AXIS":
                    q1, q2 = p2[6], ""
                elif spec.kind == "3D_IMPL":
                    q1, q2 = p2[5], p2[6]
                else:  # 3D_AXIS
                    q1 = p2[7]
                    q2 = _extract_stack_arg5(sp2, stk2)
                stores, consumers = _trace_post_call_consumers(
                    rom, pc + 4, r2, p2, sp2, stk2, pc, target
                )
                call_contexts.setdefault(key, {
                    "query1_expr": q1,
                    "query2_expr": q2,
                    "query1_ram": ";".join(extract_ram_tokens(q1)),
                    "query2_ram": ";".join(extract_ram_tokens(q2)),
                    "branch_gates": " | ".join(branch_conds),
                    "post_call_stores": ";".join(stores[:6]),
                    "post_call_consumers": ";".join(consumers[:4]),
                    "gbr_at_call": f"0x{r2[16]:08X}" if r2[16] is not None else p2[16],
                })
            # Continue after call with volatile R0..R7 invalidated (GBR/R8..R14 preserved!)
            r_next = list(r2)
            p_next = list(p2)
            for i in range(8):
                r_next[i] = None
                p_next[i] = f"ret_R{i}(0x{target:05X})" if target is not None else f"ret_R{i}"
            queue.append((pc + 4, tuple(r_next), tuple(p_next), sp2, stk2, None, branch_conds, depth + 2))
            continue

        if is_indirect_jmp(w, (w >> 8) & 0x0F):
            continue

        r2, p2, sp2, stk2, t2, evs = _step_symbolic_insn(rom, pc, w, regs, prov, sp_delta, stack, last_t, rom_size)
        for ev in evs:
            if ev.get("ea") and ev["ea"] >= 0xFFFFE000:
                mmio_events.append({"function_start": function_start, **ev})
        queue.append((pc + 2, r2, p2, sp2, stk2, t2, branch_conds, depth + 1))

    return call_contexts, mmio_events


def load_v22_tables(xml_path: Path) -> Tuple[Dict[int, dict], Dict[int, List[dict]]]:
    tree = ET.parse(xml_path)
    rom_el = tree.getroot().find(".//rom")
    tables: Dict[int, dict] = {}
    axes: Dict[int, List[dict]] = defaultdict(list)
    for t in rom_el.findall("table"):
        sa = t.attrib.get("storageaddress", "")
        if not sa:
            continue
        addr = int(sa, 16)
        tables[addr] = {
            "addr_hex": f"0x{addr:05X}",
            "name": t.attrib.get("name", ""),
            "category": t.attrib.get("category", ""),
            "type": t.attrib.get("type", ""),
            "storagetype": t.attrib.get("storagetype", ""),
            "sizex": t.attrib.get("sizex", ""),
            "sizey": t.attrib.get("sizey", ""),
        }
        for c in t.findall("table"):
            csa = c.attrib.get("storageaddress", "")
            if csa:
                axes[int(csa, 16)].append({
                    "parent_addr": f"0x{addr:05X}",
                    "axis_name": c.attrib.get("name", ""),
                })
    return tables, axes


def load_lst_function_labels(zip_path: Path) -> Dict[int, str]:
    """Extract sub_XXXXX -> function label comments from the pinned Stage-16 LST zip."""
    labels: Dict[int, str] = {}
    if not zip_path.exists():
        return labels
    sub_re = re.compile(r"([0-9A-F]{8})\s+.*\b(sub_[0-9A-F]+)\b", re.IGNORECASE)
    proc_re = re.compile(r"^([0-9A-F]{8})\s+.*?\b([A-Za-z0-9_]+)\s+proc\b")
    with zipfile.ZipFile(zip_path) as zf:
        members = [n for n in zf.namelist() if n.lower().endswith(".lst")]
        if not members:
            return labels
        text = zf.read(members[0]).decode("utf-8", errors="replace")
        for line in text.splitlines():
            m = proc_re.match(line)
            if m:
                labels[int(m.group(1), 16)] = m.group(2)
    return labels


def scan_rom_peripherals(rom: bytes, code_start: int = 0x20000) -> List[dict]:
    """Scan full ROM code region for literal-pool loads >= 0xFFFFE000 and subsequent accesses."""
    hits: Dict[int, dict] = {}
    rom_size = len(rom)
    for pc in range(code_start, rom_size - 2, 2):
        w = u16(rom, pc)
        if (w >> 12) not in (0xD, 0x9):
            continue
        val = resolve_pc_relative_pool(rom, pc, w)
        if val is None or not (0xFFFFE000 <= val <= 0xFFFFFFFF):
            continue
        reg = (w >> 8) & 0x0F
        # Inspect tiny local window (+2..+24 bytes) for displaced offset reads/writes via reg
        disps = set()
        for npc in range(pc + 2, min(rom_size - 2, pc + 26), 2):
            nw = u16(rom, npc)
            ntop = nw >> 12
            nm = (nw >> 4) & 0x0F
            nn = (nw >> 8) & 0x0F
            if (nw & 0xFF00) in (0x8400, 0x8500) and nm == reg:
                width = 1 if (nw & 0xFF00) == 0x8400 else 2
                disps.add((val + (nw & 0xF) * width, "read", width))
            elif (nw & 0xFF00) in (0x8000, 0x8100) and nn == reg:
                width = 1 if (nw & 0xFF00) == 0x8000 else 2
                disps.add((val + (nw & 0xF) * width, "write", width))
            elif (nw & 0xF00F) in (0x6000, 0x6001, 0x6002) and nm == reg:
                width = {0: 1, 1: 2, 2: 4}[nw & 0xF]
                disps.add((val, "read", width))
            elif (nw & 0xF00F) in (0x2000, 0x2001, 0x2002) and nn == reg:
                width = {0: 1, 1: 2, 2: 4}[nw & 0xF]
                disps.add((val, "write", width))
            elif ntop == 0x7 and nn == reg:
                pass
        if not disps:
            disps.add((val, "ptr_load", 0))
        for ea, acc, width in disps:
            if not (0xFFFFE000 <= ea <= 0xFFFFFFFF):
                continue
            entry = hits.setdefault(ea, {
                "ea": ea,
                "ea_hex": f"0x{ea:08X}",
                "subsystem": classify_sh7058_peripheral(ea),
                "access_kinds": set(),
                "widths": set(),
                "sample_pcs": [],
                "ref_count": 0,
            })
            entry["access_kinds"].add(acc)
            if width:
                entry["widths"].add(str(width))
            if len(entry["sample_pcs"]) < 6:
                entry["sample_pcs"].append(f"0x{pc:05X}")
            entry["ref_count"] += 1

    rows = []
    for ea in sorted(hits):
        h = hits[ea]
        rows.append({
            "record_type": "PERIPHERAL_MMIO",
            "address_hex": h["ea_hex"],
            "subsystem_or_category": h["subsystem"],
            "name_or_role": f"{h['subsystem']} ({','.join(sorted(h['access_kinds']))})",
            "v22_type": "",
            "discovery_method": "pc_rel_pool_and_local_disp",
            "ref_count": str(h["ref_count"]),
            "widths": ",".join(sorted(h["widths"])),
            "sample_pcs": ";".join(h["sample_pcs"]),
            "evidence_status": "TARGET_ROM_OBSERVED",
        })
    return rows


def reconcile_v22_direct_surfaces(
    rom: bytes,
    v22_tables: Dict[int, dict],
    cfg_table_addrs: set,
    code_start: int = 0x20000,
    direct_scan_result: Optional[dict] = None,
) -> List[dict]:
    """Reconcile V22 entries missed by helper-call CFG (40 1D scalars + 18 2D/3D direct tables)."""
    lit_pcs: Dict[int, List[int]] = defaultdict(list)
    for pc in range(code_start, len(rom) - 2, 2):
        w = u16(rom, pc)
        if (w >> 12) in (0xD, 0x9):
            val = resolve_pc_relative_pool(rom, pc, w)
            if val is not None and 0x04000 <= val < code_start:
                lit_pcs[val].append(pc)

    direct_cands_by_base: Dict[int, dict] = {}
    direct_ea_reads: Dict[int, List[int]] = defaultdict(list)
    if direct_scan_result:
        for cand in direct_scan_result.get("candidates", []):
            base = cand.get("object_base")
            if isinstance(base, int):
                direct_cands_by_base[base] = cand
        for obs in direct_scan_result.get("observations", []):
            # Resolved observations carry effective_ea/reader_pc at top level.
            # Unresolved observations carry only an event payload; do not turn
            # those unproven effective addresses into direct-read matches.
            if obs.get("discovery_class") == "DIRECT_ROM_READ_UNRESOLVED":
                continue
            if obs.get("pointer_provenance_status") != "ROM_POINTER_REGISTER_ORIGIN_PRESENT":
                continue
            if obs.get("target_read_instruction_observed") is not True:
                continue
            ea = obs.get("effective_ea")
            pc = obs.get("reader_pc")
            if isinstance(ea, int) and isinstance(pc, int):
                direct_ea_reads[ea].append(pc)

    rows = []
    for addr in sorted(v22_tables):
        meta = v22_tables[addr]
        is_1d = meta["type"] == "1D"
        is_nonconst_missing_2d3d = (
            meta["type"] in ("2D", "3D")
            and "Constant Surfaces" not in meta["category"]
            and addr not in cfg_table_addrs
        )
        if not (is_1d or is_nonconst_missing_2d3d):
            continue

        pcs = lit_pcs.get(addr, [])
        ea_pcs = direct_ea_reads.get(addr, [])
        cand = direct_cands_by_base.get(addr)
        methods = []
        if pcs:
            methods.append("exact_pc_rel_pool")
        if cand is not None:
            methods.append(cand.get("discovery_class", "DIRECT_CAND"))
        if ea_pcs:
            methods.append("direct_cfg_effective_ea")
        if not methods:
            # Check displaced neighbor (e.g. 0x095DA + disp for 0x095DC/DE/E4)
            for delta in range(2, 16, 2):
                if (addr - delta) in lit_pcs:
                    methods.append(f"displaced_from_0x{addr-delta:05X}+0x{delta:X}")
                    pcs = lit_pcs[addr - delta]
                    break

        sample_pcs = [f"0x{x:05X}" for x in (ea_pcs[:4] or pcs[:4])]
        rows.append({
            "record_type": "V22_NON_HELPER_SURFACE",
            "address_hex": f"0x{addr:05X}",
            "subsystem_or_category": meta["category"],
            "name_or_role": meta["name"],
            "v22_type": meta["type"],
            "discovery_method": ";".join(methods) if methods else "UNRESOLVED_IN_DIRECT_SCAN",
            "ref_count": str(len(ea_pcs) or len(pcs)),
            "widths": meta["storagetype"],
            "sample_pcs": ";".join(sample_pcs),
            "evidence_status": "DIRECT_READ_MATCHED" if methods else "UNRESOLVED",
        })
    return rows


def run_sweep(
    rom_path: Path,
    v22_path: Path,
    lst_zip_path: Path,
    stage4_matrix_path: Path,
    out_dir: Path,
    *,
    include_direct_reads: bool = False,
) -> dict:
    rom = rom_path.read_bytes()
    rom_sha = sha256_bytes(rom)
    v22_sha = sha256_file(v22_path)
    helpers = discover_helpers(rom)
    code_start, data_low, data_high = infer_layout(rom, helpers)
    cfg_calls = scanner.extract_calls(rom, helpers, flow_mode="cfg")
    v22_tables, v22_axes = load_v22_tables(v22_path)
    lst_labels = load_lst_function_labels(lst_zip_path)

    for c in cfg_calls:
        if c.get("cfg_function_start") is None:
            c["cfg_function_start"] = _function_start(rom, c["call_pc"], code_start, 0x1000)
    func_starts = sorted({c["cfg_function_start"] for c in cfg_calls if c.get("cfg_function_start") is not None})
    per_func_ctx: Dict[Tuple[int, int, Optional[int], Optional[int], Optional[int]], dict] = {}
    all_mmio: List[dict] = []
    for fs in func_starts:
        ctx_map, mmio = trace_routine_context(rom, fs, helpers, scan_start=code_start)
        per_func_ctx.update(ctx_map)
        all_mmio.extend(mmio)

    call_rows: List[dict] = []
    q1_resolved = 0
    q2_applicable = 0
    q2_resolved = 0
    gate_resolved = 0
    store_resolved = 0
    cfg_table_addrs = set()

    for c in cfg_calls:
        key = (c["call_pc"], c["helper"], c["raw_r4"], c["raw_r5"], c["raw_r6"])
        ctx = per_func_ctx.get(key, {})
        tbl = c.get("table")
        if tbl is not None:
            cfg_table_addrs.add(tbl)
        v22_meta = v22_tables.get(tbl, {}) if tbl is not None else {}
        q1 = ctx.get("query1_expr", "")
        q2 = ctx.get("query2_expr", "")
        q1_ram = ctx.get("query1_ram", "")
        q2_ram = ctx.get("query2_ram", "")
        gate = ctx.get("branch_gates", "")
        stores = ctx.get("post_call_stores", "")
        consumers = ctx.get("post_call_consumers", "")

        if q1 and q1 not in ("unknown", "UNRESOLVED") and not q1.startswith("arg_R"):
            q1_resolved += 1
        if c["kind"] in ("3D_AXIS", "3D_IMPL"):
            q2_applicable += 1
            if q2 and q2 not in ("unknown", "UNRESOLVED") and not q2.startswith("arg_R"):
                q2_resolved += 1
        if gate:
            gate_resolved += 1
        if stores:
            store_resolved += 1

        fs = c.get("cfg_function_start") or 0
        call_rows.append({
            "call_event_id": c.get("call_event_id", ""),
            "call_pc": f"0x{c['call_pc']:05X}",
            "cfg_function_start": f"0x{fs:05X}",
            "lst_routine": lst_labels.get(fs, f"sub_{fs:05X}"),
            "helper": f"0x{c['helper']:05X}",
            "kind": c["kind"],
            "geom": f"{c['dim1']}x{c['dim2']} {c['elem_type']}",
            "table_addr": f"0x{tbl:05X}" if tbl is not None else "",
            "axis1_addr": f"0x{c['axis1']:05X}" if c.get("axis1") is not None else "",
            "axis2_addr": f"0x{c['axis2']:05X}" if c.get("axis2") is not None else "",
            "query1_expr": q1,
            "query1_ram": q1_ram,
            "query2_expr": q2,
            "query2_ram": q2_ram,
            "branch_gates": gate,
            "post_call_stores": stores,
            "post_call_consumers": consumers,
            "gbr_at_call": ctx.get("gbr_at_call", ""),
            "v22_name": v22_meta.get("name", ""),
            "v22_category": v22_meta.get("category", ""),
            "is_target_proof": "true" if (q1_ram or stores) else "false",
        })

    # Verify against pinned Stage 4 7-row lookup_callsite_matrix_v2.tsv
    stage4_checks = []
    if stage4_matrix_path.exists():
        by_tbl_pc = {(r["table_addr"].lower(), r["call_pc"].lower()): r for r in call_rows}
        with stage4_matrix_path.open(encoding="utf-8") as f:
            for s4 in csv.DictReader(f, delimiter="\t"):
                k = (s4["consumer_map"].lower(), s4["call_pc"].lower())
                found = by_tbl_pc.get(k)
                q1_rams = set(extract_ram_tokens(s4.get("query1_R7", "")))
                q2_rams = set(extract_ram_tokens(s4.get("query2_stack", "")))
                got_rams = set(extract_ram_tokens((found or {}).get("query1_ram", "")) + extract_ram_tokens((found or {}).get("query2_ram", "")))
                stage4_checks.append({
                    "table": s4["consumer_map"],
                    "call_pc": s4["call_pc"],
                    "callsite_matched": found is not None,
                    "expected_rams": sorted(q1_rams | q2_rams),
                    "recovered_rams": sorted(got_rams),
                    "ram_overlap_ok": (q1_rams | q2_rams).issubset(got_rams) if found else False,
                    "post_call_stores": (found or {}).get("post_call_stores", ""),
                    "branch_gates": (found or {}).get("branch_gates", ""),
                })

    direct_scan_res = None
    if include_direct_reads:
        direct_scan_res = discover_direct_rom_reads(
            rom,
            code_start=code_start,
            data_low=data_low,
            data_high=data_high,
            helper_addresses=helpers.keys(),
        )

    direct_rows = reconcile_v22_direct_surfaces(
        rom, v22_tables, cfg_table_addrs, code_start=code_start, direct_scan_result=direct_scan_res
    )
    periph_rows = scan_rom_peripherals(rom, code_start=code_start)

    out_dir.mkdir(parents=True, exist_ok=True)
    ctx_tsv = out_dir / "EL19A_CFG_1074_CONTEXT_SWEEP_V1.tsv"
    with ctx_tsv.open("w", encoding="utf-8", newline="") as f:
        cols = list(call_rows[0].keys()) if call_rows else []
        w = csv.DictWriter(f, fieldnames=cols, delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(call_rows)

    direct_json = None
    if direct_scan_res is not None:
        direct_json = out_dir / "EL19A_DIRECT_ROM_READ_DISCOVERY_V1.json"
        direct_json.write_text(
            json.dumps(direct_scan_res, indent=2, sort_keys=True) + "\\n",
            encoding="utf-8",
        )

    dp_tsv = out_dir / "EL19A_DIRECT_READER_AND_PERIPHERAL_SWEEP_V1.tsv"
    all_dp = direct_rows + periph_rows
    with dp_tsv.open("w", encoding="utf-8", newline="") as f:
        cols = [
            "record_type", "address_hex", "subsystem_or_category", "name_or_role",
            "v22_type", "discovery_method", "ref_count", "widths", "sample_pcs", "evidence_status",
        ]
        w = csv.DictWriter(f, fieldnames=cols, delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(all_dp)

    # Top RAM query sources & sinks
    ram_q_counts = Counter()
    ram_s_counts = Counter()
    for r in call_rows:
        for tok in extract_ram_tokens(r["query1_ram"] + ";" + r["query2_ram"]):
            ram_q_counts[tok] += 1
        for tok in extract_ram_tokens(r["post_call_stores"]):
            ram_s_counts[tok] += 1

    scalar_rows = [r for r in direct_rows if r["v22_type"] == "1D"]
    scalar_matched = sum(1 for r in scalar_rows if r["evidence_status"] == "DIRECT_READ_MATCHED")
    nonhelper_2d3d = [r for r in direct_rows if r["v22_type"] in ("2D", "3D")]
    nonhelper_2d3d_matched = sum(1 for r in nonhelper_2d3d if r["evidence_status"] == "DIRECT_READ_MATCHED")

    periph_by_sub = Counter(r["subsystem_or_category"] for r in periph_rows)

    md_path = out_dir / "EL19A_CFG_CONTEXT_AND_DIRECT_SWEEP_V1.md"
    s4_matched = sum(1 for x in stage4_checks if x["callsite_matched"])
    s4_ram_ok = sum(1 for x in stage4_checks if x["ram_overlap_ok"])

    direct_cov = (direct_scan_res or {}).get("coverage", {})
    md_lines = [
        "# EL19A Stage-1 CFG 1,074-Call Context, Direct-Reader, and Peripheral Sweep (V1)",
        "",
        "**Scope:** `RECORD_ONLY` automated target-side extraction from pinned `VERSA f501.bin`, Stage-16 `.lst`, and `EL19A_SH7058_tunable_v22.xml`. No ROM, XML, Finding, or `CONTROL/` files were edited.",
        "",
        "## Pinned Inputs & Outputs",
        f"- **Target ROM:** `{rom_path}` (`{len(rom):,}` B), SHA-256 `{rom_sha}` (pinned match: `{rom_sha == PINNED_EL19A_SHA256}`)",
        f"- **V22 XML:** `{v22_path}`, SHA-256 `{v22_sha}` (pinned match: `{v22_sha == PINNED_V22_SHA256}`)",
        f"- **Outputs:**",
        f"  - `{ctx_tsv}` — SHA-256 `{sha256_file(ctx_tsv)}`",
        f"  - `{dp_tsv}` — SHA-256 `{sha256_file(dp_tsv)}`",
        "",
        "## 1. Stage-1 CFG 1,074-Call Context Expansion",
        f"- **Total helper calls traced:** `{len(call_rows)}` across `{len(func_starts)}` routines (`{len(cfg_table_addrs)}` unique ROM tables).",
        f"- **Query1 (R5/R6/R7) resolved beyond bare arg:** `{q1_resolved} / {len(call_rows)}` (`{100.0 * q1_resolved / max(1, len(call_rows)):.1f}%`).",
        f"- **Query2 (3D R6 / stack arg5) resolved:** `{q2_resolved} / {q2_applicable}` (`{100.0 * q2_resolved / max(1, q2_applicable):.1f}%` of 3D calls).",
        f"- **Path branch gates captured:** `{gate_resolved} / {len(call_rows)}` (`{100.0 * gate_resolved / max(1, len(call_rows)):.1f}%`).",
        f"- **Post-call `R0` RAM/GBR result stores captured:** `{store_resolved} / {len(call_rows)}` (`{100.0 * store_resolved / max(1, len(call_rows)):.1f}%`).",
        "",
        "### Stage-4 7-Row Ground-Truth Parity Check (`lookup_callsite_matrix_v2.tsv`)",
        f"- Callsites matched: **`{s4_matched} / {len(stage4_checks)}`**; query RAM overlap verified: **`{s4_ram_ok} / {len(stage4_checks)}`**.",
        "",
        "| Table | Call PC | Expected Query RAMs | Recovered RAMs | Post-Call Store | Overlap OK |",
        "|---|---|---|---|---|---|",
    ]
    for chk in stage4_checks:
        md_lines.append(
            f"| `{chk['table']}` | `{chk['call_pc']}` | `{','.join(chk['expected_rams'])}` | "
            f"`{','.join(chk['recovered_rams'])}` | `{chk['post_call_stores']}` | `{chk['ram_overlap_ok']}` |"
        )

    md_lines += [
        "",
        "### Top 15 Query RAM Sources Across the 1,074 Calls",
        "| RAM Address | Call Count |",
        "|---|---:|",
    ]
    for tok, cnt in ram_q_counts.most_common(15):
        md_lines.append(f"| `0x{tok}` | {cnt} |")

    md_lines += [
        "",
        "### Top 15 Post-Call Staging/Sink RAM Destinations",
        "| RAM / GBR Target | Store Count |",
        "|---|---:|",
    ]
    for tok, cnt in ram_s_counts.most_common(15):
        md_lines.append(f"| `0x{tok}` | {cnt} |")

    md_lines += [
        "",
        "## 2. Direct-ROM-Reader & V22 Non-Helper Reconciliation",
        f"- **Full `sh705x_direct` CFG scan executed:** `{include_direct_reads}`"
        + (
            f" (`{direct_cov.get('direct_rom_read_candidate_count', 0)}` direct candidates, "
            f"`{direct_cov.get('direct_rom_read_observation_count', 0)}` resolved read observations, "
            f"`{direct_cov.get('unresolved_base_or_provenance_count', 0)}` unresolved base/provenance events, "
            f"`{direct_cov.get('literal_pointer_seed_count', 0)}` pointer seeds, "
            f"`{direct_cov.get('routine_scanned_count', 0)}` routines scanned, "
            f"`{direct_cov.get('routine_omitted_by_budget', 0)}` omitted). "
            f"Raw provider output: `{direct_json.name if direct_json else 'not emitted'}`."
            if include_direct_reads else ""
        ),
        f"- **V22 1D scalars matched via direct/displaced ROM reads:** **`{scalar_matched} / {len(scalar_rows)}`** (`{100.0 * scalar_matched / max(1, len(scalar_rows)):.1f}%`).",
        f"- **V22 non-constant 2D/3D tables absent from helper CFG matched directly:** **`{nonhelper_2d3d_matched} / {len(nonhelper_2d3d)}`** (`{100.0 * nonhelper_2d3d_matched / max(1, len(nonhelper_2d3d)):.1f}%`).",
        "",
        "## 3. Whole-ROM SH7058 Peripheral MMIO Access Map (`0xFFFFE000–0xFFFFFFFF`)",
        f"- **Distinct peripheral registers observed:** `{len(periph_rows)}`",
        "",
        "| SH7058 Peripheral Subsystem | Distinct Registers |",
        "|---|---:|",
    ]
    for sub, cnt in periph_by_sub.most_common():
        md_lines.append(f"| `{sub}` | {cnt} |")

    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    return {
        "rom_sha256": rom_sha,
        "call_count": len(call_rows),
        "q1_resolved": q1_resolved,
        "q2_applicable": q2_applicable,
        "q2_resolved": q2_resolved,
        "gate_resolved": gate_resolved,
        "store_resolved": store_resolved,
        "stage4_ram_overlap_ok": s4_ram_ok,
        "stage4_total": len(stage4_checks),
        "scalar_matched": scalar_matched,
        "scalar_total": len(scalar_rows),
        "nonhelper_2d3d_matched": nonhelper_2d3d_matched,
        "nonhelper_2d3d_total": len(nonhelper_2d3d),
        "peripheral_register_count": len(periph_rows),
        "direct_candidate_count": direct_cov.get("direct_rom_read_candidate_count") if direct_scan_res else None,
        "direct_observation_count": direct_cov.get("direct_rom_read_observation_count") if direct_scan_res else None,
        "direct_unresolved_base_or_provenance_count": direct_cov.get("unresolved_base_or_provenance_count") if direct_scan_res else None,
        "direct_pointer_seed_count": direct_cov.get("literal_pointer_seed_count") if direct_scan_res else None,
        "direct_routine_candidate_count": direct_cov.get("routine_candidate_count") if direct_scan_res else None,
        "direct_routine_scanned_count": direct_cov.get("routine_scanned_count") if direct_scan_res else None,
        "direct_scan_json_sha256": sha256_file(direct_json) if direct_json else None,
        "ctx_tsv_sha256": sha256_file(ctx_tsv),
        "dp_tsv_sha256": sha256_file(dp_tsv),
        "md_sha256": sha256_file(md_path),
    }


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="EL19A CFG 1,074-call context, direct-reader, and peripheral sweep")
    ap.add_argument("--rom", type=Path, default=ROOT / "VERSA f501.bin")
    ap.add_argument("--v22", type=Path, default=ROOT / "CALIBRATIONS/EL19A_SH7058_tunable_v22.xml")
    ap.add_argument(
        "--lst-zip",
        type=Path,
        default=ROOT / "EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip",
    )
    ap.add_argument(
        "--stage4-matrix",
        type=Path,
        default=ROOT / "EVIDENCE/SH7058_CONTEXT_GRAPH_STAGE4/lookup_callsite_matrix_v2.tsv",
    )
    ap.add_argument("--out-dir", type=Path, default=ROOT / "EVIDENCE")
    ap.add_argument("--include-direct-reads", action="store_true")
    args = ap.parse_args(argv)
    summary = run_sweep(
        args.rom,
        args.v22,
        args.lst_zip,
        args.stage4_matrix,
        args.out_dir,
        include_direct_reads=args.include_direct_reads,
    )
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
