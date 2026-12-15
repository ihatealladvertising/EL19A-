#!/usr/bin/env python3
"""WO90288 Phase 3-5 final verification (read-only checks).

Checks: every manifest phase345 output exists with matching SHA-256/bytes/
schema/row-count; hits gzip line count; CF48D candidate provenance join
(candidates <-> register <-> provenance); pinned reference hash; Phase 1/2
manifest sections intact; no tracked source ROM/XML/A2L/index file modified
(git status scoped outside the deliverable root is reported separately by
the operator because the worktree has many pre-existing untracked DATs).
Exit 0 = all checks pass.
"""
import csv
import gzip
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(r"E:\Nissan Consult\ReproProgramming")
OUT = ROOT / "EVIDENCE" / "REPROGRAMMING_CORPUS_DISCOVERY"
PINNED = "fceae3e61f6517b1eb287c4938984498bfa5164688c3985d98baeeaaf52b04f1"


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def main() -> int:
    failures = []
    manifest = json.load(open(OUT / "repro_manifest.json", encoding="utf-8"))
    # Phase 1/2 content is the original top-level manifest (incl. phase_results);
    # every key present at HEAD must still be present (finalize only appends).
    head_manifest = subprocess.run(
        ["git", "show", "HEAD:EVIDENCE/REPROGRAMMING_CORPUS_DISCOVERY/repro_manifest.json"],
        cwd=ROOT, capture_output=True, text=True).stdout
    try:
        head_keys = set(json.loads(head_manifest).keys())
        missing_keys = head_keys - set(manifest.keys())
        if missing_keys:
            failures.append(f"manifest lost original top-level keys: {sorted(missing_keys)}")
        if "phase_results" not in manifest:
            failures.append("manifest phase_results (Phase 1/2 results) missing")
    except Exception as e:
        failures.append("could not read HEAD manifest for key-preservation check: " + type(e).__name__)
    p35 = manifest.get("phase345", {})
    if p35.get("status") != "OPEN":
        failures.append("phase345 status is not OPEN")
    if p35.get("phase1_phase2_repeated") is not False:
        failures.append("phase1_phase2_repeated flag wrong/missing")

    n_checked = 0
    for o in p35.get("outputs", []):
        p = ROOT / o["path"]
        n_checked += 1
        if not p.exists():
            failures.append(f"missing output {o['path']}")
            continue
        if p.stat().st_size != o["bytes"]:
            failures.append(f"bytes mismatch {o['path']}: {p.stat().st_size} != {o['bytes']}")
        sha = sha256_file(p)
        if sha != o["sha256"]:
            failures.append(f"sha mismatch {o['path']}: {sha} != {o['sha256']}")
            continue
        if o["path"].endswith(".tsv.gz"):
            with gzip.open(p, "rt", encoding="utf-8", newline="") as f:
                header = f.readline().rstrip("\r\n").split("\t")
                rows = sum(1 for _ in f)
            if header != o["schema_fields"]:
                failures.append(f"schema mismatch {o['path']}")
            if rows != o["records_or_rows_excluding_header_or_lines_for_report"]:
                failures.append(f"rowcount mismatch {o['path']}: {rows}")
        elif o["path"].endswith(".tsv"):
            with open(p, encoding="utf-8", errors="replace", newline="") as f:
                r = csv.reader(f, delimiter="\t")
                header = next(r)
                rows = sum(1 for _ in r)
            if header != o["schema_fields"]:
                failures.append(f"schema mismatch {o['path']}: {header} != {o['schema_fields']}")
            if rows != o["records_or_rows_excluding_header_or_lines_for_report"]:
                failures.append(f"rowcount mismatch {o['path']}: {rows}")
    print(f"outputs checked: {n_checked}")

    # hits total vs manifest search_results
    hits_rows = None
    for o in p35.get("outputs", []):
        if o["path"].endswith("repro_cf48d_full_corpus_hits.tsv.gz"):
            hits_rows = o["records_or_rows_excluding_header_or_lines_for_report"]
    if hits_rows != p35.get("search_results", {}).get("total_hit_rows"):
        failures.append("hits rows != manifest total_hit_rows")

    # pinned reference
    ref_sha = sha256_file(ROOT / "EVIDENCE" / "CF48D.bin").lower()
    if ref_sha != PINNED:
        failures.append(f"pinned CF48D.bin hash mismatch: {ref_sha}")
    xml_sha = sha256_file(ROOT / "EVIDENCE" / "CF48D.xml")
    print("CF48D.xml sha256:", xml_sha)

    # candidate provenance join
    def read(name):
        with open(OUT / name, encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f, delimiter="\t"))
    cands = read("repro_cf48d_candidates.tsv")
    reg = read("repro_dat_candidate_register.tsv")
    prov = read("repro_dat_candidate_provenance.tsv")
    dec = read("repro_dat_candidate_decode_results.tsv")
    dat_cand_ids = {c["candidate_id"] for c in cands if c["candidate_kind"] == "dat_container"}
    reg_ids = {r["candidate_id"] for r in reg}
    dec_ids = {r["candidate_id"] for r in dec}
    prov_ids = {r["candidate_id"] for r in prov}
    if dat_cand_ids != reg_ids:
        failures.append(f"DAT candidate/register id mismatch: cand-only={sorted(dat_cand_ids-reg_ids)[:5]} reg-only={sorted(reg_ids-dat_cand_ids)[:5]}")
    if dat_cand_ids != dec_ids:
        failures.append("DAT candidate/decode id mismatch")
    missing_prov = sorted(dat_cand_ids - prov_ids)
    if missing_prov:
        failures.append(f"DAT candidates without provenance: {missing_prov[:10]}")
    exact_rows = [r for r in dec if r.get("exact_cf48d_hash_match") == "True"]
    if exact_rows:
        # every claimed exact match must equal pinned hash
        for r in exact_rows:
            if (r.get("decoded_sha256") or "").lower() != PINNED:
                failures.append(f"claimed exact match with wrong hash: {r['candidate_id']}")
    print(f"candidates={len(cands)} dat_register={len(reg)} provenance={len(prov)} decode={len(dec)} exact_claimed={len(exact_rows)}")

    # decode rows consistency: none decoded in final outputs
    decoded = [r for r in dec if r.get("decode_status") == "decoded"]
    if decoded:
        failures.append(f"unexpected decoded rows in final outputs: {len(decoded)} (manifest says dat_decoded must match)")
    if len(decoded) != p35.get("dat_results", {}).get("dat_decoded"):
        failures.append("decoded count != manifest dat_results.dat_decoded")

    # tracked-file modifications: ROM/XML/A2L/index/tool paths outside the
    # deliverable root must be untouched. Other pre-existing tracked changes
    # (.gitattributes, side/*.txt line-ending churn observed at session start)
    # are reported as INFO and are not staged by this work order.
    status = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"],
                            cwd=ROOT, capture_output=True, text=True).stdout
    rom_re = re.compile(r"\.(bin|xml|a2l|lst|pdx|dat|s19|hex|ols)$", re.I)
    bad = []
    info = []
    for ln in status.splitlines():
        path = ln[3:] if len(ln) > 3 else ln
        if "REPROGRAMMING_CORPUS_DISCOVERY" in path:
            continue
        if rom_re.search(path) or "NISSAN_ROM_FAMILY_INDEX" in path or path.startswith("tools/"):
            bad.append(ln)
        else:
            info.append(ln)
    if bad:
        failures.append("tracked ROM/XML/index/tool modifications outside deliverable root:\n" + "\n".join(bad[:20]))
    else:
        print("tracked ROM/XML/index/tool modifications outside deliverable root: none")
    if info:
        print("INFO pre-existing tracked modifications outside deliverable root (not staged):")
        for ln in info:
            print("  ", ln)

    if failures:
        print("FAILURES:")
        for f in failures:
            print(" -", f)
        return 1
    print("ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
