#!/usr/bin/env python3
"""Write the pinned source manifest and the output hash list for Worker 1."""
from __future__ import annotations

import csv
import hashlib
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent

SOURCES = [
    ("control", "CONTROL/CONTEXT_AWARE_SCANTOOL.md"),
    ("control", "CONTROL/SH7058_CONTEXT_AWARE_CALIBRATION_FINDER_ROADMAP_V1.md"),
    ("control", "CONTROL/WO90280.md"),
    ("tool", "tools/context_aware_scantool.py"),
    ("tool", "tools/sh7058_cross_rom_scanner.py"),
    ("tool", "tools/sh705x_context_graph.py"),
    ("tool", "tools/sh705x_layout_audit.py"),
    ("tool", "tools/nissan_sh705x_dossier.py"),
    ("tool", "tools/nissan_mr20_crosswalk.py"),
    ("lib", "lib/romtool/context_scan.py"),
    ("lib", "lib/romtool/evidence/provider.py"),
    ("lib", "lib/romtool/evidence/reader_trace_provider.py"),
    ("lib", "lib/romtool/evidence/variant_provider.py"),
    ("lib", "lib/romtool/evidence/access_index_provider.py"),
    ("lib", "lib/romtool/evidence/diagnostic_provider.py"),
    ("lib", "lib/romtool/evidence/direct_reader_audit_provider.py"),
    ("lib", "lib/romtool/processors/sh705x_direct.py"),
    ("test", "tests/test_context_aware_scantool.py"),
    ("test", "tests/test_context_scan.py"),
    ("test", "tests/test_evidence_providers.py"),
    ("test", "tests/test_sh705x_context_graph.py"),
    ("evidence", "EVIDENCE/EL19A_DIRECT_INDEX_STRUCTURES/direct_index_object_register_v1.tsv"),
    ("evidence", "EVIDENCE/EL19A_DIRECT_INDEX_STRUCTURES/direct_index_access_paths_v1.tsv"),
    ("evidence", "FINDINGS/records/FND-000043.md"),
    ("target", "VERSA f501.bin"),
]


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git_blob_sha1(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def main() -> int:
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=str(ROOT),
                                   text=True).strip()
    rows = []
    for kind, rel in SOURCES:
        path = ROOT / rel
        data = path.read_bytes()
        rows.append({
            "git_head": head,
            "role": kind,
            "path": rel,
            "sha256": hashlib.sha256(data).hexdigest(),
            "git_blob_sha1": _git_blob_sha1(data),
            "size_bytes": len(data),
        })
    with (OUT / "WORKER1_SOURCE_MANIFEST.tsv").open("w", encoding="utf-8", newline="") as s:
        w = csv.DictWriter(s, fieldnames=list(rows[0].keys()), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    outputs = sorted(p for p in OUT.rglob("*") if p.is_file())
    lines = []
    for path in outputs:
        rel = path.relative_to(OUT).as_posix()
        if rel == "WORKER1_OUTPUT_HASHES.tsv":
            continue
        lines.append({"path": rel, "sha256": _sha(path), "size_bytes": path.stat().st_size})
    with (OUT / "WORKER1_OUTPUT_HASHES.tsv").open("w", encoding="utf-8", newline="") as s:
        w = csv.DictWriter(s, fieldnames=["path", "sha256", "size_bytes"],
                           delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(lines)
    print("sources", len(rows), "outputs", len(lines), "head", head)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
