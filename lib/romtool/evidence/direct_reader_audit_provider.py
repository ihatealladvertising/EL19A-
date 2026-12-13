"""Pinned import of previously audited direct-reader evidence (WO70090).

This provider consumes closed, Stage-16 listing-derived TSVs. It does not rescan
the EL19A target or claim the listed bytes were independently re-read from ROM.
"""
from __future__ import annotations

import csv
import hashlib
from pathlib import Path
from typing import Any


OBJECT_COLUMNS = {
    "object_id", "address", "end_exclusive", "bytes", "storage",
    "endianness", "dimensions", "payload_sha256", "byte_source",
    "reader_paths", "index_or_axis_contract", "observed_target_payload",
    "software_disposition", "confidence", "unresolved_boundary",
}
TARGET_DECODED_ROM_SHA256 = "bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a"
TARGET_STAGE16_LST_SHA256 = "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549"


PATH_COLUMNS = {
    "path_id", "object_id", "reader_pc_or_block", "routine_or_block",
    "pointer_or_base", "instruction_and_offset", "index_or_query",
    "branch_or_gate", "result_or_first_consumer", "evidence_boundary",
}


def git_blob_sha1(data: bytes) -> str:
    """Return the exact Git blob SHA-1 (header plus content), not a file SHA-1."""
    header = f"blob {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data).hexdigest()


def _read_pinned_tsv(path: str | Path, expected_blob_sha1: str, required_columns: set[str]):
    source = Path(path)
    raw = source.read_bytes()
    working_tree_blob_sha1 = git_blob_sha1(raw)
    expected = str(expected_blob_sha1 or "").lower()
    payload = raw
    normalized_line_endings = False
    observed = working_tree_blob_sha1
    if len(expected) != 40 or observed != expected:
        # core.autocrlf=true expands pinned LF blobs into CRLF worktree files.
        # Accept that conversion only when CRLF->LF reproduces the exact pinned
        # Git object. Do not normalize lone CR bytes, mixed endings, or content.
        normalized = raw.replace(b"\\r\\n", b"\\n")
        if (
            len(expected) == 40
            and b"\\r\\n" in raw
            and b"\\r" not in normalized
            and git_blob_sha1(normalized) == expected
        ):
            payload = normalized
            observed = expected
            normalized_line_endings = True
        else:
            raise ValueError(
                f"Git blob SHA-1 mismatch for {source.name}: expected {expected!r}, "
                f"observed worktree {working_tree_blob_sha1}, "
                f"observed CRLF-normalized {git_blob_sha1(normalized)}"
            )
    text = payload.decode("utf-8-sig")
    rows = list(csv.DictReader(text.splitlines(), delimiter="\t"))
    if not rows:
        raise ValueError(f"{source.name} has no data rows")
    missing = required_columns - set(rows[0])
    if missing:
        raise ValueError(f"{source.name} missing required columns: {sorted(missing)}")
    return {
        "path": str(source),
        "name": source.name,
        "git_blob_sha1": observed,
        "working_tree_git_blob_sha1": working_tree_blob_sha1,
        "size_bytes": len(raw),
        "git_blob_payload_size_bytes": len(payload),
        "line_ending_normalization_applied": normalized_line_endings,
        "rows": rows,
    }


def _parse_address(value: str) -> int:
    return int(str(value).strip(), 16)


def _parse_object_ids(value: str, known_ids: set[str]) -> list[str]:
    text = str(value or "").strip()
    if not text:
        return []
    resolved = []
    for part in text.split(","):
        token = part.strip()
        if ".." in token:
            first, last = (x.strip() for x in token.split("..", 1))
            prefix = first.rsplit("-", 1)[0] + "-"
            a = int(first.rsplit("-", 1)[1])
            b = int(last.rsplit("-", 1)[1])
            resolved.extend(f"{prefix}{n:03d}" for n in range(a, b + 1))
        else:
            resolved.append(token)
    unknown = sorted(set(resolved) - known_ids)
    if unknown:
        raise ValueError(f"reader-path row references unknown object IDs: {unknown}")
    return resolved


