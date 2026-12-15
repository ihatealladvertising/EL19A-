#!/usr/bin/env python3
"""Validate the original Stage-4 graph checkpoint stored in its pinned review ZIP.

This intentionally validates the supplied graph records; it does not claim to
rebuild them from absent /mnt/data-only upstream datasets.
"""
from __future__ import annotations

import hashlib
import json
import sys
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

from sh705x_context_graph import Graph, validate_graph

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "SH7058_Context_Graph_Stage4_Checkpoint_V1.zip"
EXPECTED_ARCHIVE_SHA256 = "73b7e14c6608097fb2080240b0d90a2ba38aabf524b7a6ed67923b69c3aea84c"
PREFIX = "stage4_rebuild_context_v2/"

FILE_MAP = {
    "sh705x_context_graph.py": ROOT / "tools/sh705x_context_graph.py",
    "build_stage4_context_matrices.py": ROOT / "tools/build_stage4_context_matrices.py",
    "test_sh705x_context_graph.py": ROOT / "tests/test_sh705x_context_graph.py",
    "lookup_callsite_matrix_v2.tsv": ROOT / "EVIDENCE/SH7058_CONTEXT_GRAPH_STAGE4/lookup_callsite_matrix_v2.tsv",
    "axis_domain_matrix_v2.tsv": ROOT / "EVIDENCE/SH7058_CONTEXT_GRAPH_STAGE4/axis_domain_matrix_v2.tsv",
}

def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def read_jsonl(path: Path, key: str) -> dict[str, dict]:
    rows: dict[str, dict] = {}
    with path.open("r", encoding="utf-8") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            row = json.loads(line)
            row_id = row.get(key)
            if not isinstance(row_id, str) or not row_id:
                raise ValueError(f"{path.name}:{line_no}: missing {key}")
            if row_id in rows:
                raise ValueError(f"{path.name}:{line_no}: duplicate {key} {row_id}")
            rows[row_id] = row
    return rows

def main() -> int:
    archive_bytes = ARCHIVE.read_bytes()
    archive_sha = sha256_bytes(archive_bytes)
    if archive_sha != EXPECTED_ARCHIVE_SHA256:
        raise SystemExit(f"archive SHA-256 mismatch: {archive_sha}")

    with TemporaryDirectory(prefix="stage4-original-") as tmp:
        temp = Path(tmp)
        with zipfile.ZipFile(ARCHIVE) as zf:
            bad = zf.testzip()
            if bad:
                raise SystemExit(f"ZIP CRC failure: {bad}")
            expected_names = {PREFIX + name for name in (
                "sh705x_context_graph.py", "build_stage4_context_matrices.py",
                "test_sh705x_context_graph.py", "lookup_callsite_matrix_v2.tsv",
                "axis_domain_matrix_v2.tsv", "manifest.json", "context_manifest.json",
                "context_nodes.jsonl", "context_edges.jsonl", "context_report.md",
                "per_image_summary.tsv", "README_STAGE4_CHECKPOINT.md",
            )}
            present = set(zf.namelist())
            missing = expected_names - present
            if missing:
                raise SystemExit(f"missing checkpoint ZIP entries: {sorted(missing)}")
            zf.extractall(temp)

        package = temp / "stage4_rebuild_context_v2"
        for member, committed_path in FILE_MAP.items():
            original = (package / member).read_bytes()
            committed = committed_path.read_bytes()
            if original != committed:
                raise SystemExit(f"committed file differs from original ZIP member: {member}")

        manifest = json.loads((package / "manifest.json").read_text(encoding="utf-8"))
        for name, output in (manifest.get("outputs") or {}).items():
            file_path = package / name
            if not file_path.is_file():
                raise SystemExit(f"manifest output missing: {name}")
            actual = sha256_bytes(file_path.read_bytes())
            expected = output.get("sha256")
            if expected and actual != expected:
                raise SystemExit(f"output hash mismatch for {name}: {actual} != {expected}")

        nodes = read_jsonl(package / "context_nodes.jsonl", "node_id")
        edges = read_jsonl(package / "context_edges.jsonl", "edge_id")
        if len(nodes) != 102560 or len(edges) != 95744:
            raise SystemExit(f"unexpected graph size: {len(nodes)} nodes / {len(edges)} edges")

        graph = Graph()
        graph.nodes = nodes
        graph.edges = edges
        validation = validate_graph(graph)
        errors = validation.get("errors") or []
        if errors or validation.get("error_count", 0):
            raise SystemExit(f"graph validation failed: {json.dumps(validation, sort_keys=True)}")

        external = manifest.get("external_a2l_reference") or {}
        if external.get("is_target_proof") is not False:
            raise SystemExit("external V6 A2L reference must remain donor-only")
        if external.get("target_address_join_eligible") is not False:
            raise SystemExit("unpaired V6 A2L must not be eligible for target address joins")
        if external.get("target_stage4_image_pairing") != "NONE":
            raise SystemExit("V6 A2L must remain unpaired to all Stage-4 images")

        images = {x.get("fid"): x for x in (manifest.get("images") or [])}
        if images.get("2XHK1Q4DP", {}).get("direct_reader_candidate_count") != "NOT_REQUESTED":
            raise SystemExit("14ME6B direct-reader scope changed from NOT_REQUESTED")
        if images.get("1TRKH1HN6", {}).get("query_link_count") is not None:
            raise SystemExit("Qashqai query enrichment was unexpectedly added")

        report = (package / "README_STAGE4_CHECKPOINT.md").read_text(encoding="utf-8")
        if "MCT-02" not in report or "unresolved_reader_boundary" not in report:
            raise SystemExit("MCT-02 unresolved boundary disclosure missing")
        if "NO_FIRST_CONSUMER_FOUND_IN_REUSED_BOUNDED_TRACE" not in report:
            raise SystemExit("MCT-02 stop reason missing")

        print(json.dumps({
            "archive_sha256": archive_sha,
            "nodes": len(nodes),
            "edges": len(edges),
            "validator": validation,
            "external_v6_a2l": "DONOR_ONLY_UNPAIRED",
            "qashqai_context_enrichment": "NOT_PROVIDED",
            "14me6b_direct_reader_scan": "NOT_REQUESTED",
            "mct_02": "UNRESOLVED_READER_BOUNDARY",
        }, sort_keys=True, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
