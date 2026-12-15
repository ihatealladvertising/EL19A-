#!/usr/bin/env python3
"""Phase 2 / Priority B: architecture candidate scoring.

Read-only. Decodes every reconstruction candidate with capstone (an independent
decoder) for two candidate architectures: PowerPC big-endian 32-bit (the MPC5xx
family instruction set) and SH-2 big-endian (the SH7058 family instruction set).

The decoder restarts at the next word after a rejected instruction, so an
illegal word does not stop the count.

Architecture-specific idioms (PowerPC stack-frame prologue and epilogue pairs,
SH-2 procedure-register save and restore pairs) are counted because they are
rare in random bytes. A shuffled control stream with the same bytes measures the
chance rate of each metric.

Metrics are counts and rates only. This script selects no architecture.
"""
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p2_lib as L
from capstone import (CS_ARCH_PPC, CS_ARCH_SH, CS_MODE_32, CS_MODE_BIG_ENDIAN,
                      CS_MODE_SH2, Cs)

out = L.outdir()
recdir = out / "reconstructed"
ad = out / "architecture_disassembly"
ad.mkdir(parents=True, exist_ok=True)

BINS = ["r1_payload54", "r2_no_address50", "r3_words52", "r4_no_const_byte53",
        "r5_all_records", "r6_no_addr_no_tail48", "r7_field_and_payload58"]
PPC_COMMON = set(range(14, 24)) | set(range(31, 48))


def md_ppc():
    return Cs(CS_ARCH_PPC, CS_MODE_BIG_ENDIAN | CS_MODE_32)


def md_sh():
    return Cs(CS_ARCH_SH, CS_MODE_SH2 | CS_MODE_BIG_ENDIAN)