def load_direct_reader_audit(
    object_register_path: str | Path,
    access_paths_path: str | Path,
    *,
    expected_object_blob_sha1: str,
    expected_paths_blob_sha1: str,
    expected_target_decoded_rom_sha256: str,
) -> dict:
    """Validate WO70090 TSVs and bind them to their original EL19A target identity."""
    if str(expected_target_decoded_rom_sha256 or "").lower() != TARGET_DECODED_ROM_SHA256:
        raise ValueError("WO70090 direct-reader audit target ROM SHA-256 does not match its pinned EL19A identity")
    object_source = _read_pinned_tsv(
        object_register_path, expected_object_blob_sha1, OBJECT_COLUMNS
    )
    path_source = _read_pinned_tsv(
        access_paths_path, expected_paths_blob_sha1, PATH_COLUMNS
    )
    object_rows = []
    objects_by_id = {}
    for row in object_source["rows"]:
        start = _parse_address(row["address"])
        end = _parse_address(row["end_exclusive"])
        size = int(row["bytes"])
        if end <= start or end - start != size:
            raise ValueError(
                f"{row['object_id']} has inconsistent address extent: "
                f"0x{start:X}..0x{end:X} vs {size} bytes"
            )
        if row["object_id"] in objects_by_id:
            raise ValueError(f"duplicate audited object ID: {row['object_id']}")
        raw_bytes_redecoded = False
        item = {
            **row,
            "address_value": start,
            "end_exclusive_value": end,
            "byte_extent": size,
            "address_space": "rom_ea",
            "discovery_class": "AUDITED_DIRECT_ROM_OBJECT",
            "audit_source_kind": "WO70090_STAGE16_LISTING_REGISTER",
            "source_git_blob_sha1": object_source["git_blob_sha1"],
            "source_byte_basis": row["byte_source"],
            "raw_rom_bytes_independently_redecoded": raw_bytes_redecoded,
            "physical_semantics": "UNRESOLVED" if "meaning" in row["unresolved_boundary"].lower() else "NOT_PROMOTED",
            "is_target_proof": False,
        }
        objects_by_id[row["object_id"]] = item
        object_rows.append(item)

    path_rows = []
    known = set(objects_by_id)
    for row in path_source["rows"]:
        object_ids = _parse_object_ids(row["object_id"], known)
        path_rows.append({
            **row,
            "object_ids": object_ids,
            "audit_source_kind": "WO70090_STAGE16_LISTING_ACCESS_PATH",
            "source_git_blob_sha1": path_source["git_blob_sha1"],
            "evidence_boundary": row["evidence_boundary"],
            "is_target_proof": False,
            "physical_semantics": "UNRESOLVED",
        })

    # Explicit non-duplicate regression anchors from already closed WOs.
    # These are evidence pointers, not a new target-reader census.
    regression_examples = [
        {
            "object_id": "WO90203-0x10BAE",
            "start": 0x10BAE,
            "end_exclusive": 0x10BBE,
            "byte_extent": 16,
            "access_class": "DIRECT_INDEXED_READ",
            "reader_pc": 0x5C93E,
            "index_expression": "U8[FFFF84AE] * 2",
            "overlap": {"object_id": "WO70090-DI-011", "start": 0x10BB8, "end_exclusive": 0x10BBE, "overlap_bytes": 6},
            "source_work_orders": ["WO90203"],
            "byte_source": "prior target trace and Stage-16 evidence; no new scan in this WO",
            "physical_semantics": "UNRESOLVED",
            "is_target_proof": False,
        },
        {
            "object_id": "WO90280-0x09392",
            "start": 0x09392,
            "end_exclusive": 0x093A0,
            "byte_extent": 14,
            "access_class": "BRANCH_SELECTED_PARAMETER_BLOCK",
            "reader_pc": "0xBF3A8–0xBF426",
            "index_expression": "five selector alternatives; separate increment/decrement operands",
            "source_work_orders": ["WO90280"],
            "byte_source": "prior target trace / pinned Stage-16 listing",
            "physical_semantics": "NOT_AN_AXIS_BACKED_LOOKUP; FUNCTIONAL_MEANING_UNRESOLVED",
            "is_target_proof": False,
        },
        {
            "object_id": "WO90280-0x0F316",
            "start": 0x0F316,
            "end_exclusive": 0x0F31E,
            "byte_extent": 8,
            "access_class": "PACKED_PARENT_WITH_TWO_INDEXED_SUBVECTORS",
            "subvectors": [
                {"start": 0x0F316, "end_exclusive": 0x0F31A, "byte_extent": 4, "reader_pc": "0x45BFC"},
                {"start": 0x0F31A, "end_exclusive": 0x0F31E, "byte_extent": 4, "reader_pc": "0x45C14"},
            ],
            "source_work_orders": ["WO90280"],
            "byte_source": "prior target trace / pinned Stage-16 listing",
            "physical_semantics": "UNRESOLVED",
            "is_target_proof": False,
        },
    ]
    return {
        "schema": "sh705x-audited-direct-reader-evidence-v1",
        "status": "available",
        "sources": {
            "object_register": {k: v for k, v in object_source.items() if k != "rows"},
            "access_paths": {k: v for k, v in path_source.items() if k != "rows"},
        },
        "object_count": len(object_rows),
        "reader_path_count": len(path_rows),
        "objects": object_rows,
        "reader_paths": path_rows,
        "regression_examples": regression_examples,
        "target_identity": {
            "decoded_rom_sha256": TARGET_DECODED_ROM_SHA256,
            "stage16_lst_sha256": TARGET_STAGE16_LST_SHA256,
        },
        "promotion_performed": False,
    }
