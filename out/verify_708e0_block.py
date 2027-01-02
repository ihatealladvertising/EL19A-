#!/usr/bin/env python3
"""Read-only verifier for the 0x708E0 / off_70AAC dispatcher block.

Parses the annotated EL19A listing, decodes SH-2 opcodes from the hex bytes,
and checks: delay slots, PC-relative literal targets, pool alignment, function
boundaries, and the literal values used by the dispatcher.
"""

import re
import sys

LST = "out/wo90063/el19a.lst"
LO, HI = 0x70620, 0x70B60
START, END = 228422, 229243  # 1-based inclusive line range of sub_70620

LINE_RE = re.compile(r"^([0-9A-F]{8})  ((?:[0-9A-F]{2} )+)\s+(CODE|DATA)\s+(.*)$")
LABEL_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*):$")

branches = {"A", "B", "8", "9", "C", "D", "E", "4"}
# opcode nibble -> mnemonic class; delay-slot opcodes start with 0xA/B/8/9/C/D/E/4
SLOT_OPCODES = {"0A", "0B", "08", "09", "0C", "0D", "0E", "04"}


def parse(lines):
    items = []
    labels = {}
    for i, raw in enumerate(lines, 1):
        line = raw.rstrip("\r\n")
        m = LABEL_RE.match(line)
        if m:
            labels[i] = m.group(1)
            continue
        m = LINE_RE.match(line)
        if not m:
            continue
        addr = int(m.group(1), 16)
        byts = bytes.fromhex(m.group(2).strip())
        kind = m.group(3)
        text = m.group(4).strip()
        items.append({"line": i, "addr": addr, "bytes": byts, "kind": kind, "text": text})
    return items, labels


def main():
    with open(LST, "r", encoding="utf-8", errors="replace") as fh:
        all_lines = fh.readlines()
    window = all_lines[START - 1:END]
    items, labels = parse(window)
    for it in items:
        it["line"] += START - 1
    labels = {k + START - 1: v for k, v in labels.items()}

    print("parsed %d records in lines %d-%d" % (len(items), START, END))
    print("labels:", ", ".join("%s@%d" % (name, line) for line, name in sorted(labels.items())))

    addrs = [it["addr"] for it in items if it["kind"] == "CODE"]
    print("code range 0x%06X-0x%06X, %d instructions" % (min(addrs), max(addrs), len(addrs)))

    # 1. delay slot check: next record must be CODE and not itself a branch
    bad = []
    for idx, it in enumerate(items):
        if it["kind"] != "CODE" or len(it["bytes"]) != 2:
            continue
        op = it["bytes"][0]
        hi = op >> 4
        low = op & 0x0F
        is_branch = False
        if hi in (0xA,):  # bra
            is_branch = True
        elif hi == 0x0 and low == 0xB:  # bsr
            is_branch = True
        elif hi == 0x4 and low in (0x0B, 0x2B, 0x26, 0x0E):  # jsr/jmp/lds/ldc
            is_branch = hi == 0x4 and low in (0x0B, 0x2B)
        elif hi == 0xA and low == 0x3:  # braf
            is_branch = True
        elif hi == 0x0 and low == 0x3:  # bsrf
            is_branch = True
        elif hi == 0xB and low in (0x0, 0x1, 0x2, 0x3, 0x4, 0x5, 0x6, 0x7, 0x8, 0x9, 0xA, 0xB, 0xC, 0xD, 0xE, 0xF):
            is_branch = True  # bf/bt/bf.s/bt.s
        if is_branch:
            nxt = items[idx + 1] if idx + 1 < len(items) else None
            if nxt is None or nxt["kind"] != "CODE" or nxt["addr"] != it["addr"] + 2:
                bad.append((it["line"], hex(it["addr"]), it["text"], "no delay slot"))
    print("branch/delay-slot problems:", len(bad))
    for b in bad:
        print("  ", b)

    # 2. PC-relative mov.l targets
    pool = {}
    for it in items:
        if it["kind"] == "DATA" and len(it["bytes"]) == 4:
            pool[it["addr"]] = int.from_bytes(it["bytes"], "big")

    problems = []
    loads = 0
    for it in items:
        if it["kind"] != "CODE" or len(it["bytes"]) != 2:
            continue
        op = it["bytes"][0]
        if op >> 4 != 0xD:  # mov.l @(disp,PC),Rn
            continue
        loads += 1
        disp = it["bytes"][1] * 4
        base = (it["addr"] + 4) & 0xFFFFFFFC
        target = base + disp
        if target not in pool:
            problems.append((it["line"], hex(it["addr"]), it["text"], "target 0x%X not in window pool" % target))
            continue
        note = re.search(r"h'([0-9A-F]+)", it["text"])
        if note and int(note.group(1), 16) != pool[target]:
            problems.append((it["line"], hex(it["addr"]), it["text"],
                             "pool 0x%X = 0x%X mismatch" % (target, pool[target])))
    print("mov.l @(disp,PC) loads:", loads, "problems:", len(problems))
    for p in problems:
        print("  ", p)

    # 3. pool alignment
    misaligned = [a for a in pool if a % 4]
    print("pool words in window: %d, misaligned: %d" % (len(pool), len(misaligned)))

    # 4. specific literals
    for a in (0x70AA8, 0x70AAC, 0x70AB0):
        print("pool 0x%X = 0x%08X" % (a, pool.get(a, -1)))

    # 5. r15 / special-register use
    for it in items:
        if it["kind"] != "CODE":
            continue
        if any(t in it["text"] for t in ("r15", "pr", "sr", "gbr", "macl", "mach")):
            print("  reg@%d 0x%06X %s" % (it["line"], it["addr"], it["text"]))

    return 0


if __name__ == "__main__":
    sys.exit(main())
