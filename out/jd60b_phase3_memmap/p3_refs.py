#!/usr/bin/env python3
"""Phase 3: classify the code's absolute references against the MPC5xx maps.

Read-only. Recomputes the absolute references from the Phase 2 r6 stream with
the same rule as p2_absolute_refs.py (lis+addi pairs within 3 instructions on
the same register, and b/bl with AA=1), then:

  - tests each of the eight IMMR[ISB] internal-block bases (base sweep),
  - classifies every target in the internal 4-Mbyte block against the
    documented MPC555 map and the MPC561/MPC562 map (offset = target - base),
  - reports where the two variant maps disagree,
  - records the source-block quality of each reference
    (4-aligned / opcode code-like / code zone or data zone).
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p3_lib as P

rom = P.load_rom()
bl = P.blocks(rom)
regions = P.load_map()
stream = (P.P2 / "reconstructed" / "r6_no_addr_no_tail48.bin").read_bytes()
refs = P.refs_from_stream(stream)
starts, by_start = P.block_lookup(bl)

# image coverage for the inside-image flag
lo = min(b["A"] for b in bl)
hi = max(b["A"] + b["L"] for b in bl)
cov = bytearray(hi - lo)
for b in bl:
    cov[b["A"] - lo:b["A"] + b["L"] - lo] = b"\x01" * b["L"]

ISB_BASES = [i * 0x400000 for i in range(8)]


def region_info(offset, variant):
    r = P.region_of_offset(offset, regions, variant)
    if r is None:
        return None
    return r


def classify(a):
    """Return a dict describing the target address under base 0x400000."""
    d = dict(in_24bit=(0 <= a < 0x1000000),
             in_image_span=(lo <= a < hi),
             in_covered_block=(lo <= a < hi and cov[a - lo] == 1),
             in_internal_block=(P.INTERNAL_BASE <= a < P.INTERNAL_BASE + P.INTERNAL_SIZE))
    if d["in_internal_block"]:
        off = a - P.INTERNAL_BASE
        for v in P.VARIANTS:
            r = region_info(off, v)
            d[v + "_region"] = r["region"]
            d[v + "_kind"] = r["kind"]
            d[v + "_implemented"] = r["implemented"]
            d[v + "_offset"] = "0x%06X" % off
    else:
        for v in P.VARIANTS:
            d[v + "_region"] = ""
            d[v + "_kind"] = ""
            d[v + "_implemented"] = ""
            d[v + "_offset"] = ""
        if d["in_24bit"]:
            d["outside_class"] = ("above internal block (>= 0x800000)" if a >= 0x800000
                                  else "below internal block base (< 0x400000)")
        else:
            d["outside_class"] = "outside 24-bit (negative or > 0xFFFFFF)"
    return d


def valid_source(b):
    return (b["A"] % 4 == 0) and P.code_like(b["body"]) and P.zone(b["i"]) == "code_zone"


# --- per-reference records -------------------------------------------------
rows = []
uniq = defaultdict(lambda: dict(count=0, kinds=Counter(), valid_src=0))
src_stats = Counter()
for r in refs:
    b = P.block_at(starts, by_start, r["stream_off"])
    vs = valid_source(b)
    c = classify(r["addr"])
    rows.append(dict(addr=r["addr"], kind=r["kind"], stream_off=r["stream_off"],
                     src_A=b["A"], src_record=b["i"], src_aligned4=(b["A"] % 4 == 0),
                     src_code_like=P.code_like(b["body"]), src_zone=P.zone(b["i"]),
                     src_valid=vs, **c))
    u = uniq[r["addr"]]
    u["count"] += 1
    u["kinds"][r["kind"]] += 1
    u["valid_src"] += int(vs)
    src_stats[(vs, c["in_internal_block"], c["in_image_span"])] += 1

# --- unique target table ---------------------------------------------------
uniq_rows = []
for a in sorted(uniq):
    u = uniq[a]
    c = classify(a)
    diff = ""
    if c["in_internal_block"]:
        diff = "yes" if (c["MPC555_kind"] != c["MPC561/MPC562_kind"] or
                         c["MPC555_implemented"] != c["MPC561/MPC562_implemented"] or
                         c["MPC555_region"] != c["MPC561/MPC562_region"]) else "no"
    uniq_rows.append(dict(
        target_hex=P.hexs(a), count=u["count"], valid_source_refs=u["valid_src"],
        kinds=",".join(sorted(u["kinds"])),
        in_24bit=c["in_24bit"], in_image_span=c["in_image_span"],
        in_covered_block=c["in_covered_block"], in_internal_block=c["in_internal_block"],
        offset_in_internal_block=c["MPC555_offset"],
        mpc555_region=c["MPC555_region"], mpc555_kind=c["MPC555_kind"],
        mpc555_implemented=c["MPC555_implemented"],
        mpc561_region=c["MPC561/MPC562_region"], mpc561_kind=c["MPC561/MPC562_kind"],
        mpc561_implemented=c["MPC561/MPC562_implemented"],
        variant_maps_differ=diff,
        outside_class=c.get("outside_class", ""),
    ))
with (P.OUT / "absolute_ref_regions.tsv").open("w", encoding="utf-8", newline="\n") as f:
    cols = list(uniq_rows[0].keys())
    f.write("\t".join(cols) + "\n")
    for r in uniq_rows:
        f.write("\t".join(str(r[c]) for c in cols) + "\n")

# --- base sweep: which ISB base makes the non-image refs hit implemented RAM/peripherals?
sweep = []
for base in ISB_BASES:
    for v in P.VARIANTS:
        n_per = 0
        n_impl = 0
        n_any = 0
        for r in refs:
            a = r["addr"]
            if base <= a < base + P.INTERNAL_SIZE:
                n_any += 1
                reg = region_info(a - base, v)
                if reg and reg["implemented"] == "yes":
                    n_impl += 1
                if reg and reg["kind"] in ("control", "peripheral", "ram"):
                    n_per += 1
        sweep.append(dict(base_hex=P.hexs(base), variant=v, refs_in_block=n_any,
                          refs_in_implemented_region=n_impl,
                          refs_in_control_peripheral_ram=n_per))
with (P.OUT / "base_sweep.tsv").open("w", encoding="utf-8", newline="\n") as f:
    cols = ["base_hex", "variant", "refs_in_block", "refs_in_implemented_region",
            "refs_in_control_peripheral_ram"]
    f.write("\t".join(cols) + "\n")
    for r in sweep:
        f.write("\t".join(str(r[c]) for c in cols) + "\n")

# --- summary ---------------------------------------------------------------
cat = Counter()
for r in rows:
    if r["in_internal_block"]:
        if r["in_covered_block"]:
            cat["internal block, in a covered block (code/data)"] += 1
        else:
            cat["internal block, not in a covered block (peripheral/control/RAM map addresses)"] += 1
    elif r["in_covered_block"]:
        cat["above internal block, in a covered block (0x840000-0x87C9E4)"] += 1
    elif r["in_24bit"]:
        cat["above internal block, 24-bit, not in a covered block"] += 1
    else:
        cat["outside 24-bit"] += 1

diff_rows = [r for r in uniq_rows if r["variant_maps_differ"] == "yes"]
# refs that are implemented on one variant and not the other, and come from valid sources
impl_diff = []
for a in sorted(uniq):
    c = classify(a)
    if not c["in_internal_block"]:
        continue
    if c["MPC555_implemented"] != c["MPC561/MPC562_implemented"]:
        impl_diff.append(dict(target_hex=P.hexs(a), count=uniq[a]["count"],
                              valid_src=uniq[a]["valid_src"],
                              offset=c["MPC555_offset"],
                              mpc555=c["MPC555_region"] + " (" + c["MPC555_implemented"] + ")",
                              mpc561=c["MPC561/MPC562_region"] + " (" + c["MPC561/MPC562_implemented"] + ")"))

# aggregate the internal-block, not-covered references by region pair
notcov = defaultdict(lambda: dict(refs=0, valid_src=0, targets=set()))
for r in rows:
    if r["in_internal_block"] and not r["in_covered_block"]:
        key = r["MPC555_region"] + " [" + r["MPC555_implemented"] + "]  ||  " + \
              r["MPC561/MPC562_region"] + " [" + r["MPC561/MPC562_implemented"] + "]"
        notcov[key]["refs"] += 1
        notcov[key]["valid_src"] += int(r["src_valid"])
        notcov[key]["targets"].add(P.hexs(r["addr"]))
notcov_rows = [dict(region_pair=k, refs=v["refs"], valid_src=v["valid_src"],
                    unique_targets=len(v["targets"]))
               for k, v in sorted(notcov.items(), key=lambda kv: -kv[1]["refs"])]
with (P.OUT / "refs_not_covered_by_region.tsv").open("w", encoding="utf-8", newline="\n") as f:
    cols = ["region_pair", "refs", "valid_src", "unique_targets"]
    f.write("\t".join(cols) + "\n")
    for r in notcov_rows:
        f.write("\t".join(str(r[c]) for c in cols) + "\n")

res = dict(
    source="r6 stream, Phase 2 rule",
    references=len(refs),
    unique_targets=len(uniq),
    refs_from_valid_source_blocks=sum(1 for r in rows if r["src_valid"]),
    source_block_classes={
        "aligned4_code_like_code_zone": sum(1 for r in rows if r["src_valid"]),
        "other": sum(1 for r in rows if not r["src_valid"]),
    },
    categories=dict(cat),
    internal_block_base_hex=P.hexs(P.INTERNAL_BASE),
    internal_block_refs=sum(1 for r in rows if r["in_internal_block"]),
    internal_block_refs_from_valid_sources=sum(1 for r in rows if r["in_internal_block"] and r["src_valid"]),
    internal_block_refs_outside_covered=sum(
        1 for r in rows if r["in_internal_block"] and not r["in_covered_block"]),
    internal_block_refs_outside_covered_valid=sum(
        1 for r in rows if r["in_internal_block"] and not r["in_covered_block"] and r["src_valid"]),
    map_variant_differing_unique_targets=len(diff_rows),
    map_variant_differing_unique_targets_list=[
        dict(target_hex=r["target_hex"], count=r["count"], offset=r["offset_in_internal_block"],
             mpc555=r["mpc555_region"] + " (" + r["mpc555_implemented"] + ")",
             mpc561=r["mpc561_region"] + " (" + r["mpc561_implemented"] + ")")
        for r in diff_rows],
    implementation_difference_refs=impl_diff,
    internal_not_covered_by_region=notcov_rows,
    base_sweep=sweep,
    above_internal_block_noncovered_refs={
        P.hexs(a): uniq[a]["count"] for a in sorted(uniq)
        if 0x800000 <= a < 0x1000000 and not (lo <= a < hi and cov[a - lo] == 1)},
    outside_24bit_refs=sorted(
        [dict(target_hex=P.hexs(r["addr"]), kind=r["kind"], src_record=r["src_record"],
              src_valid=r["src_valid"])
         for r in rows if not r["in_24bit"]], key=lambda d: d["target_hex"]),
)
P.dump("refs.json", res)

print(json.dumps({k: v for k, v in res.items() if k not in (
    "outside_24bit_refs", "above_internal_block_refs", "base_sweep")}, indent=1))
print("\nbase sweep (MPC561/MPC562 map):")
for r in sweep:
    if r["variant"] == "MPC561/MPC562":
        print("  base %s  in_block %4d  implemented %4d  control/periph/ram %4d" % (
            r["base_hex"], r["refs_in_block"], r["refs_in_implemented_region"],
            r["refs_in_control_peripheral_ram"]))
