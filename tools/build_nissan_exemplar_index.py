#!/usr/bin/env python3
"""Build a function-role exemplar index from saved Nissan scans and XML crosswalks."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for candidate in (str(ROOT), str(ROOT / "tools")):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

from lib.romtool.context_scan import atomic_write_gzip_json, atomic_write_json  # noqa: E402
from lib.romtool.exemplar_templates import build_exemplar_index  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build a read-only Nissan cross-ROM function-role exemplar index."
    )
    parser.add_argument(
        "--scan-dir",
        default="EVIDENCE/NISSAN_ROM_FAMILY_INDEX/workbench/scans",
        help="Directory containing saved *.catalogue.json scan exports",
    )
    parser.add_argument(
        "--crosswalk",
        default="EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_xml_table_payload_crosswalk.tsv.gz",
        help="Exact-FID XML table crosswalk TSV.GZ",
    )
    parser.add_argument(
        "--family-index",
        default="EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_family_index.json",
        help="Family index JSON used to attach candidate-component context",
    )
    parser.add_argument(
        "--no-family-index",
        action="store_true",
        help="Build without candidate-component context",
    )
    parser.add_argument("--out", required=True, help="Output .json or .json.gz index path")
    parser.add_argument("--root", default=str(ROOT), help="Repository root for relative paths")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    scan_dir = Path(args.scan_dir)
    if not scan_dir.is_absolute():
        scan_dir = root / scan_dir
    crosswalk = Path(args.crosswalk)
    if not crosswalk.is_absolute():
        crosswalk = root / crosswalk
    if not crosswalk.is_file() and crosswalk.name.endswith(".tsv.gz"):
        uncompressed = crosswalk.with_suffix("")
        if uncompressed.is_file():
            crosswalk = uncompressed
    family_index = None
    if not args.no_family_index:
        family_index = Path(args.family_index)
        if not family_index.is_absolute():
            family_index = root / family_index
    output = Path(args.out)
    if not output.is_absolute():
        output = root / output
    catalogues = sorted(scan_dir.glob("*.catalogue.json"))
    if not catalogues:
        parser.error("no *.catalogue.json files found in {}".format(scan_dir))
    if not crosswalk.is_file():
        parser.error("crosswalk file does not exist: {}".format(crosswalk))
    if family_index is not None and not family_index.is_file():
        parser.error("family index file does not exist: {}".format(family_index))

    index = build_exemplar_index(catalogues, crosswalk, family_index)
    if output.suffix.lower() == ".gz":
        artifact = atomic_write_gzip_json(output, index)
    else:
        artifact = atomic_write_json(output, index)
    print(json.dumps({
        "index_path": artifact.get("path", str(output)),
        "index_sha256": artifact.get("sha256"),
        "catalogue_count": index["source_corpus"]["catalogue_count"],
        "function_profile_count": index["source_corpus"]["function_profile_count"],
        "unique_exact_fid_definition_count": index["source_corpus"]["unique_exact_fid_definition_count"],
        "definition_attachment_count": index["source_corpus"]["definition_attachment_count"],
        "family_image_count": index["source_corpus"]["family_image_count"],
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
