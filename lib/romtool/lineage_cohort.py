#!/usr/bin/env python3
"""Deterministic normalizer for the MR18 table-cohort and function-lineage schemas.

The two published source reports describe the same decoded ROM images through
different schemas:

* ``nissan-mr18-table-cohort-report-v1`` carries a ``cohort`` array plus an
  ``excluded_or_separate`` array, and only some rows carry an explicit
  ``image_id``.
* ``nissan-mr18-function-lineage-inputs-v1`` carries an ``images`` array keyed
  by ``expected_sha256`` with no image identifier.

``lib/romtool/calibration_lineage.py`` requires a non-empty top-level
``image_ids`` array. This module reproduces the published WO90050 normalization
byte-for-byte from those two inputs and supports a ``--check`` comparison
against the archived result.

Evidence boundary: this is a provenance/interface transformation only. It does
not assign calibration semantics, units or lineage conclusions.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Mapping, Sequence

SCHEMA = "nissan-mr18-lineage-cohort-normalized-v1"
MANIFEST_SCHEMA = "nissan-mr18-lineage-cohort-normalization-manifest-v1"
COHORT_SCHEMA = "nissan-mr18-table-cohort-report-v1"
LINEAGE_SCHEMA = "nissan-mr18-function-lineage-inputs-v1"

# Text archived by the published WO90050 manifest. The effective rule below is
# narrower: an explicit cohort disposition decides inclusion first, so a
# cohort row marked excluded_secondary_architecture stays excluded even when the
# lineage role is lineage_candidate. The published output already behaves this
# way; preserving the archived wording keeps the manifest reproducible.
INCLUSION_CRITERIA = (
    "Include if cohort disposition == 'included' OR lineage role in "
    "('reference_target', 'lineage_candidate')"
)
INCLUDE_ROLES = frozenset({"reference_target", "lineage_candidate"})

# The archived normalized JSON and manifest were committed with CRLF line
# endings. The canonical serialization keeps them so regeneration is
# byte-identical on every platform.
CANONICAL_NEWLINE = "\r\n"

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT = ROOT / "EVIDENCE/NISSAN_ROM_FAMILY_INDEX/MR18_LINEAGE_COHORT_NORMALIZED_2026-12-04.json"
DEFAULT_MANIFEST = (
    ROOT / "EVIDENCE/NISSAN_ROM_FAMILY_INDEX/MR18_LINEAGE_COHORT_NORMALIZATION_MANIFEST_2026-12-04.json"
)
DEFAULT_DATE = "2026-12-04"


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _repo_relative(path: Path, root: Path) -> str | None:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return None


def source_bytes(path: Path, root: Path) -> bytes:
    """Return the committed bytes of a tracked file, else the working-tree bytes.

    Committed content is used so a pin does not change with the checkout's
    line-ending conversion. Untracked or non-repository inputs are hashed as
    stored.
    """
    relative = _repo_relative(path, root)
    if relative is not None:
        completed = subprocess.run(
            ["git", "-C", str(root), "show", "HEAD:" + relative],
            capture_output=True,
        )
        if completed.returncode == 0:
            return completed.stdout
    return path.read_bytes()


def record_path(path: Path, root: Path) -> str:
    """Record a source path in the archived repository-relative form."""
    relative = _repo_relative(path, root)
    text = relative if relative is not None else path.as_posix()
    return text.replace("/", "\\")


def dump_document(document: Mapping[str, Any]) -> bytes:
    text = json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False)
    # The archived files end at the closing brace with no trailing newline.
    return text.replace("\n", CANONICAL_NEWLINE).encode("utf-8")


def image_id_for_sha(decoded_sha256: str) -> str:
    digest = str(decoded_sha256 or "").strip().lower()
    if len(digest) != 64:
        raise ValueError("decoded ROM SHA-256 must be 64 hex characters, got {!r}".format(decoded_sha256))
    return "ROMIMG:" + digest[:16]


def _cohort_rows(cohort: Mapping[str, Any]) -> list[tuple[Mapping[str, Any], str]]:
    """Return each cohort row with the array it came from."""
    rows: list[tuple[Mapping[str, Any], str]] = []
    for field in ("cohort", "excluded_or_separate"):
        value = cohort.get(field)
        if value is None:
            continue
        if not isinstance(value, list):
            raise ValueError("cohort field {!r} must be a list".format(field))
        rows.extend((row, field) for row in value if isinstance(row, Mapping))
    return rows


def _lineage_rows(lineage: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    value = lineage.get("images")
    if value is None:
        return []
    if not isinstance(value, list):
        raise ValueError("lineage field 'images' must be a list")
    return [row for row in value if isinstance(row, Mapping)]


def build_normalized(
    cohort: Mapping[str, Any],
    lineage: Mapping[str, Any],
    *,
    cohort_path: str,
    cohort_sha256: str,
    lineage_path: str,
    lineage_sha256: str,
    date: str = DEFAULT_DATE,
) -> dict[str, Any]:
    """Build the normalized cohort document from both published schemas."""
    entries: dict[str, dict[str, Any]] = {}
    ids_by_sha: dict[str, set[str]] = {}
    shas_by_id: dict[str, set[str]] = {}

    # Only cohort rows that carry an explicit image_id participate. Rows without
    # one (the EE310 exclusion note) cannot be joined without inferring an
    # identity from a label; the archived output likewise leaves them out.
    for row, field in _cohort_rows(cohort):
        image_id = row.get("image_id")
        decoded = str(row.get("decoded_rom_sha256") or "").strip().lower()
        if not image_id:
            continue
        if len(decoded) != 64:
            raise ValueError("cohort row {!r} lacks a decoded_rom_sha256".format(image_id))
        image_id = str(image_id)
        entry = entries.setdefault(image_id, {"image_id": image_id, "decoded_rom_sha256": decoded, "sources": []})
        entry["cohort_label"] = row.get("label")
        # Rows from excluded_or_separate carry no role field; the archived
        # output records the containing array name as their cohort role.
        entry["cohort_role"] = row.get("role") or field
        entry["cohort_disposition"] = row.get("disposition")
        if "cohort" not in entry["sources"]:
            entry["sources"].append("cohort")
        ids_by_sha.setdefault(decoded, set()).add(image_id)
        shas_by_id.setdefault(image_id, set()).add(decoded)

    for row in _lineage_rows(lineage):
        decoded = str(row.get("expected_sha256") or "").strip().lower()
        image_id = str(row.get("image_id") or image_id_for_sha(decoded))
        entry = entries.setdefault(image_id, {"image_id": image_id, "decoded_rom_sha256": decoded, "sources": []})
        entry["lineage_label"] = row.get("cohort_label")
        entry["lineage_role"] = row.get("role")
        if "lineage" not in entry["sources"]:
            entry["sources"].append("lineage")
        ids_by_sha.setdefault(decoded, set()).add(image_id)
        shas_by_id.setdefault(image_id, set()).add(decoded)

    conflicts = [
        {"image_id": image_id, "decoded_rom_sha256s": sorted(shas)}
        for image_id, shas in sorted(shas_by_id.items())
        if len(shas) > 1
    ]
    duplicates = [
        {"decoded_rom_sha256": decoded, "image_ids": sorted(ids)}
        for decoded, ids in sorted(ids_by_sha.items())
        if len(ids) > 1
    ]
    conflicting_ids = {row["image_id"] for row in conflicts}
    duplicated_shas = {row["decoded_rom_sha256"] for row in duplicates}

    provenance: list[dict[str, Any]] = []
    image_ids: list[str] = []
    for image_id in sorted(entries):
        entry = entries[image_id]
        disposition = entry.get("cohort_disposition")
        lineage_role = entry.get("lineage_role")
        if disposition:
            include = disposition == "included"
            rationale = "cohort disposition={}; lineage role={}".format(disposition, lineage_role)
        else:
            include = lineage_role in INCLUDE_ROLES
            rationale = "lineage only; role={}".format(lineage_role)
        provenance.append(
            {
                "cohort_disposition": disposition,
                "cohort_label": entry.get("cohort_label"),
                "cohort_role": entry.get("cohort_role"),
                "decoded_rom_sha256": entry["decoded_rom_sha256"],
                "image_id": image_id,
                "include": include,
                "include_rationale": rationale,
                "lineage_label": entry.get("lineage_label"),
                "lineage_role": lineage_role,
                "sources": entry["sources"],
            }
        )
        if include and image_id not in conflicting_ids and entry["decoded_rom_sha256"] not in duplicated_shas:
            image_ids.append(image_id)

    return {
        "conflicts": conflicts,
        "date": date,
        "duplicates": duplicates,
        "image_ids": sorted(image_ids),
        "provenance": provenance,
        "schema": SCHEMA,
        "source_pins": {
            "cohort_report": {
                "path": cohort_path,
                "schema": str(cohort.get("schema") or ""),
                "sha256": cohort_sha256,
            },
            "function_lineage_inputs": {
                "path": lineage_path,
                "schema": str(lineage.get("schema") or ""),
                "sha256": lineage_sha256,
            },
        },
    }


def build_manifest(
    normalized: Mapping[str, Any],
    *,
    normalized_path: str,
    normalized_sha256: str,
    cohort: Mapping[str, Any],
    cohort_path: str,
    cohort_sha256: str,
    cohort_rows: int,
    lineage: Mapping[str, Any],
    lineage_path: str,
    lineage_sha256: str,
    lineage_rows: int,
    date: str = DEFAULT_DATE,
) -> dict[str, Any]:
    provenance = list(normalized.get("provenance") or [])
    return {
        "date": date,
        "inclusion_criteria": INCLUSION_CRITERIA,
        "output_files": {
            "normalized_json": {"path": normalized_path, "sha256": normalized_sha256},
        },
        "schema": MANIFEST_SCHEMA,
        "source_files": {
            "cohort_report": {
                "path": cohort_path,
                "rows": cohort_rows,
                "schema": str(cohort.get("schema") or ""),
                "sha256": cohort_sha256,
            },
            "function_lineage_inputs": {
                "path": lineage_path,
                "rows": lineage_rows,
                "schema": str(lineage.get("schema") or ""),
                "sha256": lineage_sha256,
            },
        },
        "statistics": {
            "cohort_images": len({row["image_id"] for row, _ in _cohort_rows(cohort) if row.get("image_id")}),
            "duplicate_image_ids": len(normalized.get("duplicates") or []),
            "excluded_images": len([row for row in provenance if not row.get("include")]),
            "image_id_conflicts": len(normalized.get("conflicts") or []),
            "included_images": len(normalized.get("image_ids") or []),
            "lineage_images": lineage_rows,
            "unified_entries": len(provenance),
            "unique_shas": len({row["decoded_rom_sha256"] for row in provenance}),
        },
    }


def generate(
    cohort_file: Path,
    lineage_file: Path,
    *,
    root: Path = ROOT,
    date: str = DEFAULT_DATE,
    out_file: Path = DEFAULT_OUT,
    manifest_file: Path = DEFAULT_MANIFEST,
) -> dict[str, Any]:
    """Regenerate the normalized document and manifest from the two sources."""
    cohort_bytes = source_bytes(cohort_file, root)
    lineage_bytes = source_bytes(lineage_file, root)
    cohort = json.loads(cohort_bytes.decode("utf-8"))
    lineage = json.loads(lineage_bytes.decode("utf-8"))
    if not isinstance(cohort, Mapping) or not isinstance(lineage, Mapping):
        raise ValueError("both inputs must be JSON objects")

    normalized = build_normalized(
        cohort,
        lineage,
        cohort_path=record_path(cohort_file, root),
        cohort_sha256=sha256_bytes(cohort_bytes),
        lineage_path=record_path(lineage_file, root),
        lineage_sha256=sha256_bytes(lineage_bytes),
        date=date,
    )
    normalized_bytes = dump_document(normalized)
    manifest = build_manifest(
        normalized,
        normalized_path=record_path(out_file, root),
        normalized_sha256=sha256_bytes(normalized_bytes),
        cohort=cohort,
        cohort_path=record_path(cohort_file, root),
        cohort_sha256=sha256_bytes(cohort_bytes),
        cohort_rows=len(_cohort_rows(cohort)),
        lineage=lineage,
        lineage_path=record_path(lineage_file, root),
        lineage_sha256=sha256_bytes(lineage_bytes),
        lineage_rows=len(_lineage_rows(lineage)),
        date=date,
    )
    return {
        "normalized": normalized,
        "normalized_bytes": normalized_bytes,
        "manifest": manifest,
        "manifest_bytes": dump_document(manifest),
    }


def check_against(result: Mapping[str, Any], *, out_file: Path, manifest_file: Path) -> dict[str, Any]:
    """Compare generated bytes with the archived outputs."""
    report: dict[str, Any] = {"status": "match", "differences": []}
    for label, path, generated in (
        ("normalized_json", out_file, result["normalized_bytes"]),
        ("manifest", manifest_file, result["manifest_bytes"]),
    ):
        if not path.is_file():
            report["differences"].append({"output": label, "reason": "missing_published_file", "path": str(path)})
            continue
        published = path.read_bytes()
        if published == generated:
            continue
        report["differences"].append(
            {
                "output": label,
                "reason": "byte_mismatch",
                "path": str(path),
                "published_sha256": sha256_bytes(published),
                "generated_sha256": sha256_bytes(generated),
                "published_bytes": len(published),
                "generated_bytes": len(generated),
            }
        )
    if report["differences"]:
        report["status"] = "mismatch"
    return report


def write_outputs(result: Mapping[str, Any], *, out_file: Path, manifest_file: Path) -> None:
    for path, payload in ((out_file, result["normalized_bytes"]), (manifest_file, result["manifest_bytes"])):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--cohort", required=True, help="Published nissan-mr18-table-cohort-report-v1 JSON")
    parser.add_argument("--lineage-inputs", required=True, help="Published nissan-mr18-function-lineage-inputs-v1 JSON")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="Normalized JSON output path")
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST), help="Normalization manifest output path")
    parser.add_argument("--date", default=DEFAULT_DATE, help="Normalization date recorded in both outputs")
    parser.add_argument("--root", default=str(ROOT), help="Repository root used for source pins and path records")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Compare regenerated bytes with the files at --out/--manifest instead of writing them",
    )
    args = parser.parse_args(argv)

    result = generate(
        Path(args.cohort),
        Path(args.lineage_inputs),
        root=Path(args.root),
        date=args.date,
        out_file=Path(args.out),
        manifest_file=Path(args.manifest),
    )
    summary: dict[str, Any] = {
        "image_ids": result["normalized"]["image_ids"],
        "unified_entries": len(result["normalized"]["provenance"]),
        "normalized_sha256": sha256_bytes(result["normalized_bytes"]),
        "manifest_sha256": sha256_bytes(result["manifest_bytes"]),
    }
    if args.check:
        report = check_against(result, out_file=Path(args.out), manifest_file=Path(args.manifest))
        report.update({"image_ids": summary["image_ids"], "published_check": True})
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0 if report["status"] == "match" else 1

    write_outputs(result, out_file=Path(args.out), manifest_file=Path(args.manifest))
    summary.update({"status": "written", "out": args.out, "manifest": args.manifest})
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
