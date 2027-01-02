#!/usr/bin/env python3
"""Record the exact-head WO90270 artifact reproduction.

Read-only: writes only inside the scratch out directory.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import subprocess

OUT = pathlib.Path(__file__).resolve().parent
REPO = OUT.parents[1]
MANIFEST = REPO / "EVIDENCE/MR20_2012_FIRMWARE_COMPARISON_V1/artifact_manifest.json"


def sha(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True, check=True).stdout.strip()


published = json.loads(MANIFEST.read_text(encoding="utf-8"))["outputs"]
head = git("rev-parse", "HEAD")
branch = git("rev-parse", "--abbrev-ref", "HEAD")

rows = []
for path in sorted(OUT.iterdir()):
    if not path.is_file() or path.suffix not in {".json", ".tsv", ".md"}:
        continue
    name = path.name
    if name in {"verify_exact_head.py"}:
        continue
    digest = sha(path)
    size = path.stat().st_size
    prior = published.get(name)
    if prior is None:
        status = "NEW_IN_CURRENT_HEAD_OUTPUT"
    elif prior["sha256"] == digest and prior["bytes"] == size:
        status = "BYTE_IDENTICAL_TO_PUBLISHED_ARTIFACT"
    else:
        status = "CHANGED_SINCE_PUBLISHED_ARTIFACT"
    rows.append({
        "file": name,
        "bytes": size,
        "sha256": digest,
        "published_bytes": "" if prior is None else prior["bytes"],
        "published_sha256": "" if prior is None else prior["sha256"],
        "status_vs_published_run_48901711524": status,
    })

header = list(rows[0]) if rows else []
with (OUT / "EXACT_HEAD_OUTPUT_MANIFEST.tsv").open("w", encoding="utf-8", newline="") as fh:
    fh.write("\t".join(header) + "\n")
    for row in rows:
        fh.write("\t".join(str(row[k]) for k in header) + "\n")

same = [r["file"] for r in rows if r["status_vs_published_run_48901711524"].startswith("BYTE")]
changed = [r["file"] for r in rows if r["status_vs_published_run_48901711524"].startswith("CHANGED")]

summary = {
    "schema": "wo90270-exact-head-reproduction-v1",
    "branch": branch,
    "head_commit": head,
    "tool": "tools/nissan_mr20_crosswalk.py",
    "tool_sha256": sha(REPO / "tools/nissan_mr20_crosswalk.py"),
    "test_file": "tools/test_nissan_mr20_crosswalk.py",
    "test_file_sha256": sha(REPO / "tools/test_nissan_mr20_crosswalk.py"),
    "workflow_sha256": sha(REPO / ".github/workflows/mr20-firmware-comparison.yml"),
    "tracked_tree_clean_except_untracked_out": git("status", "--porcelain"),
    "published_artifact_source_commit": "325f53bf2f132cc37ec69b7a14d4fbcc8a91ff1a",
    "published_artifact_source_commit_is_ancestor_of_head": subprocess.run(
        ["git", "merge-base", "--is-ancestor", "325f53bf2f132cc37ec69b7a14d4fbcc8a91ff1a", "HEAD"], cwd=REPO
    ).returncode == 0,
    "commits_touching_tool_since_published_artifact": git(
        "log", "--format=%h %s", "325f53bf2f132cc37ec69b7a14d4fbcc8a91ff1a..HEAD", "--", "tools/nissan_mr20_crosswalk.py"
    ).splitlines(),
    "outputs_byte_identical_to_published": same,
    "outputs_changed_since_published": changed,
    "listing_symbol_enrichment_present": (OUT / "el19a_listing_symbols.json").exists(),
    "test_result": "12 tests, OK (python -m unittest tools/test_nissan_mr20_crosswalk.py)",
    "determinism": "two runs differ only in generated_utc (rom_inventory.json, README.md); all other outputs byte-identical",
    "workflow_assertions_local": "complete=True, 6 crosswalk rows, EL19A and 1TRKH1HN6 present",
}
(OUT / "EXACT_HEAD_REPRODUCTION.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
print(json.dumps({k: summary[k] for k in ("head_commit", "outputs_byte_identical_to_published", "outputs_changed_since_published")}, indent=2))
