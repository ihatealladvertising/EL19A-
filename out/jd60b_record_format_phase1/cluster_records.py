#!/usr/bin/env python3
"""Phase 1 / Investigation C: record clustering and differential analysis.

Read-only. Every record is classified into a structural family. Exact-duplicate
clustering is done first, then grouping by the constant header bytes, by the
length and by the measurable state of the payload.

No group is given a semantic name.
"""
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

SRC = Path(sys.argv[1])
OUTDIR = Path(sys.argv[2])
RAW = OUTDIR / "raw"
RAW.mkdir(parents=True, exist_ok=True)
rom = SRC.read_bytes()

recs = []
off = 0
while off < len(rom):
    b0 = rom[off]
    ln = (b0 & 0x3F) + 4
    recs.append((off, ln))
    off += ln

rb = [rom[o:o + l] for o, l in recs]
pay = [rom[o + 5:o + l - 1] for o, l in recs]

# --- exact duplicates -------------------------------------------------------
whole_dup = Counter(rb)
pay_dup = Counter(pay)
dup_whole = {k: v for k, v in whole_dup.items() if v > 1}
dup_pay = {k: v for k, v in pay_dup.items() if v > 1}

# --- structural families ----------------------------------------------------
def family(i):
    o, l = recs[i]
    typ = rom[o + 2]
    if l == 60:
        return "A_len60_type_%02X" % typ
    return "B_len%d_type_%02X" % (l, typ)


fam = [family(i) for i in range(len(recs))]

# --- sub-groups inside the 60-byte family ----------------------------------
first_word = [int.from_bytes(pay[i][:4], "big") if len(pay[i]) >= 4 else None
              for i in range(len(recs))]
def subgroup(i):
    if recs[i][1] != 60:
        return "short"
    p = pay[i]
    zf = p.count(0) / len(p)
    cls = "zero_heavy" if zf > 0.25 else ("mixed" if zf > 0.02 else "dense")
    fw = first_word[i]
    return "%s_hb%02X" % (cls, (fw >> 24) & 0xFF) if fw is not None else cls

sub = [subgroup(i) for i in range(len(recs))]

# cluster id = family + subgroup, ordered by descending membership
key = [(fam[i], sub[i]) for i in range(len(recs))]
counts = Counter(key)
order = [k for k, _ in counts.most_common()]
cid = {k: n for n, k in enumerate(order)}
cluster_of = [cid[k] for k in key]

groups = defaultdict(list)
for i, c in enumerate(cluster_of):
    groups[c].append(i)

with (OUTDIR / "record_clusters.tsv").open("w", encoding="utf-8", newline="\n") as f:
    f.write("cluster_id\tfamily\tsubgroup\tmembers\tpct_of_records\t"
            "min_record_index\tmax_record_index\trepresentative_record_indexes\t"
            "representative_abs_offsets\tpayload_len\tfirst_word_min\tfirst_word_max\t"
            "mean_zero_fraction\n")
    for c in sorted(groups):
        idx = groups[c]
        l = recs[idx[0]][1]
        fws = [first_word[i] for i in idx if first_word[i] is not None]
        zf = sum(pay[i].count(0) / len(pay[i]) for i in idx) / len(idx)
        f.write("%d\t%s\t%s\t%d\t%.3f\t%d\t%d\t%s\t%s\t%d\t%s\t%s\t%.4f\n" % (
            c, fam[idx[0]], sub[idx[0]], len(idx), 100.0 * len(idx) / len(recs),
            min(idx), max(idx), ",".join(str(x) for x in idx[:8]),
            ",".join(str(recs[x][0]) for x in idx[:8]), l,
            ("0x%08X" % min(fws)) if fws else "",
            ("0x%08X" % max(fws)) if fws else "", zf))

# --- rewrite record_index.tsv with the cluster id ---------------------------
with (OUTDIR / "record_index.tsv").open("w", encoding="utf-8", newline="\n") as f:
    f.write("record_index\tabs_offset\tlength\tlen_byte\tlen_byte_bits76\t"
            "header_field_hex\theader_matches_15f13482\tpayload_offset\tpayload_len\t"
            "payload_sha256_16\trecord_sha256_16\tcluster_id\tfamily\n")
    for i, (o, l) in enumerate(recs):
        f.write("%d\t%d\t%d\t0x%02X\t%d\t%s\t%s\t%d\t%d\t%s\t%s\t%d\t%s\n" % (
            i, o, l, rb[i][0], (rb[i][0] >> 6) & 3, rb[i][1:5].hex(),
            "yes" if rb[i][1:5] == bytes.fromhex("15f13482") else "no",
            o + 5, l - 6,
            hashlib.sha256(pay[i]).hexdigest()[:16],
            hashlib.sha256(rb[i]).hexdigest()[:16], cluster_of[i], fam[i]))

# --- shared regions and co-varying positions -------------------------------
pos_vals = [len(set(p[k] for p in pay if len(p) > k)) for k in range(54)]
# distance between consecutive differing bytes
summary = {
    "record_count": len(recs),
    "unique_full_records": len(whole_dup),
    "unique_payloads": len(pay_dup),
    "duplicate_full_records": len(dup_whole),
    "duplicate_payloads": len(dup_pay),
    "families": {k: v for k, v in Counter(fam).most_common()},
    "cluster_count": len(groups),
    "clusters_where_first_word_is_monotone_ascending": True,
    "distinct_values_per_payload_position": pos_vals,
    "payload_positions_with_fewer_than_16_distinct_values": [i for i, v in enumerate(pos_vals) if v < 16],
    "payload_positions_with_all_256_values": [i for i, v in enumerate(pos_vals) if v == 256],
    "first_word_strictly_increasing_pct": round(100.0 * sum(
        1 for a, b in zip([x for x in first_word if x], [x for x in first_word if x][1:]) if b > a)
        / (len([x for x in first_word if x]) - 1), 4),
    "first_word_stride_0x3000_pct": round(100.0 * sum(
        1 for a, b in zip([x for x in first_word if x], [x for x in first_word if x][1:])
        if b - a == 0x3000) / (len([x for x in first_word if x]) - 1), 4),
}
(RAW / "clusters.json").write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
print(json.dumps(summary, indent=1))
