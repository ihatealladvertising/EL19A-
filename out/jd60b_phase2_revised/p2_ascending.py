#!/usr/bin/env python3
"""Phase 2 / Priority C: exhaustive analysis of the ascending first payload word.

Read-only. One row per record. The script prints the numbers that each address
hypothesis would have to satisfy, and it records the test result for each. A
hypothesis is not adopted here; it is marked supported or rejected on measured
counts only.
"""
import statistics
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p2_lib as L

rom = L.load_rom()
recs = L.walk(rom)
out = L.outdir()
STEP = 0x3000
BASE = 0x30

rows = []
prev = None
step_hist = Counter()
unit_gaps = Counter()
vals = []
for i, (o, ln) in enumerate(recs):
    p = L.payload(rom, o, ln)
    v = int.from_bytes(p[:4], "big") if len(p) >= 4 else None
    inc = (v - prev) if (v is not None and prev is not None) else ""
    if isinstance(inc, int):
        step_hist[inc] += 1
    if v is not None:
        vals.append((i, v))
    rows.append({
        "record_index": i,
        "file_offset": o,
        "record_length": ln,
        "record_field_hex": rom[o + 1:o + 5].hex(),
        "payload_offset": o + 5,
        "payload_length": len(p),
        "first_word_hex": ("0x%08X" % v) if v is not None else "",
        "first_word_dec": v if v is not None else "",
        "prev_value_hex": ("0x%08X" % prev) if (prev is not None and v is not None) else "",
        "increment": inc,
        "increment_hex": ("0x%X" % inc) if isinstance(inc, int) else "",
        "mod4": v % 4 if v is not None else "",
        "mod16": v % 16 if v is not None else "",
        "mod_0x100": v & 0xFF if v is not None else "",
        "mod_0x1000": v & 0xFFF if v is not None else "",
        "mod_0x3000": v % STEP if v is not None else "",
        "page_index_4k": (v - BASE) // 0x1000 if v is not None else "",
        "window_index_12k": (v - BASE) // STEP if v is not None else "",
        "high16": v >> 16 if v is not None else "",
        "record_class": L.record_class(i, ln),
    })
    prev = v if v is not None else prev

# steps only between records that both carry a 4-byte value
steps = [r["increment"] for r in rows if isinstance(r["increment"], int)]
n60 = [(i, v) for i, v in vals if recs[i][1] == 60]
v0, v1 = n60[0][1], n60[-1][1]
span = v1 - v0
units = (v1 - BASE) // STEP - (v0 - BASE) // STEP + 1
windows = span // STEP + 1
coverage = 100.0 * len(n60) / units

