#!/usr/bin/env python3
"""WO90288 Phase 3-5 step 1: full-corpus CF48D identity search (streaming).

Reads EVIDENCE/REPROGRAMMING_CORPUS_DISCOVERY/repro_metadata_records.tsv.gz
(verified SHA-256 41A72D02...CA708, 5,201,014 records) and searches every
record for:
  * 31 identity/context specific anchor tokens (substring in field, classified
    exact_value / token_boundary / substring) -- includes primary tokens
    CF48D, 1CF48D, 6GIZ7N4, CF40A searched independently;
  * 1 derived token: FID 6ZV5UN11 extracted independently from EVIDENCE/CF48D.bin
    with tools/sh705x_rom_loader.py:parse_nissan_metadata (not an anchor row);
  * 12 generic anchor tokens searched as exact whole-field values only
    (prefilter: exact JSON-string pattern in the raw corpus line, then verified
    on the parsed field).

All 43 anchor rows from CF48D_SEARCH_ANCHORS.tsv are retained with their
original token_type / exact_or_inferred classification.

Outputs (deliverable root):
  repro_cf48d_full_corpus_hits.tsv.gz
Scratch (not committed as evidence):
  scratch/phase345_token_counts.json
  scratch/phase345_identity_hit_records.tsv.gz  (full parsed fields for
      identity-tier hit records only, for relationship/DAT resolution)

Read-only w.r.t. all inputs. No DAT decode in this step.
"""
import csv
import gzip
import hashlib
import io
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"E:\Nissan Consult\ReproProgramming")
OUT = ROOT / "EVIDENCE" / "REPROGRAMMING_CORPUS_DISCOVERY"
SCRATCH = OUT / "scratch"
CORPUS = OUT / "repro_metadata_records.tsv.gz"
ANCHORS = ROOT / "CF48D_SEARCH_ANCHORS.tsv"
HITS_OUT = OUT / "repro_cf48d_full_corpus_hits.tsv.gz"
COUNTS_OUT = SCRATCH / "phase345_token_counts.json"
IDENTITY_RECORDS_OUT = SCRATCH / "phase345_identity_hit_records.tsv.gz"

EXPECTED_CORPUS_SHA256 = "41A72D02E0E676A3700E620D6F62564E94C1CD37E6603AE72343D073B92CA708"
EXPECTED_RECORDS = 5201014

PRIMARY_TOKENS = ["CF48D", "1CF48D", "6GIZ7N4", "CF40A"]
# context-specific anchor tokens: substring search, but not identity evidence alone
CONTEXT_TOKENS = {"350Z", "SH7058", "VQ35DE"}
# generic anchor tokens: exact whole-field value only
GENERIC_TOKENS = {t.upper() for t in
                  ["2401", "2006", "USDM", "Nissan", "Touring", "AT", "Big",
                   "Nisprog", "1024kb", "Pytrex", "v1.0", "1048576"]}
# derived (not an anchor row): FID independently extracted from reference BIN
DERIVED = {"6ZV5UN11": ("fid_derived_from_reference_bin",
                       "tools/sh705x_rom_loader.py:parse_nissan_metadata(EVIDENCE/CF48D.bin) fid=6ZV5UN11 fid_addr=16740 cpu=SH705823N loader=LOADER60",
                       "derived")}

MAX_RAW = 4000


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def esc(v: str) -> str:
    # TSV-safe escaping only; backslashes are literal (paths must stay exact)
    return v.replace("\t", "\\t").replace("\r", "\\r").replace("\n", "\\n")


