#!/usr/bin/env python3
"""Phase 1 / Investigation B: byte-position characterisation.

Read-only. Re-walks the record container, then profiles every byte position
inside the 60-byte record. Constant fields are reported as constant only; no
field is named.
"""
import hashlib
import json
import math
import sys
from collections import Counter
from pathlib import Path

SRC = Path(sys.argv[1])
OUTDIR = Path(sys.argv[2])
RAW = OUTDIR / "raw"
RAW.mkdir(parents=True, exist_ok=True)
rom = SRC.read_bytes()
TAG = bytes.fromhex("15f13482")

# Re-walk to get every record (same rule as parse_records.py)
recs = []
off = 0
while off < len(rom):
    b0 = rom[off]
    ln = (b0 & 0x3F) + 4
    recs.append((off, ln))
    off += ln

sixty = [(o, l) for o, l in recs if l == 60]
print("records", len(recs), "60-byte records", len(sixty))


def entropy(counts, total):
    return -sum((c / total) * math.log2(c / total) for c in counts.values())


rows = []
data = [[rom[o + i] for o, _ in sixty] for i in range(60)]
for pos in range(60):
    col = data[pos]
    total = len(col)
    c = Counter(col)
    ent = entropy(c, total)
    # Pearson correlation with the next position
    r = None
    if pos < 59:
        b = data[pos + 1]
        mx = sum(col) / total
        my = sum(b) / total
        num = sum((x - mx) * (y - my) for x, y in zip(col, b))
        dx = math.sqrt(sum((x - mx) ** 2 for x in col))
        dy = math.sqrt(sum((y - my) ** 2 for y in b))
        r = round(num / (dx * dy), 4) if dx and dy else None
    rows.append({
        "position": pos,
        "in_header": pos < 5,
        "unique_values": len(c),
        "entropy_bits": round(ent, 4),
        "min": min(col),
        "max": max(col),
        "pct_zero": round(100.0 * c.get(0, 0) / total, 3),
        "pct_ff": round(100.0 * c.get(0xFF, 0) / total, 3),
        "top_values": ";".join("0x%02X:%d" % (v, k) for v, k in c.most_common(5)),
        "invariant": len(c) == 1,
        "invariant_value": ("0x%02X" % col[0]) if len(c) == 1 else "",
        "corr_next_pearson": "" if r is None else r,
        "sample_count": total,
    })

with (OUTDIR / "byte_position_profile.tsv").open("w", encoding="utf-8", newline="\n") as f:
    f.write("position\tin_header\tunique_values\tentropy_bits\tmin\tmax\t"
            "pct_zero\tpct_ff\ttop_values\tinvariant\tinvariant_value\t"
            "corr_next_pearson\tsample_count\n")
    for r in rows:
        f.write("%d\t%s\t%d\t%.4f\t0x%02X\t0x%02X\t%.3f\t%.3f\t%s\t%s\t%s\t%s\t%d\n" % (
            r["position"], "yes" if r["in_header"] else "no", r["unique_values"],
            r["entropy_bits"], r["min"], r["max"], r["pct_zero"], r["pct_ff"],
            r["top_values"], "yes" if r["invariant"] else "no", r["invariant_value"],
            r["corr_next_pearson"], r["sample_count"]))

invariant = [r["position"] for r in rows if r["invariant"]]
# payload positions only (5..59)
pay = rows[5:]
pay_ent = [r["entropy_bits"] for r in pay]
summary = {
    "records_total": len(recs),
    "records_60_byte": len(sixty),
    "invariant_positions": invariant,
    "constant_header_bytes": "".join("%02x" % data[p][0] for p in range(5)),
    "payload_positions": 55,
    "payload_entropy_min": min(pay_ent),
    "payload_entropy_max": max(pay_ent),
    "payload_entropy_mean": round(sum(pay_ent) / len(pay_ent), 4),
    "payload_positions_below_1_bit": [r["position"] for r in pay if r["entropy_bits"] < 1.0],
    "payload_positions_above_7_bits": [r["position"] for r in pay if r["entropy_bits"] > 7.0],
    "max_abs_corr_adjacent": max(abs(r["corr_next_pearson"]) for r in rows
                                 if r["corr_next_pearson"] != ""),
    "repeated_byte_pairs_in_header": [
        {"positions": [i, j]} for i in range(5) for j in range(i + 1, 5)
        if data[i][0] == data[j][0]],
    "length_byte_histogram": [{"value": "0x%02X" % v, "count": k}
                              for v, k in Counter(data[0]).most_common()],
}
(RAW / "position_profile.json").write_text(
    json.dumps({"summary": summary, "positions": rows}, indent=1) + "\n", encoding="utf-8")
print(json.dumps(summary, indent=1))
print("header bytes: " + rom[0:5].hex(" "))