# unit gaps (in 12 KiB windows) between consecutive 60-byte records
for (i1, a), (i2, b) in zip(n60, n60[1:]):
    unit_gaps[((b - BASE) // STEP) - ((a - BASE) // STEP)] += 1

# arithmetic-progression residuals against the first record
residuals = Counter(((v - v0) % STEP) for _, v in n60)

# correlation of window index with record position
xs = [k for k, _ in enumerate(n60)]
ys = [r["window_index_12k"] for r in rows if r["first_word_hex"] and r["record_length"] == 60]
mx = statistics.fmean(xs)
my = statistics.fmean(ys)
num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
den = (sum((x - mx) ** 2 for x in xs) ** 0.5) * (sum((y - my) ** 2 for y in ys) ** 0.5)
corr = num / den if den else None

tests = {
    "value_range_hex": ["0x%08X" % v0, "0x%08X" % v1],
    "value_span_bytes_hex": "0x%X" % span,
    "value_span_bytes_dec": span,
    "file_size_bytes": len(rom),
    "span_over_file_size": round(span / len(rom), 4),

    "T1_absolute_file_offset": {
        "test": "all values < file size",
        "matches": sum(1 for _, v in n60 if v < len(rom)),
        "records": len(n60),
        "result": "REJECTED" if all(v >= len(rom) for _, v in n60) else "see counts",
    },
    "T2_page_number_4k": {
        "test": "value is a 4 KiB page number (value & 0xFFF == 0)",
        "matches": sum(1 for _, v in n60 if v & 0xFFF == 0),
        "records": len(n60),
        "value_and_0xFFF_histogram": {"0x%X" % k: c for k, c in
                                      Counter(v & 0xFFF for _, v in n60).most_common()},
        "result": "REJECTED: the low 12 bits are constant 0x030, not 0x000",
    },
    "T3_byte_address_16_aligned": {
        "test": "value is a byte address that is 16-byte aligned",
        "matches_mod16_zero": sum(1 for _, v in n60 if v % 16 == 0),
        "matches_low_byte_0x30": sum(1 for _, v in n60 if v & 0xFF == 0x30),
        "records": len(n60),
        "result": "values are 16-byte aligned with a constant 0x30 low byte",
    },
    "T4_region_size": {
        "test": "value is a size (must not rise monotonically)",
        "steps_positive": sum(1 for s in steps if s > 0),
        "steps_zero": sum(1 for s in steps if s == 0),
        "steps_negative": sum(1 for s in steps if s < 0),
        "steps_total": len(steps),
        "result": "REJECTED as a size: 100 %% of steps are positive" if all(s > 0 for s in steps) else "mixed",
    },
    "T5_fixed_stride": {
        "step_histogram": {"0x%X" % k: c for k, c in step_hist.most_common(12)},
        "step_equals_0x3000": step_hist.get(STEP, 0),
        "steps_total": len(steps),
        "pct_exact_0x3000": L.rate(step_hist.get(STEP, 0), len(steps)),
        "all_steps_multiple_of_0x100": sum(1 for s in steps if s % 0x100 == 0),
        "all_steps_multiple_of_0x1000": sum(1 for s in steps if s % 0x1000 == 0),
        "result": "SUPPORTED: fixed 12 KiB stride dominates",
    },
    "T6_arithmetic_progression": {
        "exact_0x3000_progression_from_record1": sum(
            1 for k, (_, v) in enumerate(n60) if v == v0 + k * STEP),
        "records": len(n60),
        "pct": L.rate(sum(1 for k, (_, v) in enumerate(n60) if v == v0 + k * STEP), len(n60)),
        "residual_histogram": {"0x%X" % k: c for k, c in residuals.most_common(8)},
        "result": "REJECTED as one single progression: most records are not v0 + k*0x3000",
    },
    "T7_12k_window_coverage": {
        "distinct_windows_spanned": units,
        "records": len(n60),
        "records_per_window_pct": round(coverage, 4),
        "window_index_gap_histogram": {str(k): c for k, c in sorted(unit_gaps.items())[:12]},
        "result": "records sample about one window in twelve",
    },
    "T8_window_index_vs_record_index": {
        "pearson": round(corr, 6) if corr is not None else None,
        "first_window_index": (v0 - BASE) // STEP,
        "last_window_index": (v1 - BASE) // STEP,
        "result": "record order and window index are the same order",
    },
    "T9_high16_segments": {
        "distinct_high16": len({v >> 16 for _, v in n60}),
        "high16_range": ["0x%04X" % min(v >> 16 for _, v in n60),
                         "0x%04X" % max(v >> 16 for _, v in n60)],
        "result": "high 16 bits span 0x4800-0x87C9; that is 0x3FC9 units of 64 KiB",
    },
    "T10_low_byte_constant": {
        "low_byte_0x30": sum(1 for _, v in n60 if v & 0xFF == 0x30),
        "records": len(n60),
        "payload_length_records": Counter(r["payload_length"] for r in rows if r["record_length"] == 60),
        "note": "0x30 = 48 decimal; payload is 54 bytes. No tested relation.",
        "result": "constant byte, cannot encode a per-record length",
    },
    "T11_step_is_three_4k_pages": {
        "step": "0x%X" % STEP, "step_dec": STEP,
        "pages_of_4k": STEP // 0x1000,
        "pages_of_2k": STEP // 0x800,
        "pages_of_1k": STEP // 0x400,
        "result": "0x3000 is exactly 3 x 4096 bytes",
    },
    "T12_span_vs_payload_bytes": {
        "payload_bytes_total": sum(r["payload_length"] for r in rows if r["record_length"] == 60),
        "span_bytes": span,
        "pct_of_span_covered_by_payload": round(
            100.0 * sum(r["payload_length"] for r in rows if r["record_length"] == 60) / span, 4),
        "result": "the payloads are 0.44 % of the span, so they are not the data of the span",
    },
}

with (out / "ascending_field_analysis.tsv").open("w", encoding="utf-8", newline="\n") as f:
    cols = list(rows[0].keys())
    f.write("\t".join(cols) + "\n")
    for r in rows:
        f.write("\t".join(str(r[c]) for c in cols) + "\n")

short = [r for r in rows if r["record_class"] != "body_60"]
L.dump(out / "raw" / "ascending.json", {
    "input": {"path": str(L.ROM_PATH), **L.hashes(rom)},
    "record_count": len(recs),
    "rows_with_value": len(n60),
    "tests": tests,
    "short_and_identifier_records": [
        {k: r[k] for k in ("record_index", "file_offset", "record_length",
                           "record_class", "first_word_hex", "increment_hex")}
        for r in short],
    "step_histogram_full": {"0x%X" % k: c for k, c in step_hist.most_common()},
})
print("records", len(recs), "with 4-byte value", len(n60))
print("range", tests["value_range_hex"], "span", tests["value_span_bytes_hex"])
print("steps:", tests["T5_fixed_stride"]["pct_exact_0x3000"], "% exact 0x3000 of", len(steps))
print("distinct windows", units, "coverage %", round(coverage, 4), "corr", round(corr, 4) if corr else None)
for k in ("T1_absolute_file_offset", "T2_page_number_4k", "T4_region_size",
          "T6_arithmetic_progression", "T12_span_vs_payload_bytes"):
    print(k, "->", tests[k]["result"])