def main() -> int:
    t0 = time.time()
    started = datetime.now(timezone.utc).isoformat()
    print(f"[{started}] verifying corpus hash ...", flush=True)
    corpus_sha = sha256_file(CORPUS)
    print("corpus sha256:", corpus_sha, "match:", corpus_sha == EXPECTED_CORPUS_SHA256, flush=True)
    if corpus_sha != EXPECTED_CORPUS_SHA256:
        print("HASH MISMATCH - STOP", file=sys.stderr)
        return 2

    # anchor metadata (original classifications preserved)
    anchors = {}  # UPPER token -> (display token, token_type, classification, source_file, source_location, notes)
    with open(ANCHORS, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            anchors[row["token"].upper()] = (row["token"], row["token_type"],
                                             row["exact_or_inferred"], row["source_file"],
                                             row["source_location"], row["notes"])
    assert len(anchors) == 43, len(anchors)
    for tok, (tt, loc, cls) in DERIVED.items():
        anchors[tok] = (tok, tt, cls, "EVIDENCE/CF48D.bin", loc, "derived from reference binary; searched as supplementary token")

    identity_tokens = []   # (upper, display)
    context_tokens = []
    generic_tokens = []
    derived_tokens = []
    for up, meta in anchors.items():
        if up in DERIVED:
            derived_tokens.append(up)
        elif up in GENERIC_TOKENS:
            generic_tokens.append(up)
        elif up in CONTEXT_TOKENS:
            context_tokens.append(up)
        else:
            identity_tokens.append(up)
    partition = identity_tokens + context_tokens + generic_tokens + derived_tokens
    assert sorted(partition) == sorted(anchors.keys()), (set(anchors) ^ set(partition))
    print(f"tokens: identity={len(identity_tokens)} context={len(context_tokens)} "
          f"generic_exact={len(generic_tokens)} derived={len(derived_tokens)} total={len(partition)}", flush=True)

    boundary_res = {up: re.compile(r"(?<![A-Z0-9])" + re.escape(up) + r"(?![A-Z0-9])")
                    for up in identity_tokens + context_tokens + derived_tokens}
    generic_patterns = {up: ('""' + up + '""').encode() for up in generic_tokens}
    prefilter_specific = [up.encode() for up in identity_tokens + context_tokens + derived_tokens]
    prefilter_generic = list(generic_patterns.values())

    def tier(up):
        if up in DERIVED:
            return "derived_fid_specific"
        if up in GENERIC_TOKENS:
            return "generic_anchor_exact_only"
        if up in CONTEXT_TOKENS:
            return "context_specific"
        return "identity_specific"

    def match_type(up, val_upper):
        if val_upper.strip() == up:
            return "exact_value"
        if boundary_res[up].search(val_upper):
            return "token_boundary"
        return "substring"

    counts = {}  # up -> dict
    def newcount(up):
        return {"token_display": anchors[up][0], "token_type": anchors[up][1],
                "classification": anchors[up][2], "search_tier": tier(up),
                "primary_identity_token": up in PRIMARY_TOKENS,
                "hit_rows": 0, "exact_value_rows": 0, "token_boundary_rows": 0,
                "substring_rows": 0, "records": 0, "sources": set()}
    for up in partition:
        counts[up] = newcount(up)

    hit_fields = ["hit_id", "source_path", "rel_path", "source_sha256",
                  "corpus_record_index", "source_row_number", "header_name",
                  "field_index", "raw_value", "raw_value_truncated_in_output",
                  "matched_token", "token_type", "token_classification",
                  "primary_identity_token", "search_tier", "match_type",
                  "associated_filename", "record_malformed"]
    ident_fields = ["source_path", "rel_path", "source_sha256", "corpus_record_index",
                    "source_row_number", "headers_json", "raw_values_json",
                    "malformed", "matched_identity_tokens"]

    total_records = 0
    uncompressed = 0
    any_specific_records = 0
    identity_records = 0
    generic_records = 0
    parse_failures = 0
    hit_id = 0
    identity_sources = set()

    with gzip.open(CORPUS, "rb") as fin, \
         gzip.open(HITS_OUT, "wt", encoding="utf-8", newline="") as fhout, \
         gzip.open(IDENTITY_RECORDS_OUT, "wt", encoding="utf-8", newline="") as fiout:
        hw = csv.DictWriter(fhout, fieldnames=hit_fields, delimiter="\t", lineterminator="\n")
        hw.writeheader()
        iw = csv.DictWriter(fiout, fieldnames=ident_fields, delimiter="\t", lineterminator="\n")
        iw.writeheader()
        header = fin.readline()
        uncompressed += len(header)
        for raw_line in fin:
            total_records += 1
            uncompressed += len(raw_line)
            u = raw_line.upper()
            spec_hits_pre = [t.decode() for t in prefilter_specific if t in u]
            gen_pre = [up for up, pat in generic_patterns.items() if pat in u]
            if not spec_hits_pre and not gen_pre:
                continue
            if spec_hits_pre:
                any_specific_records += 1
            # parse corpus TSV line
            try:
                cols = next(csv.reader(io.StringIO(raw_line.decode("utf-8", "replace")), delimiter="\t"))
            except Exception:
                cols = None
            parsed_ok = False
            if cols is not None and len(cols) >= 8:
                try:
                    headers = json.loads(cols[4])
                    values = json.loads(cols[5])
                    parsed_ok = True
                except Exception:
                    parsed_ok = False
            if not parsed_ok:
                # fallback: preserve a snippet hit so the record is not silently lost
                parse_failures += 1
                line_text = raw_line.decode("utf-8", "replace")
                parts = line_text.rstrip("\r\n").split("\t")
                src_p = parts[0] if len(parts) > 0 else ""
                rel_p = parts[1] if len(parts) > 1 else ""
                src_sha = parts[2] if len(parts) > 2 else ""
                row_no = parts[3] if len(parts) > 3 else ""
                toks_here = list(spec_hits_pre) + list(gen_pre)
                for up in toks_here:
                    hit_id += 1
                    c = counts[up]
                    c["hit_rows"] += 1
                    c["substring_rows"] = c.get("substring_rows", 0) + 1
                    pos = line_text.upper().find(up)
                    snippet = line_text[max(0, pos - 200): pos + 2000] if pos >= 0 else line_text[:MAX_RAW]
                    hw.writerow({
                        "hit_id": f"H{hit_id:07d}",
                        "source_path": esc(src_p), "rel_path": esc(rel_p),
                        "source_sha256": src_sha, "corpus_record_index": total_records,
                        "source_row_number": row_no, "header_name": "__unparsed_corpus_line__",
                        "field_index": -2, "raw_value": esc(snippet[:MAX_RAW]),
                        "raw_value_truncated_in_output": str(len(snippet) > MAX_RAW),
                        "matched_token": anchors[up][0], "token_type": anchors[up][1],
                        "token_classification": anchors[up][2],
                        "primary_identity_token": str(up in PRIMARY_TOKENS),
                        "search_tier": tier(up), "match_type": "substring",
                        "associated_filename": esc(Path(rel_p.replace("\\", "/")).name),
                        "record_malformed": "",
                    })
                    c["records"] += 1
                    c["sources"].add(rel_p)
                continue
            source_path, rel_path, source_sha, row_number = cols[0], cols[1], cols[2], cols[3]
            if not isinstance(headers, list):
                headers = [str(headers)]
            if not isinstance(values, list):
                values = [values]
            malformed = cols[6]
            fields = []  # (header_name, field_index, value_str)
            for idx, v in enumerate(values):
                s = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
                hname = str(headers[idx]) if idx < len(headers) else ""
                fields.append((hname, idx, s))
            fields.append(("__rel_path__", -1, rel_path))

            record_tokens = set()
            record_identity_tokens = set()
            rows_this_record = []
            for up in spec_hits_pre:
                for hname, idx, s in fields:
                    su = s.upper()
                    if up not in su:
                        continue
                    mt = match_type(up, su)
                    rows_this_record.append((up, hname, idx, s, mt))
                    record_tokens.add(up)
                    if tier(up) in ("identity_specific", "derived_fid_specific"):
                        record_identity_tokens.add(up)
            for up in gen_pre:
                for hname, idx, s in fields:
                    if s.strip().upper() == up:
                        rows_this_record.append((up, hname, idx, s, "exact_value"))
                        record_tokens.add(up)
            if not rows_this_record:
                continue
            if gen_pre and any(tier(t) == "generic_anchor_exact_only" for t in record_tokens):
                generic_records += 1
            for up, hname, idx, s, mt in rows_this_record:
                hit_id += 1
                c = counts[up]
                c["hit_rows"] += 1
                c[mt + "_rows"] = c.get(mt + "_rows", 0) + 1
                trunc = len(s) > MAX_RAW
                hw.writerow({
                    "hit_id": f"H{hit_id:07d}",
                    "source_path": esc(source_path), "rel_path": esc(rel_path),
                    "source_sha256": source_sha, "corpus_record_index": total_records,
                    "source_row_number": row_number, "header_name": esc(hname),
                    "field_index": idx, "raw_value": esc(s[:MAX_RAW]),
                    "raw_value_truncated_in_output": str(trunc),
                    "matched_token": anchors[up][0], "token_type": anchors[up][1],
                    "token_classification": anchors[up][2],
                    "primary_identity_token": str(up in PRIMARY_TOKENS),
                    "search_tier": tier(up), "match_type": mt,
                    "associated_filename": esc(Path(rel_path.replace("\\", "/")).name),
                    "record_malformed": malformed,
                })
            for up in record_tokens:
                counts[up]["records"] += 1
                counts[up]["sources"].add(rel_path)
            if record_identity_tokens:
                identity_records += 1
                identity_sources.add(rel_path)
                iw.writerow({
                    "source_path": source_path, "rel_path": rel_path,
                    "source_sha256": source_sha, "corpus_record_index": total_records,
                    "source_row_number": row_number,
                    "headers_json": json.dumps(headers, ensure_ascii=False),
                    "raw_values_json": json.dumps(values, ensure_ascii=False),
                    "malformed": malformed,
                    "matched_identity_tokens": ";".join(sorted(record_identity_tokens)),
                })
            if total_records % 1000000 == 0:
                print(f"  {total_records} records, {hit_id} hit rows, {time.time()-t0:.1f}s", flush=True)

    for up, c in counts.items():
        c["sources"] = len(c["sources"])
    summary = {
        "script": "scratch/phase345_fullcorpus_search.py",
        "script_version": "1.0.2",
        "started_utc": started,
        "finished_utc": datetime.now(timezone.utc).isoformat(),
        "invocation": "python scratch/phase345_fullcorpus_search.py",
        "corpus_path": str(CORPUS),
        "corpus_sha256": corpus_sha,
        "corpus_sha256_expected": EXPECTED_CORPUS_SHA256,
        "corpus_sha256_match": corpus_sha == EXPECTED_CORPUS_SHA256,
        "corpus_compressed_bytes": CORPUS.stat().st_size,
        "corpus_uncompressed_bytes_incl_header": uncompressed,
        "corpus_header": header.decode("utf-8", "replace").rstrip("\r\n"),
        "total_records_searched": total_records,
        "expected_records": EXPECTED_RECORDS,
        "records_match": total_records == EXPECTED_RECORDS,
        "records_with_any_specific_token": any_specific_records,
        "records_with_identity_or_derived_token": identity_records,
        "identity_sources": len(identity_sources),
        "records_with_generic_exact_token": generic_records,
        "parse_failures_on_prefiltered_lines": parse_failures,
        "total_hit_rows": hit_id,
        "hits_output": str(HITS_OUT),
        "hits_sha256": sha256_file(HITS_OUT),
        "hits_bytes": HITS_OUT.stat().st_size,
        "identity_records_scratch": str(IDENTITY_RECORDS_OUT),
        "identity_records_scratch_sha256": sha256_file(IDENTITY_RECORDS_OUT),
        "token_counts": counts,
        "elapsed_seconds": round(time.time() - t0, 1),
    }
    COUNTS_OUT.write_text(json.dumps(summary, indent=1, sort_keys=True), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in
                      ["total_records_searched", "corpus_uncompressed_bytes_incl_header",
                       "records_with_any_specific_token", "records_with_identity_or_derived_token",
                       "total_hit_rows", "parse_failures_on_prefiltered_lines", "elapsed_seconds"]}, indent=1))
    for up in PRIMARY_TOKENS + ["6ZV5UN11"]:
        c = counts[up]
        print(up, "rows=", c["hit_rows"], "records=", c["records"], "sources=", c["sources"],
              "exact=", c["exact_value_rows"], "boundary=", c["token_boundary_rows"], "substring=", c["substring_rows"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
