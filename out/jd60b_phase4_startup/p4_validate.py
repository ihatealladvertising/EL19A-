#!/usr/bin/env python3
"""Phase 4: independent validation by instruction-level control-flow tracing.

Starts at the reset entry and at every exception relocation table target.
Follows only direct control flow through covered image bytes (no gap fill).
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


def target_of(w, here, op=18):
    if op == 16:
        d = w & 0xFFFC
        if d & 0x8000:
            d -= 0x10000
        return (d if (w & 2) else here + d) & 0xFFFFFFFF
    li = w & 0x03FFFFFC
    if li & 0x02000000:
        li -= 0x04000000
    return ((li if (w & 2) else here + li)) & 0xFFFFFFFF


def traverse(entries, max_steps=2_000_000):
    visited = set()
    work = list(entries)
    anomalies = []
    steps = 0
    while work:
        a = work.pop()
        while True:
            if steps >= max_steps:
                anomalies.append(("limit", a))
                break
            if a in visited:
                break
            if a % 4 or not img.covered(a):
                anomalies.append(("not_covered", a))
                break
            wb = img.read(a, 4)
            w = int.from_bytes(wb, "big")
            ins = md.disasm(wb, a)
            ins = list(ins)
            if not ins:
                anomalies.append(("bad_decode", a))
                break
            ins = ins[0]
            visited.add(a)
            steps += 1
            op = w >> 26
            if op == 18:  # b / ba / bl / bla
                t = target_of(w, a)
                if w & 1:
                    work.append(t)
                    a += 4
                    continue
                work.append(t)
                break
            if op == 16:  # bc / bca / bcl / bcla
                bo = (w >> 21) & 31
                t = target_of(w, a, 16)
                if (bo & 0x14) == 0x14:
                    if not (w & 1):
                        break
                    work.append(t)
                    break
                work.append(t)
                a += 4
                continue
            m = ins.mnemonic
            if m in ("blr", "rfid", "rfi"):
                break
            if m in ("bctr", "bctrl", "trap", "tw", "twi", "attn"):
                break
            if m in ("bclr", "bcctr"):
                bo = (w >> 21) & 31
                if bo & 0x10 and (bo & 0x14) == 0x14 or m == "bcctr" and (bo & 0x14) == 0x14:
                    break
                a += 4
                continue
            a += 4
    return visited, anomalies


# table targets + reset entry from p4_startup output
tab = P.RAW / "startup.json"
startup = P.json.loads(tab.read_text(encoding="utf-8"))
entries = [int(r["target"], 16) for r in startup["table_rows"] if r["kind"] == "target"]
entries.append(0x585468)
visited, anomalies = traverse(entries)

reached_blocks = {}
for a in visited:
    b = img.block_containing(a)
    assert b is not None
    reached_blocks[b["i"]] = b
# per-block table
rows = []
for b in bl:
    n = 0
    if b["i"] in reached_blocks:
        for a in range(b["A"], b["A"] + b["L"] - 3):
            if a in visited and a % 4 == 0:
                n += 1
    rows.append(dict(record=b["i"], address=P.hexs(b["A"], 6), length=b["L"],
                     region="ext_840000" if b["A"] >= 0x840000 else "flash_window",
                     valid_source=str(P.valid_source(b)),
                     reachable=str(n > 0), reached_words=n))
P.write_tsv("reachability_by_block.tsv", list(rows[0].keys()), rows)

in_win = sum(1 for b in reached_blocks.values() if b["A"] < 0x840000)
in_ext = len(reached_blocks) - in_win
not_valid = [b for b in reached_blocks.values() if not P.valid_source(b)]

# instruction trace excerpts for key routines (exact-address disassembly)
TRACE_SITES = [
    ("reset_entry_0x585468", 0x585468, 24),
    ("etr_setup_0x54A20C", 0x54A20C, 40),
    ("startup_tail_0x54A19C", 0x54A19C, 42),
    ("copy_0x54A160", 0x54A160, 20),
    ("cs_config_0x54B370", 0x54B378, 44),
    ("copy_remap_0x58525C", 0x58525C, 44),
    ("br_or_timing_0x5B22E4", 0x5B22E4, 64),
    ("or0_helper_0x4C0280", 0x4C0280, 40),
]
traces = {}
for name, a, n in TRACE_SITES:
    ins = img.disasm_at(md, a, n)
    traces[name] = ["%06X  %s %s" % (i.address, i.mnemonic, i.op_str) for i in ins]

text_eib = " ".join(traces["etr_setup_0x54A20C"])
text_br = " ".join(traces["br_or_timing_0x5B22E4"])
checks = {
    "reset_entry_reached": ("reset_0x585468", 0x585468 in visited),
    "all_table_targets_reached": all(e in visited for e in entries),
    "slot1_target_is_reset_entry": startup["system_reset_slot"]["target"] == "0x585468",
    "table_target_count": startup["slots_with_target"],
    "reached_no_gap_or_unaligned": len(anomalies) == 0,
    "eib_addr_constants_present": ("0x48" in text_eib and "0x100" in text_eib and "0x211" in text_eib.lower() or "529" in text_eib or "mtibatl" in text_eib),
    "bbcmcr_spr_0x230_present": "0x230" in text_eib,
    "br_burst_bit_constants_present": ("0x40" in text_br and "0x100" in text_br),
    "reached_blocks_total": len(reached_blocks),
    "reached_blocks_flash_window": in_win,
    "reached_blocks_ext_840000": in_ext,
    "reached_blocks_flagged_invalid_source": len(not_valid),
    "reached_blocks_flagged_invalid_examples": [P.hexs(b["A"], 6) for b in not_valid[:12]],
}
trace_out = dict(entries=[P.hexs(e, 6) for e in entries], checks=checks, traces=traces,
                 anomalies=[[k, P.hexs(a, 6)] for k, a in anomalies[:50]],
                 reached_words=len(visited), reached_bytes=len(visited) * 4,
                 reachable_percent_of_covered="%.1f" % (100.0 * len(visited) * 4 / sum(b["L"] for b in bl)))
P.dump("validation.json", trace_out)
print("entries:", len(entries), "reached words:", len(visited), "bytes:", len(visited) * 4,
      "blocks:", len(reached_blocks), "(window %d, ext %d)" % (in_win, in_ext))
print("anomalies:", len(anomalies), anomalies[:5])
print("checks:", {k: v for k, v in checks.items() if not isinstance(v, list)})
