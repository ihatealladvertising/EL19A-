"""Task 2 - address-indexed map of the two decrypted EM43A images.

Reads the preserved decrypted images in out/ (never rewrites them) and
produces:
  * identities (SHA-256, length),
  * long constant-byte runs (0xFF / 0x00 / any other single value),
  * a 4 KiB-block classification map,
  * stock vs tuned difference ranges,
  * location of the Osiris 'UPRV...OSRS' signature block.

Usage: python rom_map.py [--json FINDINGS/T2_map.json]
"""
import hashlib
import json
import os
import sys
from collections import Counter

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
STOCK = os.path.join(_HERE, "EM43A Back To Stock.OsirisROM.romdata.bin")
TUNED = os.path.join(_HERE, "EM43A.OsirisROM.romdata.bin")

BLK = 0x1000
MIN_RUN = 0x100


def sha(b):
    return hashlib.sha256(b).hexdigest()


def runs_of(arr, min_len):
    """(start, end_exclusive, value) for maximal constant-byte runs."""
    if len(arr) == 0:
        return []
    change = np.nonzero(np.diff(arr.astype(np.int16)))[0]
    starts = np.concatenate(([0], change + 1))
    ends = np.concatenate((change + 1, [len(arr)]))
    out = []
    for s, e in zip(starts, ends):
        if e - s >= min_len:
            out.append((int(s), int(e), int(arr[s])))
    return out


def block_kind(b):
    u = np.unique(b)
    if len(u) == 1:
        return "FF" if u[0] == 0xFF else ("00" if u[0] == 0 else "fill%02X" % u[0])
    if len(u) <= 8:
        return "sparse%d" % len(u)
    h = np.bincount(b, minlength=256).astype(np.float64) / len(b)
    h = h[h > 0]
    ent = float(-(h * np.log2(h)).sum())
    return "data%.1f" % ent


def entropy(b):
    h = np.bincount(b, minlength=256).astype(np.float64) / len(b)
    h = h[h > 0]
    return float(-(h * np.log2(h)).sum())


def diff_ranges(a, b, gap=16):
    """Contiguous differing ranges, merging gaps <= `gap` bytes."""
    d = np.nonzero(a != b)[0]
    if len(d) == 0:
        return []
    out = []
    s = prev = int(d[0])
    cnt = 1
    for x in d[1:]:
        x = int(x)
        if x - prev <= gap:
            prev = x
            cnt += 1
        else:
            out.append((s, prev + 1, cnt))
            s = prev = x
            cnt = 1
    out.append((s, prev + 1, cnt))
    return out


def sig_search(d):
    hits = []
    for pat in (b"UPRV", b"OSRS", b"Osiris", b"UpRev"):
        i = 0
        while True:
            i = d.find(pat, i)
            if i < 0:
                break
            hits.append((i, pat.decode("latin-1")))
            i += 1
    return hits


def map_one(name, d):
    arr = np.frombuffer(d, np.uint8)
    n = len(arr)
    cnt = Counter(d)
    # constant runs, merged by value adjacency
    runs = runs_of(arr, MIN_RUN)
    # block classes
    blocks = []
    for off in range(0, n, BLK):
        kind = block_kind(arr[off:off + BLK])
        blocks.append((off, kind))
    # collapse consecutive same-kind blocks
    merged = []
    for off, kind in blocks:
        if merged and merged[-1][2] == kind and merged[-1][1] == off:
            merged[-1][1] = off + BLK
        else:
            merged.append([off, off + BLK, kind])
    print("=" * 76)
    print(name, "len=%d (%#x) sha256=%s" % (n, n, sha(d)))
    print("  byte census: FF=%d (%.1f%%)  00=%d (%.1f%%)  other=%d" % (
        cnt.get(0xFF, 0), 100.0 * cnt.get(0xFF, 0) / n,
        cnt.get(0, 0), 100.0 * cnt.get(0, 0) / n,
        n - cnt.get(0xFF, 0) - cnt.get(0, 0)))
    print("  constant-byte runs >= %#x: %d" % (MIN_RUN, len(runs)))
    print("  %-10s %-10s %-8s %s" % ("start", "end", "len", "value"))
    for s, e, v in runs:
        if e - s >= 0x400 or v in (0xFF, 0x00):
            print("  0x%06X  0x%06X  %-8d %#04x%s" % (s, e, e - s, v,
                  "   <-- erased" if v == 0xFF else ""))
    print("  block map (4 KiB granularity, %d merged spans):" % len(merged))
    for s, e, kind in merged:
        print("  0x%06X-0x%06X %8d  %s" % (s, e, e - s, kind))
    sig = sig_search(d)
    if sig:
        print("  Osiris signature markers:")
        for off, pat in sig:
            print("    %-6s at 0x%06X  block=%s" % (pat, off,
                  d[off:off + 32].hex()))
    return dict(name=name, len=n, sha256=sha(d),
                byte_census={"ff": cnt.get(0xFF, 0), "zero": cnt.get(0, 0)},
                runs=[{"start": s, "end": e, "value": v} for s, e, v in runs],
                blocks=[{"start": s, "end": e, "kind": k} for s, e, k in merged],
                signature=[{"offset": o, "tag": p} for o, p in sig])


def main():
    a = open(STOCK, "rb").read()
    b = open(TUNED, "rb").read()
    rep = {"stock": map_one("STOCK (Back To Stock)", a),
           "tuned": map_one("TUNED (EM43A)", b)}
    assert len(a) == len(b)
    arr_a = np.frombuffer(a, np.uint8)
    arr_b = np.frombuffer(b, np.uint8)
    rd = diff_ranges(arr_a, arr_b)
    ndiff = int((arr_a != arr_b).sum())
    print("\n" + "=" * 76)
    print("STOCK vs TUNED: %d differing bytes, %d merged ranges (gap<=16)"
          % (ndiff, len(rd)))
    print("  %-10s %-10s %-8s %-7s %-8s %s" %
          ("start", "end", "len", "changed", "ratio", "context"))
    rows = []
    for s, e, c in rd:
        # context of the region in both images
        ctx = "stock=%s tuned=%s" % (
            block_kind(arr_a[s:e]) if e - s <= 0x2000 else "big",
            block_kind(arr_b[s:e]) if e - s <= 0x2000 else "big")
        stock_erase = bool((arr_a[s:e] == 0xFF).all())
        tuned_erase = bool((arr_b[s:e] == 0xFF).all())
        tag = []
        if stock_erase:
            tag.append("STOCK_ALL_FF")
        if tuned_erase:
            tag.append("TUNED_ALL_FF")
        print("  0x%06X  0x%06X  %-8d %-7d %6.1f%%  %s %s" %
              (s, e, e - s, c, 100.0 * c / (e - s), ctx, " ".join(tag)))
        rows.append(dict(start=s, end=e, changed=c,
                         stock_all_ff=stock_erase, tuned_all_ff=tuned_erase,
                         stock_entropy=round(entropy(arr_a[s:e]), 3),
                         tuned_entropy=round(entropy(arr_b[s:e]), 3)))
    # where is the first/last difference
    if rd:
        print("  first diff 0x%06X  last diff 0x%06X" % (rd[0][0], rd[-1][1] - 1))
    rep["diff"] = {"count": ndiff, "ranges": rows}
    if "--json" in sys.argv:
        p = sys.argv[sys.argv.index("--json") + 1]
        json.dump(rep, open(p, "w"), indent=1)
        print("wrote", p)


if __name__ == "__main__":
    main()