def decode_fixed(md, stream, width, start=0, chunk=2048):
    """Decode a fixed-width stream. After a rejected word, resume at the next word.

    The buffer is handed to capstone in bounded chunks, so a rejected word does
    not cause a full-stream copy and the run stays linear in the stream size.
    """
    n = len(stream)
    off = start
    decoded = 0
    rejected = 0
    while off + width <= n:
        end = min(n, off + chunk)
        end = off + ((end - off) // width) * width
        progressed = False
        for ins in md.disasm(stream[off:end], off):
            progressed = True
            decoded += 1
            off = ins.address + ins.size
            if off + width > end:
                break
        if not progressed:
            rejected += 1
            off += width
        off = start + ((off - start) // width) * width
    return decoded, rejected


def ppc_words(stream, phase=0):
    return [int.from_bytes(stream[i:i + 4], "big")
            for i in range(phase, len(stream) - 3, 4)]


def ppc_idioms(words):
    pro = epi = blr = stwu = addi_r1 = mflr = stw_r0 = 0
    for i, w in enumerate(words):
        nxt = words[i + 1] if i + 1 < len(words) else None
        if (w >> 16) == 0x9421:                       # stwu r1, -N(r1)
            stwu += 1
            if nxt == 0x7C0802A6:                     # mflr r0
                pro += 1
        if w == 0x7C0802A6:
            mflr += 1
        if (w >> 16) == 0x3821:                       # addi r1, r1, N
            addi_r1 += 1
            if nxt == 0x4E800020:                     # blr
                epi += 1
        if w == 0x4E800020:
            blr += 1
        if (w >> 16) == 0x9001:                       # stw r0, N(r1)
            stw_r0 += 1
    return {"stwu_r1": stwu, "mflr_r0": mflr, "stw_r0": stw_r0,
            "addi_r1": addi_r1, "blr": blr,
            "prologue_stwu_then_mflr": pro, "epilogue_addi_r1_then_blr": epi}


def sh_halfwords(stream):
    return [int.from_bytes(stream[i:i + 2], "big")
            for i in range(0, len(stream) - 1, 2)]


def sh_idioms(hw):
    sts_pr = lds_pr = rts = nop = 0
    epi_pair = pro_pair = 0
    for i, h in enumerate(hw):
        nxt = hw[i + 1] if i + 1 < len(hw) else None
        if h == 0x4F22:                               # sts.l pr, @-r15
            sts_pr += 1
            if nxt is not None and (nxt & 0xFF00) == 0x7F00:   # add #imm, r15
                pro_pair += 1
        if h == 0x4F26:                               # lds.l @r15+, pr
            lds_pr += 1
            if nxt == 0x000B:                         # rts
                epi_pair += 1
        if h == 0x000B:
            rts += 1
        if h == 0x0009:
            nop += 1
    return {"sts_l_pr": sts_pr, "lds_l_pr": lds_pr, "rts": rts, "nop": nop,
            "prologue_sts_then_add_r15": pro_pair,
            "epilogue_lds_then_rts": epi_pair}


def ppc_branch_targets(stream, phase=0):
    stats = Counter()
    kind = Counter()
    n = len(stream)
    for i in range(phase, n - 3, 4):
        w = int.from_bytes(stream[i:i + 4], "big")
        op = w >> 26
        t = None
        if op == 18:
            li = w & 0x03FFFFFC
            if li & 0x02000000:
                li -= 0x04000000
            t = li if (w >> 1) & 1 else i + li
            kind["bl" if w & 1 else "b"] += 1
        elif op == 16:
            bd = w & 0xFFFC
            if bd & 0x8000:
                bd -= 0x10000
            t = bd if (w >> 1) & 1 else i + bd
            kind["bcl" if w & 1 else "bc"] += 1
        elif op == 19:
            sub = (w >> 1) & 0x3FF
            kind["bclr" if sub == 16 else "bcctr" if sub == 528 else "other19"] += 1
            stats["indirect"] += 1
            continue
        if t is None:
            continue
        stats["direct"] += 1
        if 0 <= t < n:
            stats["inside"] += 1
            if t % 4 == 0:
                stats["inside_aligned4"] += 1
            if t + 4 <= n and int.from_bytes(stream[t:t + 4], "big") >> 26 != 0:
                stats["inside_not_opcode0"] += 1
    return stats, kind


def sh_branch_targets(stream):
    stats = Counter()
    kind = Counter()
    n = len(stream)
    for i in range(0, n - 1, 2):
        h = (stream[i] << 8) | stream[i + 1]
        t = None
        if (h & 0xF000) == 0xA000:
            d = h & 0xFFF
            if d & 0x800:
                d -= 0x1000
            t = i + 4 + 2 * d
            kind["bra"] += 1
        elif (h & 0xF000) == 0xB000:
            d = h & 0xFFF
            if d & 0x800:
                d -= 0x1000
            t = i + 4 + 2 * d
            kind["bsr"] += 1
        elif (h & 0xFF00) in (0x8900, 0x8B00, 0x8D00, 0x8F00):
            d = h & 0xFF
            if d & 0x80:
                d -= 0x100
            t = i + 4 + 2 * d
            kind["bt_bf"] += 1
        elif h == 0x000B:
            kind["rts"] += 1
            stats["indirect"] += 1
            continue
        elif (h & 0xF0FF) == 0x400B:
            kind["jsr"] += 1
            stats["indirect"] += 1
            continue
        elif (h & 0xF0FF) == 0x402B:
            kind["jmp"] += 1
            stats["indirect"] += 1
            continue
        if t is None:
            continue
        stats["direct"] += 1
        if 0 <= t < n:
            stats["inside"] += 1
            if t % 2 == 0:
                stats["inside_aligned2"] += 1
            if t % 4 == 0:
                stats["inside_aligned4"] += 1
    return stats, kind


def score_ppc(stream, phase=0):
    words = ppc_words(stream, phase)
    if not words:
        return None
    decoded, rejected = decode_fixed(md_ppc(), stream, 4, phase)
    op = Counter(w >> 26 for w in words)
    br, kind = ppc_branch_targets(stream, phase)
    idio = ppc_idioms(words)
    return {
        "arch": "ppc32_be", "phase": phase, "bytes": len(words) * 4,
        "instructions": len(words), "capstone_decoded": decoded,
        "capstone_rejected_pct": L.rate(rejected, len(words)),
        "opcode0_pct": L.rate(op.get(0, 0), len(words)),
        "common_opcode_pct": L.rate(sum(c for k, c in op.items() if k in PPC_COMMON), len(words)),
        "distinct_opcodes": len(op),
        "top_opcodes": {"%d" % k: c for k, c in op.most_common(8)},
        "idioms": idio,
        "idioms_per_1000": {k: round(1000.0 * v / len(words), 3) for k, v in idio.items()},
        "branch_kinds": dict(kind),
        "branch_stats": dict(br),
        "branch_inside_pct": L.rate(br["inside"], br["direct"]),
        "branch_target_aligned4_pct": L.rate(br["inside_aligned4"], br["direct"]),
        "branch_target_not_opcode0_pct": L.rate(br["inside_not_opcode0"], br["direct"]),
    }


def score_sh(stream, phase=0):
    total = (len(stream) - phase) // 2
    if total < 1:
        return None
    decoded, rejected = decode_fixed(md_sh(), stream, 2, phase)
    hw = sh_halfwords(stream[phase:])
    br, kind = sh_branch_targets(stream[phase:])
    idio = sh_idioms(hw)
    return {
        "arch": "sh2_be", "phase": phase, "bytes": total * 2,
        "instructions": total, "capstone_decoded": decoded,
        "capstone_rejected_pct": L.rate(rejected, total),
        "idioms": idio,
        "idioms_per_1000": {k: round(1000.0 * v / total, 3) for k, v in idio.items()},
        "branch_kinds": dict(kind),
        "branch_stats": dict(br),
        "branch_inside_pct": L.rate(br["inside"], br["direct"]),
        "branch_target_aligned2_pct": L.rate(br["inside_aligned2"], br["direct"]),
        "branch_target_aligned4_pct": L.rate(br["inside_aligned4"], br["direct"]),
    }


def code_like_windows(stream, win=256):
    tot = good = 0
    for i in range(0, len(stream) - 255, win):
        w = ppc_words(stream[i:i + win])
        if not w:
            continue
        tot += 1
        if L.rate(sum(1 for x in w if (x >> 26) in PPC_COMMON), len(w)) >= 80.0:
            good += 1
    return {"windows": tot, "code_like": good, "code_like_pct": L.rate(good, tot)}


rows = []
detail = {}
for b in BINS:
    path = recdir / (b + ".bin")
    if not path.exists():
        continue
    stream = path.read_bytes()
    p = score_ppc(stream, 0)
    s = score_sh(stream, 0)
    entry = {"stream": str(path), "size": len(stream), "ppc_phase0": p,
             "sh2_phase0": s, "code_like_windows_ppc": code_like_windows(stream)}
    if b in ("r1_payload54", "r3_words52", "r6_no_addr_no_tail48"):
        entry["ppc_phase_sweep"] = [score_ppc(stream, ph) for ph in (1, 2, 3)]
    # thirds: is the first part more code-like than the last? Align slice starts to 4.
    third = (len(stream) // 3) & ~3
    entry["thirds_code_like_ppc"] = [
        code_like_windows(stream[k * third:(k + 1) * third if k < 2 else len(stream)])["code_like_pct"]
        for k in range(3)]
    nb = 20
    step = (len(stream) // nb) & ~3
    entry["code_like_20_buckets_pct"] = [
        code_like_windows(stream[k * step:(k + 1) * step if k < nb - 1 else len(stream)])["code_like_pct"]
        for k in range(nb)]
    detail[b] = entry
    for arch, sc in (("ppc32_be", p), ("sh2_be", s)):
        rows.append({
            "reconstruction": b, "arch": arch, "phase": sc["phase"],
            "bytes": sc["bytes"], "instructions": sc["instructions"],
            "capstone_rejected_pct": sc["capstone_rejected_pct"],
            "opcode0_pct": sc.get("opcode0_pct", ""),
            "common_opcode_pct": sc.get("common_opcode_pct", ""),
            "prologue_idioms": sc["idioms"].get("prologue_stwu_then_mflr",
                                                sc["idioms"].get("prologue_sts_then_add_r15")),
            "epilogue_idioms": sc["idioms"].get("epilogue_addi_r1_then_blr",
                                                sc["idioms"].get("epilogue_lds_then_rts")),
            "directions_per_1000": sc.get("idioms_per_1000", {}).get("blr",
                                                                     sc.get("idioms_per_1000", {}).get("rts", "")),
            "direct_branches": sc["branch_stats"]["direct"],
            "branch_inside_pct": sc["branch_inside_pct"],
            "branch_target_aligned_pct": sc.get("branch_target_aligned4_pct",
                                                sc.get("branch_target_aligned2_pct", "")),
            "code_like_windows_pct": entry["code_like_windows_ppc"]["code_like_pct"] if arch == "ppc32_be" else "",
        })
    with (ad / ("%s_opcode_summary.txt" % b)).open("w", encoding="utf-8", newline="\n") as f:
        f.write("reconstruction %s  %d bytes\n\n" % (b, len(stream)))
        f.write("PPC phase 0\n")
        f.write("  instructions %d  capstone rejected %.4f %%\n" % (
            p["instructions"], p["capstone_rejected_pct"]))
        f.write("  opcode 0 %.4f %%  common-opcode %.4f %%  distinct %d\n" % (
            p["opcode0_pct"], p["common_opcode_pct"], p["distinct_opcodes"]))
        f.write("  idioms %s\n  per 1000 %s\n" % (p["idioms"], p["idioms_per_1000"]))
        f.write("  branch stats %s\n" % p["branch_stats"])
        if "ppc_phase_sweep" in entry:
            f.write("  PPC phase 1-3 common pct %s\n" % [q["common_opcode_pct"] for q in
                                                         entry["ppc_phase_sweep"]])
        f.write("  code-like 256-byte windows %s; thirds %s\n" % (
            entry["code_like_windows_ppc"], entry["thirds_code_like_ppc"]))
        f.write("  code-like 20-bucket profile (%%): %s\n\n" % (
            entry["code_like_20_buckets_pct"],))
        f.write("SH-2 phase 0\n")
        f.write("  instructions %d  capstone rejected %.4f %%\n" % (
            s["instructions"], s["capstone_rejected_pct"]))
        f.write("  idioms %s\n  per 1000 %s\n" % (s["idioms"], s["idioms_per_1000"]))
        f.write("  branch stats %s\n" % s["branch_stats"])

rng = random.Random(4242)
ctrl = (recdir / "r1_payload54.bin").read_bytes()
words = [ctrl[i:i + 4] for i in range(0, len(ctrl) - 3, 4)]
rng.shuffle(words)
shuf = b"".join(words)
sp = score_ppc(shuf, 0)
ss = score_sh(shuf, 0)
detail["control_shuffled_words"] = {"note": "same bytes and word count as r1, random word order",
                                   "ppc_phase0": sp, "sh2_phase0": ss}
for arch, sc in (("ppc32_be", sp), ("sh2_be", ss)):
    rows.append({
        "reconstruction": "control_shuffled_words", "arch": arch, "phase": 0,
        "bytes": sc["bytes"], "instructions": sc["instructions"],
        "capstone_rejected_pct": sc["capstone_rejected_pct"],
        "opcode0_pct": sc.get("opcode0_pct", ""),
        "common_opcode_pct": sc.get("common_opcode_pct", ""),
        "prologue_idioms": sc["idioms"].get("prologue_stwu_then_mflr",
                                            sc["idioms"].get("prologue_sts_then_add_r15")),
        "epilogue_idioms": sc["idioms"].get("epilogue_addi_r1_then_blr",
                                            sc["idioms"].get("epilogue_lds_then_rts")),
        "directions_per_1000": sc.get("idioms_per_1000", {}).get("blr",
                                                                 sc.get("idioms_per_1000", {}).get("rts", "")),
        "direct_branches": sc["branch_stats"]["direct"],
        "branch_inside_pct": sc["branch_inside_pct"],
        "branch_target_aligned_pct": sc.get("branch_target_aligned4_pct",
                                            sc.get("branch_target_aligned2_pct", "")),
        "code_like_windows_pct": "",
    })

cols = list(rows[0].keys())
with (out / "architecture_scorecard.tsv").open("w", encoding="utf-8", newline="\n") as f:
    f.write("\t".join(cols) + "\n")
    for r in rows:
        f.write("\t".join(str(r[c]) for c in cols) + "\n")
L.dump(out / "raw" / "arch.json",
       {"capstone_version": "5.0.7", "ppc_common_opcodes": sorted(PPC_COMMON), "bins": detail})
for r in rows:
    print("%-24s %-9s rej=%8s op0=%7s comm=%7s pro=%4s epi=%4s br=%6s" % (
        r["reconstruction"], r["arch"], r["capstone_rejected_pct"], r["opcode0_pct"],
        r["common_opcode_pct"], r["prologue_idioms"], r["epilogue_idioms"],
        r["branch_inside_pct"]))
