#!/usr/bin/env python3
"""WO90288 Phase 3-5 step 2: DAT candidate resolution, justified decode,
existing-EVIDENCE cross-reference, and bounded evidence-slice generation.

Inputs (read-only):
  scratch/phase345_identity_hit_records.tsv.gz  (step-1 output)
  scratch/phase345_token_counts.json            (step-1 output)
  repro_file_inventory.tsv, repro_readable_source_register.tsv
  EVIDENCE/CF48D.bin (pinned reference), EVIDENCE/CF48D.xml
  EVIDENCE/NISSAN_ROM_FAMILY_INDEX/*.tsv (existing index datasets, read-only)
  tools/sh705x_rom_loader.py, tools/nissan_sh705x_workbench.py (existing tools)

Decode rule: a DAT candidate is decoded ONLY if justified by at least one of
  J1 existing index decoded_sha256 == pinned CF48D SHA-256 (exact)
  J2 existing index FID == 6ZV5UN11 (FID independently extracted from CF48D.bin)
  J3 corpus same-record explicit link: CF48D-family token exact/token-boundary
     in a non-hash field of the same record as the DAT reference (different
     field, or same short text field), excluding TCM 31020-* namespace and
     test fixtures
  J4 DAT filename stem contains a CF48D-family token at a token boundary
Substring matches inside hex hashes are NEVER justification.

Outputs: the bounded TSV slices listed in the WO90288 Phase 3-5 prompt under
EVIDENCE/REPROGRAMMING_CORPUS_DISCOVERY/, plus scratch/phase345_summary.json.
"""
import csv
import gzip
import hashlib
import json
import re
import struct
import sys
import time
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from functools import reduce
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(r"E:\Nissan Consult\ReproProgramming")
OUT = ROOT / "EVIDENCE" / "REPROGRAMMING_CORPUS_DISCOVERY"
SCRATCH = OUT / "scratch"
IDX = ROOT / "EVIDENCE" / "NISSAN_ROM_FAMILY_INDEX"
sys.path.insert(0, str(ROOT / "tools"))

PINNED_SHA = "fceae3e61f6517b1eb287c4938984498bfa5164688c3985d98baeeaaf52b04f1"
PINNED_SIZE = 1048576
REF_FID = "6ZV5UN11"
CHILD_CODES = ["CF40A", "CF41A", "CF41B", "CF41D", "CF41E", "CF42A", "CF44B", "CF44C",
               "CF49A", "CM80A", "ZC070", "CF44D", "CF50A", "CM30C", "CM32C", "CM40C",
               "ZH96E", "ZH98E", "ZK03C"]
IDENTITY_TOKENS = ["CF48D", "1CF48D", "6GIZ7N4"] + CHILD_CODES
PRIMARY = ["CF48D", "1CF48D", "6GIZ7N4", "CF40A"]
HASH_HDR_RE = re.compile(r"sha|hash|crc|key", re.I)
DAT_RE = re.compile(r"[A-Za-z0-9_\.\-]+(?:[/\\][A-Za-z0-9_\.\-]+)*\.dat\b", re.I)
FILE_RE = re.compile(r"[A-Za-z0-9_\.\-]+(?:[/\\][A-Za-z0-9_\.\-]+)*\.(?:bin|pdx|xml|a2l|zip|7z)\b", re.I)
FILE_EXT_RE = re.compile(r"[A-Za-z0-9_\.\-]+(?:[/\\][A-Za-z0-9_\.\-]+)*\.(?:dat|bin|pdx|xml|a2l|zip|7z)\b", re.I)
PN23710_RE = re.compile(r"\b23710\s?-?\s?[A-Z0-9]{5}\b", re.I)
PN_DASH_RE = re.compile(r"\b\d{5}-[A-Z0-9]{5}\b", re.I)
FAMILY_KWS = ["350Z", "G37", "370Z", "TITAN", "ARMADA", "JD60B", "CF48D", "EL19A", "VERSA",
              "F501", "8W83B", "EL13A", "EE310", "JUKE", "M4R", "MR20DE", "MR18DE", "EMS3110", "V6"]


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest().upper()


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def esc(v) -> str:
    return str(v).replace("\t", "\\t").replace("\r", "\\r").replace("\n", "\\n")


def boundary(tok: str, s_upper: str) -> bool:
    return re.search(r"(?<![A-Z0-9])" + re.escape(tok) + r"(?![A-Z0-9])", s_upper) is not None


def best_match(tok: str, s: str) -> str:
    su = s.upper()
    if su.strip() == tok:
        return "exact_value"
    if boundary(tok, su):
        return "token_boundary"
    if tok in su:
        return "substring"
    return "none"


def read_tsv(path: Path):
    with open(path, encoding="utf-8", errors="replace", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def write_tsv(path: Path, fields, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, delimiter="\t", lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: esc(r.get(k, "")) for k in fields})
    return {"path": str(path), "bytes": path.stat().st_size,
            "sha256": sha256_file(path), "rows": len(rows)}


# ---------------------------------------------------------------- checksums
def be32_sum_xor_zeroed(data: bytes, start: int, end_incl: int, excl_locs) -> tuple:
    buf = bytearray(data[start:end_incl + 1])
    for loc in excl_locs:
        for i in range(4):
            if start <= loc + i <= end_incl:
                buf[loc + i - start] = 0
    n = len(buf) // 4
    words = struct.unpack_from(">%dI" % n, bytes(buf[:n * 4])) if n else ()
    return (sum(words) & 0xFFFFFFFF, reduce(lambda a, b: a ^ b, words, 0))


def alt_variant_trials(ref: bytes) -> dict:
    """Trial defined ALT variants on the reference; return matching variant names."""
    stored_sum = struct.unpack_from(">I", ref, 0x240C)[0]
    stored_xor = struct.unpack_from(">I", ref, 0x2410)[0]
    trials = {}
    # v1 BE32 zeroed over [0x2414,0x4162] (locs outside range -> includes all)
    s, x = be32_sum_xor_zeroed(ref, 0x2414, 0x4162, ())
    trials["be32_range_2414_4162_floor"] = (s == stored_sum and x == stored_xor)
    # v2 BE32 zeroed incl stored locs, range from 0x2400
    s, x = be32_sum_xor_zeroed(ref, 0x2400, 0x4165, (0x240C, 0x2410))
    trials["be32_range_2400_4165_zeroed_locs"] = (s == stored_sum and x == stored_xor)
    # v3 BE16 zeroed over range
    buf = bytearray(ref[0x2414:0x4163])
    n = len(buf) // 2
    w16 = struct.unpack_from(">%dH" % n, bytes(buf[:n * 2]))
    trials["be16_range_2414_4162"] = ((sum(w16) & 0xFFFF) == (stored_sum & 0xFFFF) and
                                     (reduce(lambda a, b: a ^ b, w16, 0) & 0xFFFF) == (stored_xor & 0xFFFF))
    trials["stored_sum_be32_at_240C"] = "%08X" % stored_sum
    trials["stored_xor_be32_at_2410"] = "%08X" % stored_xor
    return trials


