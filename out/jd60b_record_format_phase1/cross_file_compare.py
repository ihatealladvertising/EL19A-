#!/usr/bin/env python3
"""Phase 1 / Investigation E: structural cross-file comparison.

Read-only. Reads the 19 DAT entries straight from the zip (nothing is written
outside the output directory) and tests the same structural rules that were
measured on the JD60B input.

The comparison is structural only. No claim is made about the vehicle, ECU or
calibration behind any file.
"""
import hashlib
import json
import sys
import zipfile
from collections import Counter
from pathlib import Path

ZIP = Path(sys.argv[1])
OUTDIR = Path(sys.argv[2])
RAW = OUTDIR / "raw"
RAW.mkdir(parents=True, exist_ok=True)
jd = Path(sys.argv[3]).read_bytes()
JD_TAG = bytes.fromhex("15f13482")


def hexdump(buf, start, length):
    out = []
    for i in range(start, min(start + length, len(buf)), 16):
        ch = buf[i:i + 16]
        out.append("%08X  %-47s %s" % (i, ch.hex(" "),
                   "".join(chr(x) if 32 <= x < 127 else "." for x in ch)))
    return out


def analyse(buf):
    n = len(buf)
    off = 0
    lens = []
    csum_ok = 0
    fields = Counter()
    stop = None
    while off + 5 <= n:
        b0 = buf[off]
        ln = (b0 & 0x3F) + 4
        if off + ln > n:
            stop = {"reason": "length past end", "offset": off}
            break
        if (sum(buf[off:off + ln - 1]) & 0xFF) != buf[off + ln - 1]:
            stop = {"reason": "checksum mismatch", "offset": off}
            break
        csum_ok += 1
        fields[buf[off + 1:off + 5].hex()] += 1
        lens.append(ln)
        off += ln
    # How often does the 60-byte / tag framing occur at all?
    tag_hits = buf.count(JD_TAG)
    # Standalone count of the framing signature at any position
    return {
        "size_bytes": n,
        "sha256": hashlib.sha256(buf).hexdigest(),
        "md5": hashlib.md5(buf).hexdigest(),
        "records_validated": csum_ok,
        "bytes_validated": off,
        "pct_file_covered": round(100.0 * off / n, 3),
        "walk_complete": off == n,
        "stopped_at": stop,
        "records_len_60": lens.count(60),
        "distinct_lengths": len(set(lens)),
        "length_histogram_top": [{"len": k, "count": v} for k, v in Counter(lens).most_common(5)],
        "header_fields": {k: v for k, v in fields.most_common(4)},
        "tag_15f13482_count": tag_hits,
        "zero_bytes": buf.count(0),
        "ff_bytes": buf.count(0xFF),
        "tokens": {"JD60B": buf.count(b"JD60B"), "4BEJD500": buf.count(b"4BEJD500")},
        "first_record_field_hex": buf[1:5].hex(),
        "first_5_bytes_hex": buf[:5].hex(),
        "first_record_payload_ascii": "".join(chr(x) if 32 <= x < 127 else "."
                                             for x in buf[5:37]),
    }


jd_a = analyse(jd)
jd_a["file"] = "23701JD60B.bin (reference input)"
jd_a["abs_path_in_zip"] = ""
rows = [jd_a]

with zipfile.ZipFile(ZIP) as z:
    for info in z.infolist():
        buf = z.read(info.filename)
        r = analyse(buf)
        r["file"] = info.filename.replace("\r", "")
        r["abs_path_in_zip"] = info.filename.replace("\r", "")
        rows.append(r)

# Structural similarity score against the JD60B input:
# 4 points exact 60-byte framing at >=90% of bytes, 3 points same length rule
# and checksum over >=90% of the file, 2 points shared 4-byte header field,
# 1 point shared token. Only the measured parts count.
for r in rows:
    score = 0
    reasons = []
    if r["pct_file_covered"] >= 90:
        score += 3
        reasons.append("length+checksum walk over %.1f%% of file" % r["pct_file_covered"])
    if r["records_len_60"]:
        score += 4
        reasons.append("%d records of length 60" % r["records_len_60"])
    if r["tag_15f13482_count"]:
        score += 2
        reasons.append("JD60B header field present %d times" % r["tag_15f13482_count"])
    if r["first_5_bytes_hex"] == jd_a["first_5_bytes_hex"]:
        score += 1
        reasons.append("same 5-byte file start")
    if r["records_validated"] >= 1:
        score += 2
        reasons.append("%d record(s) at the file start obey the same length rule and sum checksum"
                       % r["records_validated"])
    r["structural_similarity_score"] = score
    r["similarity_reasons"] = "; ".join(reasons) if reasons else "no shared structural rule found"

rows.sort(key=lambda r: (-r["structural_similarity_score"], -r["pct_file_covered"], r["file"]))

with (OUTDIR / "cross_file_comparison.tsv").open("w", encoding="utf-8", newline="\n") as f:
    f.write("file\tabs_path_in_zip\tsize_bytes\tsha256\tmd5\trecords_validated\t"
            "bytes_validated\tpct_file_covered\twalk_complete\tstopped_at\t"
            "records_len_60\tdistinct_lengths\ttag_15f13482_count\tzero_bytes\t"
            "ff_bytes\tfirst_record_field_hex\tstructural_similarity_score\t"
            "similarity_reasons\n")
    for r in rows:
        f.write("%s\t%s\t%d\t%s\t%s\t%d\t%d\t%.3f\t%s\t%s\t%d\t%d\t%d\t%d\t%d\t%s\t%d\t%s\n" % (
            r["file"], r["abs_path_in_zip"], r["size_bytes"], r["sha256"], r["md5"],
            r["records_validated"], r["bytes_validated"], r["pct_file_covered"],
            "yes" if r["walk_complete"] else "no",
            (r["stopped_at"] or {}).get("reason", ""), r["records_len_60"],
            r["distinct_lengths"], r["tag_15f13482_count"], r["zero_bytes"],
            r["ff_bytes"], r["first_record_field_hex"], r["structural_similarity_score"],
            r["similarity_reasons"]))

summary = {
    "archive": str(ZIP),
    "archive_sha256": hashlib.sha256(ZIP.read_bytes()).hexdigest(),
    "dat_files_examined": len(rows) - 1,
    "files_with_walk_over_90pct": sum(1 for r in rows[1:] if r["pct_file_covered"] >= 90),
    "files_with_60_byte_records": sum(1 for r in rows[1:] if r["records_len_60"]),
    "files_with_tag_15f13482": sum(1 for r in rows[1:] if r["tag_15f13482_count"]),
    "files_with_same_first_record_field": sum(
        1 for r in rows[1:] if r["first_record_field_hex"] == jd_a["first_record_field_hex"]),
    "files_with_token_JD60B": sum(1 for r in rows[1:] if r["tokens"]["JD60B"]),
    "first_record_field_values": {"%s" % r["file"]: r["first_record_field_hex"] for r in rows[:6]},
    "rows": rows,
}
(RAW / "cross_file_comparison.json").write_text(json.dumps(summary, indent=1) + "\n",
                                                encoding="utf-8")
print(json.dumps({k: v for k, v in summary.items() if k != "rows"}, indent=1))
for r in rows[:8]:
    print("%-34s size=%-9d walk=%.2f%% recs60=%-5d tag=%-3d score=%d %s" % (
        r["file"], r["size_bytes"], r["pct_file_covered"], r["records_len_60"],
        r["tag_15f13482_count"], r["structural_similarity_score"],
        (r["stopped_at"] or {}).get("reason", "")))
