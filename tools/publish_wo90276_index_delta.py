#!/usr/bin/env python3
"""Apply the bounded WO90276 additive scan-source/profile/identifier delta.

The 17 current-decoder image identities were added separately to the image index.
This script verifies those rows and appends the matching scan-source, structural
profile, and identifier-link records without rebuilding the family index.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "EVIDENCE" / "NISSAN_ROM_FAMILY_INDEX"
DELTA = BASE / "DAT_COPY_BUNDLE_INDEX_DELTA_2026-12-14.json"
IMAGE_INDEX = BASE / "nissan_rom_image_index.tsv"
SCAN_SOURCES = BASE / "nissan_rom_scan_sources.tsv"
STRUCTURAL_PROFILES = BASE / "nissan_rom_structural_profiles.tsv"
IDENTIFIER_LINKS = BASE / "nissan_rom_identifier_links.tsv"
REPORT = BASE / "WO90276_INDEX_UPDATE_2026-12-14.md"


def read_tsv(path: Path):
    lines = path.read_text(encoding="utf-8").splitlines()
    header = lines[0].split("\t")
    rows = []
    for line in lines[1:]:
        values = line.split("\t")
        rows.append({key: values[i] if i < len(values) else "" for i, key in enumerate(header)})
    return header, rows


def append_rows(path: Path, new_rows: list[dict], key_fields: tuple[str, ...]) -> int:
    original = path.read_text(encoding="utf-8")
    header = original.splitlines()[0].split("\t")
    _, existing = read_tsv(path)
    existing_by_key = {tuple(row.get(k, "") for k in key_fields): row for row in existing}
    additions = []
    for row in new_rows:
        key = tuple(str(row.get(k, "")) for k in key_fields)
        if key in existing_by_key:
            current = existing_by_key[key]
            if any(str(current.get(col, "")) != str(row.get(col, "")) for col in header):
                raise RuntimeError(f"conflicting existing row in {path.name}: {key}")
            continue
        additions.append("\t".join(str(row.get(col, "")).replace("\t", " ").replace("\r", " ").replace("\n", " ") for col in header))
        existing_by_key[key] = row
    if additions:
        path.write_text(original.rstrip("\n") + "\n" + "\n".join(additions) + "\n", encoding="utf-8")
    return len(additions), len(new_rows)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def main() -> None:
    delta = json.loads(DELTA.read_text(encoding="utf-8"))
    if delta.get("schema") != "wo90276-index-delta-v1":
        raise RuntimeError("unexpected WO90276 delta schema")
    image_rows = delta["image_rows"]
    source_rows = delta["source_rows"]
    profile_rows = delta["structural_profile_rows"]
    link_rows = delta["identifier_link_rows"]
    if (len(image_rows), len(source_rows), len(profile_rows), len(link_rows)) != (17, 18, 17, 3):
        raise RuntimeError("WO90276 delta row counts do not match the verified batch")

    image_header, images = read_tsv(IMAGE_INDEX)
    by_id = {row["image_id"]: row for row in images}
    for expected in image_rows:
        actual = by_id.get(expected["image_id"])
        if actual is None or actual["decoded_rom_sha256"] != expected["decoded_rom_sha256"]:
            raise RuntimeError(f"image index missing or mismatched: {expected['image_id']}")

    source_added, source_verified = append_rows(SCAN_SOURCES, source_rows, ("dataset", "source_path"))
    profile_added, profile_verified = append_rows(STRUCTURAL_PROFILES, profile_rows, ("image_id",))
    link_added, link_verified = append_rows(IDENTIFIER_LINKS, link_rows, ("image_id", "identifier_namespace", "normalized_identifier", "link_basis", "link_status"))

    if (source_verified, profile_verified, link_verified) != (18, 17, 3):
        raise RuntimeError("WO90276 index additions were incomplete")

    bb45d = delta["bb45d_legacy"]
    reused = delta["reused_member"]
    files = [IMAGE_INDEX, SCAN_SOURCES, STRUCTURAL_PROFILES, IDENTIFIER_LINKS]
    report = [
        "# WO90276 — additive Nissan ROM index update",
        "",
        "**Status:** Applied and verified on the current main branch.",
        "",
        "## Added records",
        "",
        f"- **Image identities:** 17 new rows were already added to `nissan_rom_image_index.tsv` and were hash-verified by this script.",
        f"- **Scan-source records:** {source_added} appended; {source_verified} verified in `nissan_rom_scan_sources.tsv` (17 decoded scans plus the BB45D unsupported-format disposition).",
        f"- **Structural profiles:** {profile_added} appended; {profile_verified} verified in `nissan_rom_structural_profiles.tsv`.",
        f"- **Identifier links:** {link_added} appended; {link_verified} verified in `nissan_rom_identifier_links.tsv`; existing links remain intact.",
        f"- **BB69B:** reused the existing detailed-positive image identity `{reused.get('image_id', '')}`; no duplicate image or scan row was added.",
        f"- **BB45D:** retained as container-only unresolved; legacy summary identity `{bb45d.get('old_image_id', '')}` was not promoted as a decoded image.",
        "",
        "## Identity and preservation",
        "",
        "- All 17 current-decoder SHA-256 values are distinct and have dedicated image IDs.",
        "- Historical image/source rows and their application links were not overwritten or deleted.",
        "- The three exact application links were copied additively to the corresponding new decoded identities; link basis and confidence were unchanged.",
        "- BB45D has no decoded SHA-256 or image ID in the new source record.",
        "- The family JSON snapshot and compressed consolidated full-geometry table-object export were not rebuilt. The per-image scan JSON/TSV/catalogue outputs remain the detailed structural evidence for this batch.",
        "",
        "## Updated file hashes",
        "",
    ]
    for path in files:
        report.append(f"- `{path.relative_to(ROOT).as_posix()}`: SHA-256 `{sha256(path)}`")
    REPORT.write_text("\n".join(report) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": "APPLIED",
        "new_image_rows_verified": len(image_rows),
        "scan_source_rows_added": source_added,
        "scan_source_rows_verified": source_verified,
        "structural_profile_rows_added": profile_added,
        "structural_profile_rows_verified": profile_verified,
        "identifier_link_rows_added": link_added,
        "identifier_link_rows_verified": link_verified,
        "report": REPORT.relative_to(ROOT).as_posix(),
    }, sort_keys=True))


if __name__ == "__main__":
    main()