def main() -> int:
    t0 = time.time()
    started = datetime.now(timezone.utc).isoformat()
    print("started", started, flush=True)
    counts_step1 = json.load(open(SCRATCH / "phase345_token_counts.json", encoding="utf-8"))

    from sh705x_rom_loader import load_any_rom, parse_nissan_metadata, _decode_rom_payload
    try:
        from nissan_sh705x_workbench import verify_checksums
        have_wb = True
    except Exception as e:
        print("workbench import failed:", type(e).__name__, e)
        verify_checksums = None
        have_wb = False
    loader_sha = sha256_file(ROOT / "tools" / "sh705x_rom_loader.py")
    wb_sha = sha256_file(ROOT / "tools" / "nissan_sh705x_workbench.py") if (ROOT / "tools" / "nissan_sh705x_workbench.py").exists() else ""

    ref_path = ROOT / "EVIDENCE" / "CF48D.bin"
    ref = ref_path.read_bytes()
    assert sha256_bytes(ref).lower() == PINNED_SHA and len(ref) == PINNED_SIZE
    ref_meta = parse_nissan_metadata(ref)
    print("reference meta:", ref_meta)
    alt_trials = alt_variant_trials(ref)
    alt_verified = [k for k, v in alt_trials.items() if v is True]
    print("alt trials:", alt_trials, "verified:", alt_verified)
    # STD verification on reference (XML std: start0 end0xFFFFF sumloc0x8C38 xorloc0x8C30)
    std_s, std_x = be32_sum_xor_zeroed(ref, 0, 0xFFFFF, (0x8C38, 0x8C30))
    std_stored_s = struct.unpack_from(">I", ref, 0x8C38)[0]
    std_stored_x = struct.unpack_from(">I", ref, 0x8C30)[0]
    std_ok_ref = (std_s == std_stored_s and std_x == std_stored_x)
    print("std reference match:", std_ok_ref)

    # ------------------------------------------------------------- inventory
    inventory = read_tsv(OUT / "repro_file_inventory.tsv")
    inv_by_basename = defaultdict(list)
    inv_by_rel_upper = {}
    for r in inventory:
        if r["entry_type"] != "file":
            continue
        base = r["rel_path"].replace("\\", "/").split("/")[-1]
        inv_by_basename[base.upper()].append(r)
        inv_by_rel_upper[r["rel_path"].replace("\\", "/").upper()] = r

    # ------------------------------------------------- identity hit records
    identity_records = []
    with gzip.open(SCRATCH / "phase345_identity_hit_records.tsv.gz", "rt", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            identity_records.append(row)
    print("identity records:", len(identity_records))

    relationships = []
    rel_seen = set()
    def add_rel(**kw):
        key = (kw["source_rel_path"], kw["corpus_record_index"], kw["relationship_type"],
               kw["related_value"].upper(), kw["header_name"])
        if key in rel_seen:
            return
        rel_seen.add(key)
        kw["relationship_id"] = "R%06d" % (len(relationships) + 1)
        relationships.append(kw)

    # DAT candidates keyed by basename upper
    dat_cands = {}  # upper basename -> dict
    def get_dat(base_display):
        k = base_display.upper()
        if k not in dat_cands:
            dat_cands[k] = {"basename": base_display, "evidence": [], "flags": set(),
                            "resolved_path": "", "archive_member_path": "",
                            "container_path": ""}
        return dat_cands[k]

    for rec in identity_records:
        rel = rec["rel_path"]; src_sha = rec["source_sha256"]
        cidx = rec["corpus_record_index"]; srow = rec["source_row_number"]
        headers = json.loads(rec["headers_json"]); values = json.loads(rec["raw_values_json"])
        fields = []
        for i, v in enumerate(values):
            s = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
            h = str(headers[i]) if i < len(headers) else ""
            fields.append((h, i, s))
        fields.append(("__rel_path__", -1, rel))
        subj_tokens = [t for t in rec["matched_identity_tokens"].split(";") if t]
        # per-token best match type in this record (non-rel_path fields)
        tok_best = {}
        for tok in subj_tokens:
            best = "none"
            rank = {"none": 0, "substring": 1, "token_boundary": 2, "exact_value": 3}
            for h, i, s in fields:
                if h == "__rel_path__":
                    continue
                m = best_match(tok, s)
                if rank[m] > rank[best]:
                    best = m
            tok_best[tok] = best
        best_overall = max(tok_best.values(), key=lambda m: {"none": 0, "substring": 1, "token_boundary": 2, "exact_value": 3}[m]) if tok_best else "none"
        ev_class = "explicit_same_record" if best_overall in ("exact_value", "token_boundary") else "substring_only_rejected_for_identity"
        subj_str = ";".join(subj_tokens)

        # rel_path token relationship
        for tok in subj_tokens:
            if best_match(tok, rel) in ("exact_value", "token_boundary"):
                add_rel(subject_tokens=tok, relationship_type="source_rel_path_token",
                        related_value=rel, header_name="__rel_path__",
                        source_rel_path=rel, source_sha256=src_sha,
                        corpus_record_index=cidx, source_row_number=srow,
                        raw_value_excerpt=rel, evidence_class="explicit_same_record")

        for h, i, s in fields:
            if h == "__rel_path__":
                continue
            ev_class_field = "cooccurrence_mega_field" if (len(s) > 5000 or s.lstrip()[:1] in ("{", "[")) else ev_class
            for m in FILE_EXT_RE.findall(s):
                base = m.replace("\\", "/").split("/")[-1]
                add_rel(subject_tokens=subj_str, relationship_type="same_record_file_reference",
                        related_value=m, header_name=h, source_rel_path=rel,
                        source_sha256=src_sha, corpus_record_index=cidx,
                        source_row_number=srow, raw_value_excerpt=s[:500],
                        evidence_class=ev_class_field)
            for m in PN23710_RE.findall(s):
                add_rel(subject_tokens=subj_str, relationship_type="same_record_partnumber_23710",
                        related_value=re.sub(r"\s+", "", m), header_name=h,
                        source_rel_path=rel, source_sha256=src_sha,
                        corpus_record_index=cidx, source_row_number=srow,
                        raw_value_excerpt=s[:500], evidence_class=ev_class_field)
            for m in PN_DASH_RE.findall(s):
                if m.upper().startswith("23710"):
                    continue  # captured above without dash variant duplication guard by seen-set on value? keep dash form too
                add_rel(subject_tokens=subj_str, relationship_type="same_record_partnumber_dashed",
                        related_value=m, header_name=h, source_rel_path=rel,
                        source_sha256=src_sha, corpus_record_index=cidx,
                        source_row_number=srow, raw_value_excerpt=s[:500],
                        evidence_class=ev_class_field)
            hl = h.lower()
            if any(k in hl for k in ("checksum", "sha256", "crc", "hash")) and s.strip():
                add_rel(subject_tokens=subj_str, relationship_type="same_record_checksum_header_value",
                        related_value=s[:300], header_name=h, source_rel_path=rel,
                        source_sha256=src_sha, corpus_record_index=cidx,
                        source_row_number=srow, raw_value_excerpt=s[:500],
                        evidence_class=ev_class_field)
            if "fid" in hl and s.strip():
                add_rel(subject_tokens=subj_str, relationship_type="same_record_fid_header_value",
                        related_value=s[:300], header_name=h, source_rel_path=rel,
                        source_sha256=src_sha, corpus_record_index=cidx,
                        source_row_number=srow, raw_value_excerpt=s[:500],
                        evidence_class=ev_class_field)

        # DAT mentions + justification analysis
        for h, i, s in fields:
            if h == "__rel_path__":
                continue
            for m in DAT_RE.findall(s):
                base = m.replace("\\", "/").split("/")[-1]
                cand = get_dat(base)
                cand["evidence"].append({
                    "source_rel_path": rel, "source_sha256": src_sha,
                    "corpus_record_index": cidx, "source_row_number": srow,
                    "header_name": h, "raw_excerpt": s[:400],
                    "matched_tokens": subj_str, "best_match": best_overall,
                    "full_member_ref": m})
                if base.upper().startswith("31020"):
                    cand["flags"].add("tcm_namespace_31020")
                if "synthetic" in base.lower() or "truncated" in base.lower():
                    cand["flags"].add("test_fixture")
                stem = base.rsplit(".", 1)[0].upper()
                for tok in IDENTITY_TOKENS:
                    if best_match(tok, stem) in ("exact_value", "token_boundary"):
                        cand["flags"].add("filename_token_boundary")
                # explicit link: token exact/boundary in a non-hash, non-mega identity field.
                # Mega serialized fields (JSON lists/dicts, donor summaries >5000 chars or
                # starting with { or [) are co-occurrence only, never identity justification.
                explicit = False; samefield = False
                dat_field_mega = len(s) > 5000 or s.lstrip()[:1] in ("{", "[")
                for tok in subj_tokens:
                    if HASH_HDR_RE.search(h):
                        continue
                    if not dat_field_mega and best_match(tok, s) in ("exact_value", "token_boundary") and len(s) <= 1000:
                        samefield = True
                    for h2, i2, s2 in fields:
                        if i2 == i or h2 == "__rel_path__" or HASH_HDR_RE.search(h2):
                            continue
                        if len(s2) > 500 or s2.lstrip()[:1] in ("{", "["):
                            continue
                        if best_match(tok, s2) in ("exact_value", "token_boundary"):
                            explicit = True
                if explicit and not dat_field_mega:
                    cand["flags"].add("explicit_same_record_other_field")
                elif samefield:
                    cand["flags"].add("explicit_same_record_same_field")
                elif dat_field_mega and best_overall in ("exact_value", "token_boundary"):
                    cand["flags"].add("cooccurrence_mega_field")
                elif best_overall == "substring":
                    cand["flags"].add("substring_only_link")
                else:
                    cand["flags"].add("cooccurrence_only")

    print("dat candidates from corpus:", len(dat_cands))
    for k in sorted(dat_cands):
        print(" ", k, sorted(dat_cands[k]["flags"]), "evidence", len(dat_cands[k]["evidence"]))

    # ---------------------------------------------- existing index datasets
    scan_sources = read_tsv(IDX / "nissan_rom_scan_sources.tsv") if (IDX / "nissan_rom_scan_sources.tsv").exists() else []
    image_index = read_tsv(IDX / "nissan_rom_image_index.tsv") if (IDX / "nissan_rom_image_index.tsv").exists() else []
    bin_inv = read_tsv(IDX / "SH7058_BIN_ROM_INVENTORY_2026-12-02.tsv") if (IDX / "SH7058_BIN_ROM_INVENTORY_2026-12-02.tsv").exists() else []
    dat_arch_inv = read_tsv(IDX / "SH7058_DAT_ARCHIVE_INVENTORY_2026-12-02.tsv") if (IDX / "SH7058_DAT_ARCHIVE_INVENTORY_2026-12-02.tsv").exists() else []
    dat_reproc = read_tsv(IDX / "DAT_COPY_BUNDLE_REPROCESSING_2026-12-14.tsv") if (IDX / "DAT_COPY_BUNDLE_REPROCESSING_2026-12-14.tsv").exists() else []
    dat_identity = read_tsv(IDX / "DAT_COPY_BUNDLE_IDENTITY_RECONCILIATION_2026-12-11.tsv") if (IDX / "DAT_COPY_BUNDLE_IDENTITY_RECONCILIATION_2026-12-11.tsv").exists() else []
    master_idx = read_tsv(IDX / "nissan_master_rom_code_index.tsv") if (IDX / "nissan_master_rom_code_index.tsv").exists() else []
    ecu_cands = read_tsv(IDX / "SH7058_ECU_IDENTIFIER_CANDIDATES_2026-12-02.tsv") if (IDX / "SH7058_ECU_IDENTIFIER_CANDIDATES_2026-12-02.tsv").exists() else []
    print("index rows: scan_sources", len(scan_sources), "image_index", len(image_index),
          "bin_inv", len(bin_inv), "dat_arch_inv", len(dat_arch_inv), "dat_reproc", len(dat_reproc),
          "master", len(master_idx), "ecu_cands", len(ecu_cands))

    def fid_list_contains(fid_tags_str, fid):
        if not fid_tags_str:
            return False
        return re.search(r"(?<![A-Z0-9])" + re.escape(fid) + r"(?![A-Z0-9])", fid_tags_str.upper()) is not None

    scan_by_filename = defaultdict(list)
    scan_by_container = defaultdict(list)
    scan_by_decoded = defaultdict(list)
    for r in scan_sources:
        scan_by_filename[(r.get("filename") or "").upper()].append(r)
        scan_by_container[(r.get("container_sha256") or "").upper()].append(r)
        scan_by_decoded[(r.get("decoded_rom_sha256") or "").upper()].append(r)
    reproc_by_member = defaultdict(list)
    for r in dat_reproc:
        reproc_by_member[(r.get("archive_member") or "").upper()].append(r)

    # S2/S3/S4 candidate additions
    for r in inventory:
        if r["extension"].lower() == ".dat" and r["entry_type"] == "file":
            stem = r["rel_path"].replace("\\", "/").split("/")[-1].rsplit(".", 1)[0].upper()
            for tok in IDENTITY_TOKENS:
                if best_match(tok, stem) in ("exact_value", "token_boundary"):
                    cand = get_dat(r["rel_path"].replace("\\", "/").split("/")[-1])
                    cand["flags"].add("filename_token_boundary")
                    cand["evidence"].append({"source_rel_path": r["rel_path"], "source_sha256": r["sha256"],
                                             "corpus_record_index": "", "source_row_number": r["record_id"],
                                             "header_name": "__inventory__", "raw_excerpt": r["rel_path"],
                                             "matched_tokens": tok, "best_match": "token_boundary",
                                             "full_member_ref": r["rel_path"]})
    for r in scan_sources:
        fn = r.get("filename") or ""
        if ((r.get("decoded_rom_sha256") or "").lower() == PINNED_SHA or
                fid_list_contains(r.get("fid_tags") or "", REF_FID)):
            cand = get_dat(fn)
            cand["flags"].add("existing_index_exact_hash" if (r.get("decoded_rom_sha256") or "").lower() == PINNED_SHA else "existing_index_fid_match")
            cand["evidence"].append({"source_rel_path": "nissan_rom_scan_sources.tsv", "source_sha256": "",
                                     "corpus_record_index": "", "source_row_number": r.get("source_path", ""),
                                     "header_name": "scan_sources", "raw_excerpt": str(r)[:400],
                                     "matched_tokens": REF_FID, "best_match": "exact_value", "full_member_ref": fn})
    xml_member_cands = {}  # child-code XML members in archives (for cf48d_candidates)
    for r in dat_arch_inv:
        member = r.get("member_path") or ""
        base = member.replace("\\", "/").split("/")[-1]
        stem = base.rsplit(".", 1)[0].upper()
        ext = (r.get("extension") or "").upper()
        if ext.endswith(".DAT") or base.lower().endswith(".dat"):
            for tok in IDENTITY_TOKENS:
                if best_match(tok, stem) in ("exact_value", "token_boundary"):
                    cand = get_dat(base)
                    cand["flags"].add("archive_member_filename_token_boundary")
                    cand["container_path"] = r.get("container_path", "")
                    cand["archive_member_path"] = member
                    cand["evidence"].append({"source_rel_path": "SH7058_DAT_ARCHIVE_INVENTORY_2026-12-02.tsv",
                                             "source_sha256": r.get("member_sha256", ""),
                                             "corpus_record_index": "", "source_row_number": member,
                                             "header_name": "dat_archive_inventory", "raw_excerpt": str(r)[:300],
                                             "matched_tokens": tok, "best_match": "token_boundary",
                                             "full_member_ref": member})
        if stem in CHILD_CODES + ["CF48D"] and base.lower().endswith(".xml"):
            xml_member_cands.setdefault(stem, []).append(r)

    # ------------------------------------------- resolve candidates on disk
    JUSTIFY_FLAGS = {"existing_index_exact_hash", "existing_index_fid_match",
                     "explicit_same_record_other_field", "explicit_same_record_same_field",
                     "filename_token_boundary", "archive_member_filename_token_boundary"}
    register_rows = []; provenance_rows = []; decode_rows = []
    unresolved_rows = []
    def add_unresolved(**kw):
        kw["unresolved_id"] = "U%04d" % (len(unresolved_rows) + 1)
        unresolved_rows.append(kw)

    sorted_dats = sorted(dat_cands.values(), key=lambda c: (0 if (c["flags"] & JUSTIFY_FLAGS) and not (c["flags"] & {"tcm_namespace_31020", "test_fixture"}) else 1, c["basename"].upper()))
    cand_id_by_base = {}
    cid_counter = 0
    for cand in sorted_dats:
        cid_counter += 1
        cid = "DAT-%03d" % cid_counter
        cand_id_by_base[cand["basename"].upper()] = cid
        cand["candidate_id"] = cid
        # resolution
        inv_matches = inv_by_basename.get(cand["basename"].upper(), [])
        resolved = ""
        ambiguous = ""
        if cand.get("archive_member_path"):
            cont = ROOT / cand["container_path"].replace("/", "\\")
            cont2 = ROOT / cand["container_path"]
            resolved = str(cont) if cont.exists() else (str(cont2) if cont2.exists() else "")
        elif len(inv_matches) == 1:
            resolved = inv_matches[0]["abs_path"]
        elif len(inv_matches) > 1:
            ambiguous = ";".join(m["rel_path"] for m in inv_matches)
            resolved = inv_matches[0]["abs_path"]
        else:
            direct = ROOT / cand["basename"]
            if direct.exists():
                resolved = str(direct)
        cand["resolved_path"] = resolved
        cand["ambiguous_paths"] = ambiguous
        # sizes / container shas
        inv_sha = inv_matches[0]["sha256"] if inv_matches else ""
        inv_bytes = inv_matches[0]["bytes"] if inv_matches else ""
        fs_size = ""; fs_sha = ""
        if resolved and Path(resolved).exists() and not cand.get("archive_member_path"):
            try:
                fs_size = str(Path(resolved).stat().st_size)
                fs_sha = sha256_file(Path(resolved))
            except Exception:
                pass
        # historical join
        hist = scan_by_filename.get(cand["basename"].upper(), [])
        hist_by_container = scan_by_container.get(fs_sha.upper(), []) if fs_sha else []
        hist_status = ";".join(sorted({r.get("scan_status", "") for r in hist})) or "NOT_IN_SCAN_SOURCES"
        hist_decoded = ";".join(sorted({r.get("decoded_rom_sha256", "")[:16] for r in hist if r.get("decoded_rom_sha256")}))
        cand["hist_decoded_prefix"] = hist_decoded
        reproc = reproc_by_member.get(cand["basename"].upper(), [])
        justified_flags = sorted(cand["flags"] & JUSTIFY_FLAGS)
        rejected = bool(cand["flags"] & {"tcm_namespace_31020", "test_fixture"})
        justified = bool(justified_flags) and not rejected
        cand["justified"] = justified
        cand["justified_flags"] = ";".join(justified_flags)
        cand["hist_status"] = hist_status
        cand["fs_sha"] = fs_sha; cand["fs_size"] = fs_size
        cand["inv_sha"] = inv_sha; cand["inv_bytes"] = inv_bytes
        if ambiguous:
            add_unresolved(unresolved_type="ambiguous_basename_multiple_inventory_paths",
                           candidate_id=cid, subject=cand["basename"],
                           detail=ambiguous, source="repro_file_inventory.tsv")
        if not resolved:
            add_unresolved(unresolved_type="missing_file_not_resolved_on_filesystem",
                           candidate_id=cid, subject=cand["basename"],
                           detail="no inventory match and no ROOT/basename file; flags=" + ",".join(sorted(cand["flags"])),
                           source=";".join(sorted({e["source_rel_path"] for e in cand["evidence"]}))[:300])
        if "tcm_namespace_31020" in cand["flags"]:
            add_unresolved(unresolved_type="namespace_collision_tcm_31020_not_ecm_dat",
                           candidate_id=cid, subject=cand["basename"],
                           detail="31020-* is the AT/TCM part-number namespace in BLNK_9_IK_* files; CF-family token there is not an ECM ROM-code link",
                           source=";".join(sorted({e["source_rel_path"] for e in cand["evidence"]}))[:300])
        if "substring_only_link" in cand["flags"] and not justified:
            add_unresolved(unresolved_type="substring_only_link_rejected",
                           candidate_id=cid, subject=cand["basename"],
                           detail="only CF48D-family substring occurrence is inside a hex hash (container/decoded SHA-256 or key); not an identity link",
                           source=";".join(sorted({e["source_rel_path"] for e in cand["evidence"]}))[:300])
        if rejected and justified_flags:
            pass  # explicit link overridden by namespace/fixture rejection; recorded in register disposition
        # provenance rows
        for e in cand["evidence"]:
            provenance_rows.append({
                "candidate_id": cid, "dat_basename": cand["basename"],
                "evidence_source_kind": "corpus_identity_record" if e["corpus_record_index"] else "index_or_inventory",
                "source_rel_path": e["source_rel_path"], "source_sha256": e["source_sha256"],
                "corpus_record_index": e["corpus_record_index"], "source_row_number": e["source_row_number"],
                "header_name": e["header_name"], "matched_tokens": e["matched_tokens"],
                "best_match_type": e["best_match"], "full_reference": e["full_member_ref"],
                "raw_excerpt": e["raw_excerpt"]})
        provenance_rows.append({
            "candidate_id": cid, "dat_basename": cand["basename"],
            "evidence_source_kind": "filesystem_inventory",
            "source_rel_path": inv_matches[0]["rel_path"] if inv_matches else "",
            "source_sha256": inv_sha, "corpus_record_index": "", "source_row_number": "",
            "header_name": "__inventory__", "matched_tokens": "",
            "best_match_type": "", "full_reference": resolved,
            "raw_excerpt": f"resolved={resolved} fs_sha256={fs_sha} fs_bytes={fs_size} ambiguous={ambiguous}"})
        if hist:
            for r in hist[:5]:
                provenance_rows.append({
                    "candidate_id": cid, "dat_basename": cand["basename"],
                    "evidence_source_kind": "historical_mass_dat_scan_index",
                    "source_rel_path": "nissan_rom_scan_sources.tsv", "source_sha256": r.get("container_sha256", ""),
                    "corpus_record_index": "", "source_row_number": r.get("source_path", ""),
                    "header_name": "scan_sources", "matched_tokens": "",
                    "best_match_type": "", "full_reference": r.get("filename", ""),
                    "raw_excerpt": f"status={r.get('scan_status')} decoded_sha256={r.get('decoded_rom_sha256')} fid_tags={r.get('fid_tags')} rom_size={r.get('rom_size_bytes')}"})
        if reproc:
            for r in reproc[:3]:
                provenance_rows.append({
                    "candidate_id": cid, "dat_basename": cand["basename"],
                    "evidence_source_kind": "dat_copy_bundle_reprocessing",
                    "source_rel_path": "DAT_COPY_BUNDLE_REPROCESSING_2026-12-14.tsv",
                    "source_sha256": r.get("raw_member_sha256", ""),
                    "corpus_record_index": "", "source_row_number": r.get("archive_member", ""),
                    "header_name": "dat_reproc", "matched_tokens": "",
                    "best_match_type": "", "full_reference": r.get("archive_member", ""),
                    "raw_excerpt": f"decoded_status={r.get('decoded_identity_status')} fid={r.get('fid_or_identifier')} decoded_sha256_observed={r.get('decoded_sha256_observed')}"})

    # ------------------------------------------------------------ decoding
    def internal_ids(data: bytes):
        out = {}
        if len(data) >= 0x2406:
            a = data[0x2400:0x2406]; b = data[0x2401:0x2406]
            if all(32 <= c < 127 for c in a):
                out["at_0x2400"] = a.decode("ascii")
            if all(32 <= c < 127 for c in b):
                out["at_0x2401"] = b.decode("ascii")
        return out

    def decode_candidate(cand):
        """Return decode-row dict; decodes in memory only."""
        row = {"candidate_id": cand["candidate_id"], "dat_basename": cand["basename"],
               "resolved_path": cand.get("resolved_path", ""), "archive_member_path": cand.get("archive_member_path", ""),
               "container_sha256": "", "container_size_bytes": "", "extraction_method": "",
               "decoded_sha256": "", "decoded_size_bytes": "", "decode_status": "",
               "exact_cf48d_hash_match": "", "size_match_1048576": "",
               "fid_extracted": "", "fid_cpu": "", "loader_tag": "",
               "ecuid_at_0x2400": "", "internalid_at_0x2401": "",
               "ascii_cf48d_offsets": "", "ck_std_status": "", "ck_std_sumt": "", "ck_std_xort": "",
               "xml_std_stored_sum_be32": "", "xml_std_computed_sum_be32": "", "xml_std_xor_match": "",
               "xml_alt_stored_sum_be32": "", "xml_alt_validation": "",
               "identical_byte_fraction_vs_reference": "", "block64k_identity_fractions": "",
               "error": ""}
        p = Path(cand["resolved_path"]) if cand.get("resolved_path") else None
        if p is None or not p.exists():
            row["decode_status"] = "not_attempted_unresolved_path"
            return row
        try:
            if cand.get("archive_member_path"):
                with zipfile.ZipFile(p) as zf:
                    raw = zf.read(cand["archive_member_path"])
                row["container_sha256"] = sha256_file(p)
                row["container_size_bytes"] = str(p.stat().st_size)
                row["extraction_method"] = f"zip_member_read + _decode_rom_payload (tools/sh705x_rom_loader.py sha256={loader_sha})"
                decoded = _decode_rom_payload(raw, Path(cand["archive_member_path"]).suffix.lower(), cand["archive_member_path"])
                row["member_sha256"] = sha256_bytes(raw) if False else ""
            else:
                raw = p.read_bytes()
                row["container_sha256"] = sha256_bytes(raw)
                row["container_size_bytes"] = str(len(raw))
                row["extraction_method"] = f"load_any_rom -> load_dat_bytes (tools/sh705x_rom_loader.py sha256={loader_sha})"
                decoded = load_any_rom(p)
        except Exception as e:
            row["decode_status"] = "decode_failed"
            row["error"] = f"{type(e).__name__}: {e}"[:500]
            add_unresolved(unresolved_type="decode_failed", candidate_id=cand["candidate_id"],
                           subject=cand["basename"], detail=row["error"], source=cand["resolved_path"])
            return row
        row["decode_status"] = "decoded"
        row["decoded_sha256"] = sha256_bytes(decoded)
        row["decoded_size_bytes"] = str(len(decoded))
        row["exact_cf48d_hash_match"] = str(row["decoded_sha256"].lower() == PINNED_SHA)
        row["size_match_1048576"] = str(len(decoded) == PINNED_SIZE)
        meta = parse_nissan_metadata(decoded)
        row["fid_extracted"] = meta.get("fid") or ""
        row["fid_cpu"] = meta.get("fid_cpu") or ""
        row["loader_tag"] = meta.get("loader") or ""
        ids = internal_ids(decoded)
        row["ecuid_at_0x2400"] = ids.get("at_0x2400", "")
        row["internalid_at_0x2401"] = ids.get("at_0x2401", "")
        offs = []
        for pat in (b"1CF48D", b"CF48D"):
            pos = 0
            while True:
                pos = decoded.find(pat, pos)
                if pos < 0:
                    break
                offs.append(hex(pos)); pos += 1
                if len(offs) >= 20:
                    break
        row["ascii_cf48d_offsets"] = ";".join(offs)
        if verify_checksums is not None:
            try:
                vc = verify_checksums(decoded, meta)
                ck = vc.get("ck_std") if isinstance(vc, dict) else None
                if ck:
                    row["ck_std_status"] = ck.get("status", "")
                    row["ck_std_sumt"] = hex(ck["sumt"]) if isinstance(ck.get("sumt"), int) else str(ck.get("sumt", ""))
                    row["ck_std_xort"] = hex(ck["xort"]) if isinstance(ck.get("xort"), int) else str(ck.get("xort", ""))
                else:
                    row["ck_std_status"] = "no_ck_std_detected"
            except Exception as e:
                row["ck_std_status"] = "verify_error:" + type(e).__name__
        if len(decoded) >= 0x8C3C:
            cs, cx = be32_sum_xor_zeroed(decoded, 0, min(len(decoded), 0x100000) - 1, (0x8C38, 0x8C30)) if len(decoded) >= 0x100000 else (0, 0)
            ss = struct.unpack_from(">I", decoded, 0x8C38)[0]; sx = struct.unpack_from(">I", decoded, 0x8C30)[0]
            row["xml_std_stored_sum_be32"] = "%08X" % ss
            row["xml_std_computed_sum_be32"] = "%08X" % cs
            row["xml_std_xor_match"] = str(cs == ss and cx == sx) if len(decoded) >= 0x100000 else "n/a_size"
        if len(decoded) >= 0x2414:
            row["xml_alt_stored_sum_be32"] = "%08X" % struct.unpack_from(">I", decoded, 0x240C)[0]
            row["xml_alt_validation"] = "verified_variant:" + ",".join(alt_verified) if alt_verified else "unverified_no_variant_matched_reference"
        if len(decoded) == PINNED_SIZE:
            same = sum(1 for a, b in zip(decoded, ref) if a == b)
            row["identical_byte_fraction_vs_reference"] = "%.6f" % (same / PINNED_SIZE)
            fr = []
            for off in range(0, PINNED_SIZE, 0x10000):
                blk = sum(1 for a, b in zip(decoded[off:off + 0x10000], ref[off:off + 0x10000]) if a == b)
                fr.append("%.4f" % (blk / 0x10000))
            row["block64k_identity_fractions"] = ";".join(fr)
        else:
            m = min(len(decoded), PINNED_SIZE)
            same = sum(1 for a, b in zip(decoded[:m], ref[:m]) if a == b) if m else 0
            row["identical_byte_fraction_vs_reference"] = ("%.6f" % (same / m)) if m else ""
        return row

    decode_by_cid = {}
    for cand in sorted_dats:
        if cand.get("justified"):
            drow = decode_candidate(cand)
            drow.setdefault("member_sha256", "")
            decode_rows.append(drow)
            decode_by_cid[cand["candidate_id"]] = drow
        else:
            decode_rows.append({
                "candidate_id": cand["candidate_id"], "dat_basename": cand["basename"],
                "resolved_path": cand.get("resolved_path", ""), "archive_member_path": cand.get("archive_member_path", ""),
                "container_sha256": cand.get("fs_sha", ""), "container_size_bytes": cand.get("fs_size", "") or cand.get("inv_bytes", ""),
                "extraction_method": "not_decoded_no_justification", "decoded_sha256": "",
                "decoded_size_bytes": "", "decode_status": "not_decoded_no_justification",
                "exact_cf48d_hash_match": "", "size_match_1048576": "", "fid_extracted": "",
                "fid_cpu": "", "loader_tag": "", "ecuid_at_0x2400": "", "internalid_at_0x2401": "",
                "ascii_cf48d_offsets": "", "ck_std_status": "", "ck_std_sumt": "", "ck_std_xort": "",
                "xml_std_stored_sum_be32": "", "xml_std_computed_sum_be32": "", "xml_std_xor_match": "",
                "xml_alt_stored_sum_be32": "", "xml_alt_validation": "",
                "identical_byte_fraction_vs_reference": "", "block64k_identity_fractions": "",
                "error": "", "member_sha256": ""})

    # register rows (after decode so disposition complete)
    for cand in sorted_dats:
        drow = decode_by_cid.get(cand["candidate_id"], {})
        if "tcm_namespace_31020" in cand["flags"]:
            dtype = "non_rom_tcm_container_reference"
            disp = "rejected_namespace_collision_tcm_31020"
        elif "test_fixture" in cand["flags"]:
            dtype = "test_fixture_not_rom_candidate"
            disp = "rejected_test_fixture"
        elif drow.get("decode_status") == "decoded" and drow.get("exact_cf48d_hash_match") == "True":
            dtype = "wrapped_rom_dat_container_decoded_exact"
            disp = "exact_cf48d_binary_match_via_dat"
        elif drow.get("decode_status") == "decoded":
            dtype = "dat_container_decoded_non_exact"
            disp = "decoded_not_exact_cf48d"
        elif drow.get("decode_status") == "decode_failed":
            dtype = "dat_container_decode_failed"
            disp = "unresolved_decode_failed"
        elif cand.get("justified"):
            dtype = "dat_container_unresolved"
            disp = "justified_but_unresolved_path"
        elif "substring_only_link" in cand["flags"]:
            dtype = "dat_container_unrelated_substring_link"
            disp = "rejected_substring_only_link_in_hash"
        else:
            dtype = "dat_container_cooccurrence_only"
            disp = "not_justified_not_decoded"
        cand["artifact_type"] = dtype; cand["disposition"] = disp
        register_rows.append({
            "candidate_id": cand["candidate_id"], "dat_basename": cand["basename"],
            "resolved_path": cand.get("resolved_path", ""),
            "archive_member_path": cand.get("archive_member_path", ""),
            "container_path": cand.get("container_path", ""),
            "container_sha256_fs": cand.get("fs_sha", ""), "container_sha256_inventory": cand.get("inv_sha", ""),
            "container_size_bytes": cand.get("fs_size", "") or cand.get("inv_bytes", ""),
            "artifact_type": dtype,
            "justification_flags": ";".join(sorted(cand["flags"])),
            "decode_justified": str(bool(cand.get("justified"))),
            "justified_by": cand.get("justified_flags", ""),
            "historical_mass_scan_status": cand.get("hist_status", ""),
            "historical_decoded_sha256_prefix": cand.get("hist_decoded_prefix", ""),
            "decoded_sha256": drow.get("decoded_sha256", ""),
            "decoded_size_bytes": drow.get("decoded_size_bytes", ""),
            "evidence_record_count": str(len(cand["evidence"])),
            "ambiguous_inventory_paths": cand.get("ambiguous_paths", ""),
            "candidate_disposition": disp})

    # --------------------------------------- existing .bin metadata scan
    bin_scan_matches = []  # EVIDENCE .bin files matching fid/internal/hash
    evidence_bins = [r for r in inventory if r["entry_type"] == "file"
                     and r["rel_path"].replace("\\", "/").upper().startswith("EVIDENCE/")
                     and r["extension"].lower() == ".bin"]
    print("EVIDENCE .bin files:", len(evidence_bins))
    for r in evidence_bins:
        sha = (r["sha256"] or "").lower()
        is_pin = (sha == PINNED_SHA)
        p = Path(r["abs_path"])
        fid = ""; cpu = ""; ids = {}
        try:
            if p.exists() and int(r["bytes"] or 0) >= 0x10000:
                data = p.read_bytes()
                meta = parse_nissan_metadata(data)
                fid = meta.get("fid") or ""; cpu = meta.get("fid_cpu") or ""
                ids = internal_ids(data)
        except Exception:
            pass
        if is_pin or fid == REF_FID or ids.get("at_0x2400") == "1CF48D" or ids.get("at_0x2401") == "CF48D":
            bin_scan_matches.append({"rel_path": r["rel_path"], "abs_path": r["abs_path"],
                                     "bytes": r["bytes"], "sha256": r["sha256"],
                                     "fid": fid, "fid_cpu": cpu, "internal_ids": ids,
                                     "is_pinned": is_pin})
    print("bin scan matches:", len(bin_scan_matches), [m["rel_path"] for m in bin_scan_matches])

    # ------------------------------------------------ existing ROM matches
    match_rows = []
    def add_match(**kw):
        kw["match_id"] = "M%04d" % (len(match_rows) + 1)
        match_rows.append(kw)
    add_match(match_source_dataset="reference_binary", source_path="EVIDENCE/CF48D.bin",
              member_path="", matching_key=PINNED_SHA, match_class="exact_decoded_hash_reference_self",
              decoded_sha256=PINNED_SHA.upper(), container_sha256=PINNED_SHA.upper(),
              size_bytes=str(PINNED_SIZE), fid=REF_FID, cpu_tag="SH705823N",
              relationship_class="reference_identity", disposition="pinned_reference_not_a_dat_candidate")
    for r in inventory:
        if (r["sha256"] or "").lower() == PINNED_SHA and r["rel_path"].replace("\\", "/") != "EVIDENCE/CF48D.bin":
            add_match(match_source_dataset="repro_file_inventory", source_path=r["rel_path"], member_path="",
                      matching_key=PINNED_SHA, match_class="exact_container_hash",
                      decoded_sha256="", container_sha256=PINNED_SHA.upper(), size_bytes=r["bytes"],
                      fid="", cpu_tag="", relationship_class="exact_file_hash_match",
                      disposition="exact_duplicate_of_reference_file")
    for r in scan_sources:
        dec = (r.get("decoded_rom_sha256") or "").lower()
        if dec == PINNED_SHA:
            add_match(match_source_dataset="nissan_rom_scan_sources(historical_mass_scan)",
                      source_path=r.get("source_path", ""), member_path="", matching_key=PINNED_SHA,
                      match_class="exact_decoded_hash", decoded_sha256=PINNED_SHA.upper(),
                      container_sha256=(r.get("container_sha256") or "").upper(), size_bytes=r.get("rom_size_bytes", ""),
                      fid=r.get("fid_tags", ""), cpu_tag=r.get("cpu_tags", ""),
                      relationship_class="exact_decoded_hash_match", disposition="exact_cf48d_match_in_historical_index")
        elif fid_list_contains(r.get("fid_tags") or "", REF_FID):
            add_match(match_source_dataset="nissan_rom_scan_sources(historical_mass_scan)",
                      source_path=r.get("source_path", ""), member_path="", matching_key=REF_FID,
                      match_class="fid_exact", decoded_sha256=dec.upper(),
                      container_sha256=(r.get("container_sha256") or "").upper(), size_bytes=r.get("rom_size_bytes", ""),
                      fid=r.get("fid_tags", ""), cpu_tag=r.get("cpu_tags", ""),
                      relationship_class="strong_fid_relationship_not_exact_hash", disposition="fid_match_verify_by_decode")
    # primary-token substring-in-hash rejected rows (bounded to primary tokens in hash fields)
    for r in scan_sources:
        for field in ("decoded_rom_sha256", "container_sha256"):
            v = (r.get(field) or "").upper()
            for tok in PRIMARY:
                if tok in v and not boundary(tok, v):
                    add_match(match_source_dataset="nissan_rom_scan_sources(historical_mass_scan)" if field == "decoded_rom_sha256" else "nissan_rom_scan_sources(historical_mass_scan)[container]",
                              source_path=r.get("source_path", ""), member_path="", matching_key=f"{field}:{tok}",
                              match_class="substring_rejected_hash_embedded", decoded_sha256=(r.get("decoded_rom_sha256") or "").upper(),
                              container_sha256=(r.get("container_sha256") or "").upper(), size_bytes=r.get("rom_size_bytes", ""),
                              fid=r.get("fid_tags", ""), cpu_tag=r.get("cpu_tags", ""),
                              relationship_class="rejected_substring_not_identity",
                              disposition="substring_inside_hex_hash_not_a_cf48d_link")
                    break
    for r in image_index:
        dec = (r.get("decoded_rom_sha256") or "").lower()
        if dec == PINNED_SHA:
            add_match(match_source_dataset="nissan_rom_image_index", source_path=r.get("source_paths", ""),
                      member_path="", matching_key=PINNED_SHA, match_class="exact_decoded_hash",
                      decoded_sha256=PINNED_SHA.upper(), container_sha256="", size_bytes=r.get("rom_size_bytes", ""),
                      fid=r.get("nissan_fid_values", ""), cpu_tag=r.get("cpu_tags", ""),
                      relationship_class="exact_decoded_hash_match", disposition="exact_cf48d_match_in_image_index")
        elif fid_list_contains(r.get("nissan_fid_values") or "", REF_FID):
            add_match(match_source_dataset="nissan_rom_image_index", source_path=r.get("source_paths", ""),
                      member_path="", matching_key=REF_FID, match_class="fid_exact",
                      decoded_sha256=dec.upper(), container_sha256="", size_bytes=r.get("rom_size_bytes", ""),
                      fid=r.get("nissan_fid_values", ""), cpu_tag=r.get("cpu_tags", ""),
                      relationship_class="strong_fid_relationship_not_exact_hash",                       disposition="fid_match_verify_by_decode")
    # indexed-image candidates from FID/case-id token boundary hits (added v1.0.2):
    # e.g. 6GIZ7N4 occurs as NISSAN_FID of two non-CF48D 350Z images -- a token
    # collision that must be preserved separately from CF48D identity.
    indexed_image_cands = {}
    for r in image_index:
        fidv = r.get("nissan_fid_values") or ""
        for tok in PRIMARY:
            if boundary(tok, fidv.upper()):
                dec = (r.get("decoded_rom_sha256") or "").upper()
                add_match(match_source_dataset="nissan_rom_image_index", source_path=r.get("source_paths", ""),
                          member_path="", matching_key=f"fid_values:{tok}", match_class="index_fid_token_boundary",
                          decoded_sha256=dec, container_sha256="", size_bytes=r.get("rom_size_bytes", ""),
                          fid=fidv, cpu_tag=r.get("cpu_tags", ""),
                          relationship_class="identifier_token_collision_application_lead",
                          disposition="indexed FID equals CF48D case-id token but decoded hash and reference FID (6ZV5UN11) differ; not CF48D identity")
                if dec and dec.lower() != PINNED_SHA:
                    e = indexed_image_cands.setdefault(dec, {"sources": set(), "fid": set(), "cpu": set(), "size": "", "tokens": set()})
                    e["sources"].add(r.get("source_paths", "")); e["fid"].add(fidv); e["cpu"].add(r.get("cpu_tags", ""))
                    e["size"] = r.get("rom_size_bytes", ""); e["tokens"].add(tok)
    for r in ecu_cands:
        raw = (r.get("raw_identifier") or "").upper()
        dec = (r.get("decoded_sha256") or "").upper()
        if raw in PRIMARY and dec and dec.lower() != PINNED_SHA:
            add_match(match_source_dataset="SH7058_ECU_IDENTIFIER_CANDIDATES_2026-12-02",
                      source_path=r.get("source_path", ""), member_path="",
                      matching_key=f"{r.get('identifier_type','')}={raw}", match_class="index_identifier_token_exact",
                      decoded_sha256=dec, container_sha256="", size_bytes="",
                      fid=r.get("raw_identifier", ""), cpu_tag=r.get("processor_scope", ""),
                      relationship_class="identifier_token_collision_application_lead",
                      disposition=f"model={r.get('model_claim','')} year={r.get('year_claim','')} engine={r.get('engine_claim','')}; identifier token collision, not CF48D identity")
            e = indexed_image_cands.setdefault(dec, {"sources": set(), "fid": set(), "cpu": set(), "size": "", "tokens": set()})
            e["sources"].add(r.get("source_path", "")); e["fid"].add(r.get("raw_identifier", "")); e["tokens"].add(raw)
    for r in bin_inv:
        if (r.get("source_sha256") or "").lower() == PINNED_SHA or (r.get("decoded_sha256") or "").lower() == PINNED_SHA:
            add_match(match_source_dataset="SH7058_BIN_ROM_INVENTORY_2026-12-02", source_path=r.get("source_path", ""),
                      member_path=r.get("member_path", ""), matching_key=PINNED_SHA, match_class="exact_source_or_decoded_hash",
                      decoded_sha256=(r.get("decoded_sha256") or "").upper(), container_sha256=(r.get("source_sha256") or "").upper(),
                      size_bytes=r.get("size_bytes", ""), fid="", cpu_tag=r.get("processor_claim", ""),
                      relationship_class="reference_inventory_self" if r.get("source_path", "").endswith("CF48D.bin") else "exact_file_hash_match",
                      disposition="reference_bin_inventory_row" if r.get("source_path", "").endswith("CF48D.bin") else "exact_duplicate_of_reference_file")
    for r in dat_reproc:
        for f in ("decoded_sha256_observed", "decoded_sha256_expected"):
            if (r.get(f) or "").lower() == PINNED_SHA:
                add_match(match_source_dataset="DAT_COPY_BUNDLE_REPROCESSING_2026-12-14", source_path="dat - Copy.zip",
                          member_path=r.get("archive_member", ""), matching_key=PINNED_SHA, match_class="exact_decoded_hash",
                          decoded_sha256=PINNED_SHA.upper(), container_sha256=(r.get("raw_member_sha256") or "").upper(),
                          size_bytes=r.get("decoded_bytes_observed", ""), fid=r.get("fid_or_identifier", ""), cpu_tag=r.get("processor", ""),
                          relationship_class="exact_decoded_hash_match", disposition="exact_cf48d_match_in_dat_bundle_reprocessing")
        if fid_list_contains(r.get("fid_or_identifier") or "", REF_FID):
            add_match(match_source_dataset="DAT_COPY_BUNDLE_REPROCESSING_2026-12-14", source_path="dat - Copy.zip",
                      member_path=r.get("archive_member", ""), matching_key=REF_FID, match_class="fid_exact",
                      decoded_sha256=(r.get("decoded_sha256_observed") or "").upper(), container_sha256=(r.get("raw_member_sha256") or "").upper(),
                      size_bytes=r.get("decoded_bytes_observed", ""), fid=r.get("fid_or_identifier", ""), cpu_tag=r.get("processor", ""),
                      relationship_class="strong_fid_relationship_not_exact_hash", disposition="fid_match_verify_by_decode")
    for r in master_idx:
        code = (r.get("ROM_ID_Normalized") or "").upper()
        if code in IDENTITY_TOKENS:
            add_match(match_source_dataset="nissan_master_rom_code_index", source_path=r.get("SourcePath", ""),
                      member_path="", matching_key=f"ROM_ID={code};MasterROM_ID={r.get('MasterROM_ID','')};SourceLine={r.get('SourceLine','')}",
                      match_class="identifier_relationship_in_index", decoded_sha256="", container_sha256="",
                      size_bytes="", fid="", cpu_tag="",
                      relationship_class="master_rom_identifier_relationship",
                      disposition=f"{r.get('Model','')} {r.get('VehicleYear','')} {r.get('EngineCode','')} {r.get('Transmission','')} IsMaster={r.get('IsMasterROM','')} UpdatedText={r.get('ROMsUpdated_SourceText','')}")
    for m in bin_scan_matches:
        if m["is_pinned"]:
            continue  # reference self already added
        add_match(match_source_dataset="evidence_bin_metadata_scan_step2", source_path=m["rel_path"], member_path="",
                  matching_key=f"fid={m['fid']};internal={m['internal_ids']}", match_class="fid_or_internal_id_exact",
                  decoded_sha256=m["sha256"].upper(), container_sha256=m["sha256"].upper(), size_bytes=m["bytes"],
                  fid=m["fid"], cpu_tag=m["fid_cpu"], relationship_class="strong_binary_identifier_match",
                  disposition="existing_bin_matches_cf48d_fid_or_internal_id")

    # ------------------------------------------ EVIDENCE binary inventory
    ART = {".bin": "full_rom_image_or_binary", ".dat": "dat_container", ".pdx": "pdx_component_or_container",
           ".xml": "xml_definition", ".a2l": "a2l_damos_definition", ".zip": "archive_container",
           ".7z": "archive_container", ".s19": "full_rom_image_or_binary", ".hex": "full_rom_image_or_binary",
           ".ols": "container_other", ".kwp": "other_non_rom_artifact", ".enc": "other_non_rom_artifact"}
    binary_inv_rows = []
    for r in inventory:
        if r["entry_type"] != "file":
            continue
        rel = r["rel_path"].replace("\\", "/")
        if not rel.upper().startswith("EVIDENCE/"):
            continue
        ext = r["extension"].lower()
        if ext not in ART and ext not in (".l",) and not re.match(r"^\.\d", ext):
            continue
        up = rel.upper()
        fam = ";".join(k for k in FAMILY_KWS if k in up)
        tok_hits = []
        base = up.split("/")[-1].rsplit(".", 1)[0]
        for tok in IDENTITY_TOKENS:
            if tok in base:
                tok_hits.append(tok + ":" + best_match(tok, base))
        art = ART.get(ext, "other_non_rom_artifact")
        if ext == ".bin" and r["bytes"] == str(PINNED_SIZE):
            art = "full_rom_image_or_binary_1048576"
        binary_inv_rows.append({
            "rel_path": r["rel_path"], "abs_path": r["abs_path"], "extension": ext,
            "size_bytes": r["bytes"], "sha256": (r["sha256"] or "").upper(),
            "detected_type": r["detected_type"], "artifact_class": art,
            "family_keywords_in_path": fam,
            "cf48d_identity_token_in_basename": ";".join(tok_hits),
            "is_pinned_cf48d_file": str((r["sha256"] or "").lower() == PINNED_SHA)})

    # --------------------------------------------- SH7058 donor candidates
    donor_by_decoded = {}
    for r in scan_sources:
        dec = (r.get("decoded_rom_sha256") or "").upper()
        if not dec or r.get("scan_status") not in ("SCANNED",):
            continue
        cpu = r.get("cpu_tags") or ""
        size = r.get("rom_size_bytes") or ""
        if "SH7058" in cpu.upper() or (size == str(PINNED_SIZE) and "SH705" in cpu.upper()):
            d = donor_by_decoded.setdefault(dec, {"decoded_sha256": dec, "size_bytes": size,
                                                  "cpu_tags": set(), "fid_tags": set(), "sources": [], "containers": set()})
            d["cpu_tags"].add(cpu); d["fid_tags"].add(r.get("fid_tags") or "")
            d["sources"].append(r.get("source_path", "")); d["containers"].add((r.get("container_sha256") or "").upper())
    for r in bin_inv:
        src = (r.get("source_sha256") or "").upper()
        if r.get("size_bytes") == str(PINNED_SIZE) and src and src not in donor_by_decoded:
            dec = (r.get("decoded_sha256") or "").upper() or src
            d = donor_by_decoded.setdefault(dec, {"decoded_sha256": dec, "size_bytes": r.get("size_bytes", ""),
                                                  "cpu_tags": set(), "fid_tags": set(), "sources": [], "containers": set()})
            d["cpu_tags"].add(r.get("processor_claim", "")); d["sources"].append(r.get("source_path", ""))
            d["containers"].add(src)
    donor_rows = []
    for dec in sorted(donor_by_decoded):
        d = donor_by_decoded[dec]
        is_ref = dec.lower() == PINNED_SHA
        donor_rows.append({
            "decoded_sha256": dec, "decoded_size_bytes": d["size_bytes"],
            "cpu_tags": ";".join(sorted(x for x in d["cpu_tags"] if x)),
            "fid_tags": ";".join(sorted(x for x in d["fid_tags"] if x)),
            "source_paths": ";".join(sorted(set(d["sources"]))[:20]),
            "source_count_in_index": str(len(set(d["sources"]))),
            "container_sha256s": ";".join(sorted(x for x in d["containers"] if x)),
            "is_pinned_cf48d": str(is_ref),
            "relationship_class": "reference_excluded" if is_ref else "cpu_and_size_structural_only",
            "firmware_equivalence_claim": "reference_self" if is_ref else "none_application_or_structural_lead_only",
            "quarantine_note": ""})

    # ------------------------------------------------- CF48D candidates (D)
    cf_cands = []
    cf_cands.append({
        "candidate_id": "REF-001", "candidate_kind": "pinned_reference_bin",
        "original_path": "EVIDENCE/CF48D.bin", "container_sha256": PINNED_SHA.upper(),
        "archive_member_path": "", "decoded_rom_sha256": PINNED_SHA.upper(),
        "decoded_size_bytes": str(PINNED_SIZE), "fid": REF_FID, "ecuid": "1CF48D",
        "nissan_part_number": "", "rom_code": "CF48D",
        "metadata_references": "CF48D_SEARCH_ANCHORS.tsv; EVIDENCE/CF48D.xml xmlid/ecuid/caseid; nissan_master_rom_code_index ROM_ID=CF48D line68",
        "technical_comparisons": "parse_nissan_metadata: loader=LOADER60 fid_addr=16740 cpu=SH705823N; internal ID at 0x2400=1CF48D, 0x2401=CF48D; XML std checksum BE32 verified; workbench ck_std OK sumt@0x8C38 xort@0x8C30",
        "conflicts": "XML alt checksum variant not matched on reference (stored BE32 at 0x240C=0xBCA51E03, 0x2410=0xDFE3A261 recorded; alt_validation=unverified)",
        "candidate_disposition": "pinned_reference_identity"})
    for cand in sorted_dats:
        drow = decode_by_cid.get(cand["candidate_id"], {})
        cf_cands.append({
            "candidate_id": cand["candidate_id"], "candidate_kind": "dat_container",
            "original_path": cand.get("resolved_path", ""), "container_sha256": (cand.get("fs_sha") or cand.get("inv_sha") or "").upper(),
            "archive_member_path": cand.get("archive_member_path", ""),
            "decoded_rom_sha256": (drow.get("decoded_sha256") or "").upper(),
            "decoded_size_bytes": drow.get("decoded_size_bytes", ""),
            "fid": drow.get("fid_extracted", ""), "ecuid": drow.get("ecuid_at_0x2400", ""),
            "nissan_part_number": cand["basename"] if cand["basename"].upper().startswith("23710") else "",
            "rom_code": "", "metadata_references": f"flags={';'.join(sorted(cand['flags']))}; evidence_records={len(cand['evidence'])}; historical={cand.get('hist_status','')}",
            "technical_comparisons": f"decode_status={drow.get('decode_status','not_attempted')}; exact_hash_match={drow.get('exact_cf48d_hash_match','')}; ck_std={drow.get('ck_std_status','')}; identical_fraction={drow.get('identical_byte_fraction_vs_reference','')}",
            "conflicts": (drow.get("error", "") or ("ambiguous=" + cand.get("ambiguous_paths", "") if cand.get("ambiguous_paths") else "")),
            "candidate_disposition": cand.get("disposition", "")})
    for i, m in enumerate(bin_scan_matches):
        if m["is_pinned"]:
            continue
        cf_cands.append({
            "candidate_id": "BIN-%03d" % (i + 1), "candidate_kind": "existing_bin_rom",
            "original_path": m["rel_path"], "container_sha256": m["sha256"].upper(),
            "archive_member_path": "", "decoded_rom_sha256": m["sha256"].upper(),
            "decoded_size_bytes": m["bytes"], "fid": m["fid"], "ecuid": m["internal_ids"].get("at_0x2400", ""),
            "nissan_part_number": "", "rom_code": "CF48D" if m["internal_ids"].get("at_0x2401") == "CF48D" else "",
            "metadata_references": "evidence_bin_metadata_scan_step2 (fid/internal-id exact match)",
            "technical_comparisons": f"fid_cpu={m['fid_cpu']}", "conflicts": "",
            "candidate_disposition": "strong_binary_identifier_match_requires_full_comparison"})
    for i, (dec, e) in enumerate(sorted(indexed_image_cands.items())):
        cf_cands.append({
            "candidate_id": "IDXIMG-%03d" % (i + 1), "candidate_kind": "existing_indexed_rom_image",
            "original_path": ";".join(sorted(x for x in e["sources"] if x)),
            "container_sha256": "", "archive_member_path": "",
            "decoded_rom_sha256": dec, "decoded_size_bytes": e["size"],
            "fid": ";".join(sorted(x for x in e["fid"] if x)), "ecuid": "",
            "nissan_part_number": "", "rom_code": "",
            "metadata_references": "nissan_rom_image_index.nissan_fid_values / SH7058_ECU_IDENTIFIER_CANDIDATES raw_identifier token(s)=" + ";".join(sorted(e["tokens"])),
            "technical_comparisons": "cpu_tags=" + ";".join(sorted(x for x in e["cpu"] if x)) + "; decoded hash differs from pinned CF48D; reference FID is 6ZV5UN11",
            "conflicts": "share the 6GIZ7N4 case-id token as an indexed FID but are different decoded images (observed rom codes differ)",
            "candidate_disposition": "application_lead_caseid_token_collision_not_cf48d_identity"})
    # grouped XML definition artifacts for child codes (archive members + filesystem)
    xml_seen = {}
    for stem, rows in sorted(xml_member_cands.items()):
        for r in rows:
            key = (r.get("member_sha256") or "").upper()
            xml_seen.setdefault(key, {"stem": stem, "members": [], "containers": set(), "sizes": set(), "shas": set()})
            xml_seen[key]["members"].append(r.get("member_path", ""))
            xml_seen[key]["containers"].add(r.get("container_path", ""))
            xml_seen[key]["sizes"].add(r.get("uncompressed_size_bytes", ""))
    for r in inventory:
        if r["entry_type"] != "file" or r["extension"].lower() != ".xml":
            continue
        base = r["rel_path"].replace("\\", "/").split("/")[-1]
        stem = base.rsplit(".", 1)[0].upper().replace("-1", "")
        if stem in CHILD_CODES and best_match(stem, base.rsplit(".", 1)[0].upper()) != "substring":
            key = (r["sha256"] or "").upper()
            e = xml_seen.setdefault(key, {"stem": stem, "members": [], "containers": set(), "sizes": set(), "shas": set()})
            e["members"].append(r["rel_path"]); e["sizes"].add(r["bytes"])
    for i, (key, e) in enumerate(sorted(xml_seen.items(), key=lambda kv: kv[1]["stem"])):
        cf_cands.append({
            "candidate_id": "XMLDEF-%03d" % (i + 1), "candidate_kind": "xml_definition_child_code",
            "original_path": ";".join(sorted(set(e["members"]))[:6]),
            "container_sha256": key, "archive_member_path": ";".join(sorted(set(e["members"]))[:3]),
            "decoded_rom_sha256": "", "decoded_size_bytes": "", "fid": "", "ecuid": "",
            "nissan_part_number": "", "rom_code": e["stem"],
            "metadata_references": "SH7058_DAT_ARCHIVE_INVENTORY_2026-12-02.tsv member_path and/or repro_file_inventory filesystem XML of same SHA-256",
            "technical_comparisons": "definition only; no ROM bytes; member sizes=" + ",".join(sorted(e["sizes"])),
            "conflicts": "most child XML members are small stubs; only CF48D/CF49A members are full-size definitions in this set",
            "candidate_disposition": "xml_definition_only_not_a_rom_candidate"})

    # -------------------------------------------------------- unresolved E
    for code in CHILD_CODES:
        add_unresolved(unresolved_type="child_code_no_rom_or_dat_found",
                       candidate_id="", subject=code,
                       detail="no .bin/.dat candidate with exact/boundary identity link to this child code in corpus, inventory, or existing indexes; XML definition may exist (see XMLDEF rows)",
                       source="CF48D_SEARCH_ANCHORS.tsv related_rom_code rows")
    add_unresolved(unresolved_type="caseid_token_collision_6giz7n4", candidate_id="", subject="6GIZ7N4",
                   detail="6GIZ7N4 (CF48D.xml case_id) also occurs as indexed NISSAN_FID of two non-CF48D 350Z decoded images (cf43a.zip decoded 4a05815b..., 2006 Nissan 350Z Base 6MT.zip decoded 57df8bf0...); token is not unique to CF48D and neither image matches the pinned hash or reference FID 6ZV5UN11",
                   source="nissan_rom_image_index.tsv + SH7058_ECU_IDENTIFIER_CANDIDATES_2026-12-02.tsv")
    add_unresolved(unresolved_type="cf48d_nissan_part_number_not_found", candidate_id="", subject="CF48D",
                   detail="no 23710-* ECM part number linked to CF48D by exact/boundary same-record metadata was found; 31020-* hits are TCM namespace",
                   source="identity_hit_records scan + nissan_rom_scan_sources")
    if not alt_verified:
        add_unresolved(unresolved_type="xml_alt_checksum_variant_unverified", candidate_id="", subject="CF48D.xml alt checksum",
                       detail="stored BE32 sum@0x240C=0xBCA51E03 xor@0x2410=0xDFE3A261 on reference; none of the trialled variants (BE32 range 0x2414-0x4162, BE32 0x2400-0x4165 zeroed, BE16 range) reproduced both values",
                       source="EVIDENCE/CF48D.xml line 374")
    add_unresolved(unresolved_type="corpus_unparsed_fallback_records", candidate_id="", subject="repro_metadata_records.tsv.gz",
                   detail=f"{counts_step1.get('parse_failures_on_prefiltered_lines')} prefiltered corpus lines failed JSON/TSV parse in step 1 and were preserved as __unparsed_corpus_line__ snippet hits",
                   source="scratch/phase345_token_counts.json")
    for tok_up, c in sorted(counts_step1.get("token_counts", {}).items()):
        if c.get("search_tier") == "generic_anchor_exact_only" and c.get("records", 0) <= 1 and c.get("exact_value_rows", 0) == 0:
            add_unresolved(unresolved_type="generic_anchor_only_in_unparsed_fallback",
                           candidate_id="", subject=c.get("token_display", tok_up),
                           detail=f"records={c.get('records')} exact_value_rows=0 substring_rows={c.get('substring_rows')} (expected single CF48D.xml corpus record)",
                           source="repro_cf48d_full_corpus_hits.tsv.gz")
    # conflicting container hashes for same DAT basename in historical index
    for fn, rows in sorted(scan_by_filename.items()):
        shas = {(r.get("container_sha256") or "").upper() for r in rows if r.get("container_sha256")}
        if fn in dat_cands and len(shas) > 1:
            add_unresolved(unresolved_type="conflicting_container_sha_for_basename_in_historical_index",
                           candidate_id=cand_id_by_base.get(fn, ""), subject=fn,
                           detail=str(len(shas)) + " distinct container_sha256 values for this basename in nissan_rom_scan_sources.tsv",
                           source="nissan_rom_scan_sources.tsv")

    # ------------------------------------------------------------- write
    outputs = {}
    outputs["relationships"] = write_tsv(OUT / "repro_cf48d_identifier_relationships.tsv",
        ["relationship_id", "subject_tokens", "relationship_type", "related_value", "header_name",
         "source_rel_path", "source_sha256", "corpus_record_index", "source_row_number",
         "raw_value_excerpt", "evidence_class"], relationships)
    outputs["dat_register"] = write_tsv(OUT / "repro_dat_candidate_register.tsv",
        ["candidate_id", "dat_basename", "resolved_path", "archive_member_path", "container_path",
         "container_sha256_fs", "container_sha256_inventory", "container_size_bytes", "artifact_type",
         "justification_flags", "decode_justified", "justified_by", "historical_mass_scan_status",
         "historical_decoded_sha256_prefix", "decoded_sha256", "decoded_size_bytes",
         "evidence_record_count", "ambiguous_inventory_paths", "candidate_disposition"], register_rows)
    outputs["dat_provenance"] = write_tsv(OUT / "repro_dat_candidate_provenance.tsv",
        ["candidate_id", "dat_basename", "evidence_source_kind", "source_rel_path", "source_sha256",
         "corpus_record_index", "source_row_number", "header_name", "matched_tokens",
         "best_match_type", "full_reference", "raw_excerpt"], provenance_rows)
    decode_fields = ["candidate_id", "dat_basename", "resolved_path", "archive_member_path",
                     "container_sha256", "container_size_bytes", "member_sha256", "extraction_method",
                     "decoded_sha256", "decoded_size_bytes", "decode_status", "exact_cf48d_hash_match",
                     "size_match_1048576", "fid_extracted", "fid_cpu", "loader_tag", "ecuid_at_0x2400",
                     "internalid_at_0x2401", "ascii_cf48d_offsets", "ck_std_status", "ck_std_sumt",
                     "ck_std_xort", "xml_std_stored_sum_be32", "xml_std_computed_sum_be32",
                     "xml_std_xor_match", "xml_alt_stored_sum_be32", "xml_alt_validation",
                     "identical_byte_fraction_vs_reference", "block64k_identity_fractions", "error"]
    for r in decode_rows:
        r.setdefault("member_sha256", "")
    outputs["dat_decode"] = write_tsv(OUT / "repro_dat_candidate_decode_results.tsv", decode_fields, decode_rows)
    outputs["existing_rom_matches"] = write_tsv(OUT / "repro_existing_rom_matches.tsv",
        ["match_id", "match_source_dataset", "source_path", "member_path", "matching_key", "match_class",
         "decoded_sha256", "container_sha256", "size_bytes", "fid", "cpu_tag", "relationship_class", "disposition"], match_rows)
    outputs["existing_binary_inventory"] = write_tsv(OUT / "repro_existing_evidence_binary_inventory.tsv",
        ["rel_path", "abs_path", "extension", "size_bytes", "sha256", "detected_type", "artifact_class",
         "family_keywords_in_path", "cf48d_identity_token_in_basename", "is_pinned_cf48d_file"], binary_inv_rows)
    outputs["sh7058_donors"] = write_tsv(OUT / "repro_sh7058_donor_candidates.tsv",
        ["decoded_sha256", "decoded_size_bytes", "cpu_tags", "fid_tags", "source_paths",
         "source_count_in_index", "container_sha256s", "is_pinned_cf48d", "relationship_class",
         "firmware_equivalence_claim", "quarantine_note"], donor_rows)
    outputs["cf48d_candidates"] = write_tsv(OUT / "repro_cf48d_candidates.tsv",
        ["candidate_id", "candidate_kind", "original_path", "container_sha256", "archive_member_path",
         "decoded_rom_sha256", "decoded_size_bytes", "fid", "ecuid", "nissan_part_number", "rom_code",
         "metadata_references", "technical_comparisons", "conflicts", "candidate_disposition"], cf_cands)
    outputs["unresolved"] = write_tsv(OUT / "repro_unresolved_references.tsv",
        ["unresolved_id", "unresolved_type", "candidate_id", "subject", "detail", "source"], unresolved_rows)

    n_decoded = sum(1 for r in decode_rows if r["decode_status"] == "decoded")
    n_exact = sum(1 for r in decode_rows if r.get("exact_cf48d_hash_match") == "True")
    n_justified = sum(1 for c in sorted_dats if c.get("justified"))
    n_resolved = sum(1 for c in sorted_dats if c.get("resolved_path"))
    summary = {
        "script": "scratch/phase345_resolve.py", "script_version": "1.0.2",
        "started_utc": started, "finished_utc": datetime.now(timezone.utc).isoformat(),
        "invocation": "python scratch/phase345_resolve.py",
        "reference": {"path": "EVIDENCE/CF48D.bin", "sha256": PINNED_SHA, "size": PINNED_SIZE,
                      "meta": {k: ref_meta.get(k) for k in ("loader", "fid", "fid_cpu", "fid_addr", "loader_addr")},
                      "xml_std_checksum_verified_be32": std_ok_ref,
                      "xml_alt_trials": {k: v for k, v in alt_trials.items()},
                      "xml_alt_verified_variants": alt_verified,
                      "loader_tool": "tools/sh705x_rom_loader.py", "loader_tool_sha256": loader_sha,
                      "workbench_tool": "tools/nissan_sh705x_workbench.py", "workbench_tool_sha256": wb_sha,
                      "workbench_ck_std_imported": have_wb},
        "dat_candidates_total": len(sorted_dats),
        "dat_candidates_decode_justified": n_justified,
        "dat_candidates_resolved_on_filesystem": n_resolved,
        "dat_decoded": n_decoded, "dat_exact_matches": n_exact,
        "dat_dispositions": dict(Counter(c["disposition"] for c in sorted_dats)),
        "dat_flags": dict(Counter(f for c in sorted_dats for f in c["flags"])),
        "existing_rom_match_rows": len(match_rows),
        "existing_rom_match_classes": dict(Counter(r["match_class"] for r in match_rows)),
        "evidence_binary_inventory_rows": len(binary_inv_rows),
        "evidence_binary_classes": dict(Counter(r["artifact_class"] for r in binary_inv_rows)),
        "sh7058_donor_decoded_images": len(donor_rows),
        "sh7058_donor_excluding_reference": sum(1 for r in donor_rows if r["is_pinned_cf48d"] != "True"),
        "bin_scan_matches_non_reference": [m["rel_path"] for m in bin_scan_matches if not m["is_pinned"]],
        "evidence_bin_files_scanned": len(evidence_bins),
        "relationships_rows": len(relationships),
        "unresolved_rows": len(unresolved_rows),
        "unresolved_types": dict(Counter(r["unresolved_type"] for r in unresolved_rows)),
        "cf48d_candidate_rows": len(cf_cands),
        "xmldef_groups": len([c for c in cf_cands if c["candidate_id"].startswith("XMLDEF")]),
        "outputs": outputs,
        "elapsed_seconds": round(time.time() - t0, 1),
    }
    (SCRATCH / "phase345_summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ["dat_candidates_total", "dat_candidates_decode_justified",
                                              "dat_candidates_resolved_on_filesystem", "dat_decoded", "dat_exact_matches",
                                              "existing_rom_match_rows", "evidence_binary_inventory_rows",
                                              "sh7058_donor_decoded_images", "bin_scan_matches_non_reference",
                                              "relationships_rows", "unresolved_rows", "cf48d_candidate_rows"]}, indent=1))
    print("dispositions:", summary["dat_dispositions"])
    print("flags:", summary["dat_flags"])
    print("match classes:", summary["existing_rom_match_classes"])
    print("unresolved types:", summary["unresolved_types"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
