#!/usr/bin/env python3
"""CLI for pure-binary axis payload profiling, cross-ROM reader/axis lineage,
RomRaider XML binary observability auditing, and unmatched queue/dedup triage.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Optional, Sequence

TOOLS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TOOLS_DIR.parent
for _p in (str(REPO_ROOT), str(TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from lib.romtool.cross_rom_axis_reader import (  # noqa: E402
    DEFAULT_EL19A_SHA256,
    DEFAULT_MIN_CAL_ADDR,
    audit_xml_against_rom_profile,
    compare_rom_profiles,
    profile_rom_tables_and_readers,
)
from lib.romtool.queue_triage import (  # noqa: E402
    scan_and_dedup_against_image_index,
    triage_unmatched_queue,
)
from sh705x_discovery_v2 import atomic_write_json  # noqa: E402
from sh705x_rom_loader import load_any_rom, read_container_bytes  # noqa: E402


def _load_profile(
    rom_spec: str,
    *,
    enhanced_window: int,
    index_dir: Optional[Path],
    min_cal_addr: int,
    enable_cfg: bool = True,
) -> dict:
    rom = load_any_rom(Path(rom_spec))
    container_path = Path(rom_spec.split("!", 1)[0]) if "!" in rom_spec else Path(rom_spec)
    try:
        raw_bytes, _ = read_container_bytes(container_path)
        raw_sha = hashlib.sha256(raw_bytes).hexdigest().lower()
    except OSError:
        raw_sha = hashlib.sha256(rom).hexdigest().lower()
    return profile_rom_tables_and_readers(
        rom,
        rom_label=str(rom_spec),
        raw_container_sha256=raw_sha,
        enhanced_window=enhanced_window,
        index_dir=index_dir,
        expected_el19a_sha256=DEFAULT_EL19A_SHA256,
        min_cal_addr=min_cal_addr,
        enable_cfg=enable_cfg,
    )


def _build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="SH705x axis-payload, reader-lineage, XML-audit & queue triage CLI")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_prof = sub.add_parser("profile", help="Extract pure-binary table, axis payload, and reader/scalar profile")
    p_prof.add_argument("--rom", required=True, help="ROM path or archive!member spec")
    p_prof.add_argument("--out", required=True, type=Path, help="Output JSON report path")
    p_prof.add_argument("--index-dir", type=Path, default=Path("INDEX"))
    p_prof.add_argument("--no-index", action="store_true")
    p_prof.add_argument("--no-cfg", action="store_true", help="Disable bounded v0.2 CFG reader tracking")
    p_prof.add_argument("--enhanced-window", type=int, default=128)
    p_prof.add_argument("--min-cal-addr", type=lambda v: int(v, 0), default=DEFAULT_MIN_CAL_ADDR)

    p_cmp = sub.add_parser("compare", help="Compare 2+ ROMs jointly by table payload, axis breakpoints, and readers")
    p_cmp.add_argument("--rom", action="append", required=True, help="ROM spec (repeatable, >= 2)")
    p_cmp.add_argument("--out", required=True, type=Path, help="Output JSON report path")
    p_cmp.add_argument("--include-uniform", action="store_true", help="Include uniform single-byte payloads")
    p_cmp.add_argument("--index-dir", type=Path, default=Path("INDEX"))
    p_cmp.add_argument("--no-index", action="store_true")
    p_cmp.add_argument("--no-cfg", action="store_true", help="Disable bounded v0.2 CFG reader tracking")
    p_cmp.add_argument("--enhanced-window", type=int, default=128)
    p_cmp.add_argument("--min-cal-addr", type=lambda v: int(v, 0), default=DEFAULT_MIN_CAL_ADDR)

    p_aud = sub.add_parser("audit-xml", help="Audit RomRaider XML entries against pure-binary lookup + direct pool readers")
    p_aud.add_argument("--rom", required=True, help="Target ROM path or archive!member spec")
    p_aud.add_argument("--xml", required=True, type=Path, help="RomRaider XML definition file")
    p_aud.add_argument("--out", required=True, type=Path, help="Output JSON report path")
    p_aud.add_argument("--index-dir", type=Path, default=Path("INDEX"))
    p_aud.add_argument("--no-index", action="store_true")
    p_aud.add_argument("--no-cfg", action="store_true", help="Disable bounded v0.2 CFG reader tracking")
    p_aud.add_argument("--enhanced-window", type=int, default=128)
    p_aud.add_argument("--min-cal-addr", type=lambda v: int(v, 0), default=DEFAULT_MIN_CAL_ADDR)

    p_tri = sub.add_parser("queue-triage", help="Stratify UNMATCHED_23710 queue joined with image CPU/FID metadata")
    p_tri.add_argument(
        "--unmatched-tsv",
        type=Path,
        default=Path("EVIDENCE/NISSAN_ROM_FAMILY_INDEX/UNMATCHED_23710_PRIORITY_MANIFEST_2026-12-02.tsv"),
    )
    p_tri.add_argument(
        "--image-index-tsv",
        type=Path,
        default=Path("EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_image_index.tsv"),
    )
    p_tri.add_argument(
        "--external-claims-tsv",
        type=Path,
        default=Path("EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_external_catalogue_claims.tsv"),
    )
    p_tri.add_argument("--require-full-geometry", action="store_true")
    p_tri.add_argument("--zero-claims-only", action="store_true")
    p_tri.add_argument("--cpu", help="Optional substring filter on CPU tag (e.g. SH7058)")
    p_tri.add_argument("--limit", type=int)
    p_tri.add_argument("--out", required=True, type=Path)

    p_ded = sub.add_parser("dedup-scan", help="Check local BIN/DAT/ZIP files against nissan_rom_image_index decoded SHA-256")
    p_ded.add_argument("--input", action="append", required=True, type=Path, help="File, directory, or zip!member (repeatable)")
    p_ded.add_argument(
        "--image-index-tsv",
        type=Path,
        default=Path("EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_image_index.tsv"),
    )
    p_ded.add_argument("--out", required=True, type=Path)
    return ap


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = _build_parser()
    args = ap.parse_args(list(argv) if argv is not None else None)

    if args.cmd == "profile":
        idx_dir = None if args.no_index else args.index_dir
        prof = _load_profile(
            args.rom,
            enhanced_window=args.enhanced_window,
            index_dir=idx_dir,
            min_cal_addr=args.min_cal_addr,
            enable_cfg=not args.no_cfg,
        )
        atomic_write_json(args.out, prof)
        print(json.dumps({"out": str(args.out), **prof["summary"]}, sort_keys=True))
        return 0

    if args.cmd == "compare":
        idx_dir = None if args.no_index else args.index_dir
        profiles = [
            _load_profile(
                spec,
                enhanced_window=args.enhanced_window,
                index_dir=idx_dir,
                min_cal_addr=args.min_cal_addr,
                enable_cfg=not args.no_cfg,
            )
            for spec in args.rom
        ]
        res = compare_rom_profiles(profiles, include_uniform=args.include_uniform)
        atomic_write_json(args.out, res)
        print(json.dumps({"out": str(args.out), "pairs": [p["summary"] for p in res["pairwise_comparisons"]]}, sort_keys=True))
        return 0

    if args.cmd == "audit-xml":
        idx_dir = None if args.no_index else args.index_dir
        rom = load_any_rom(Path(args.rom))
        prof = _load_profile(
            args.rom,
            enhanced_window=args.enhanced_window,
            index_dir=idx_dir,
            min_cal_addr=args.min_cal_addr,
            enable_cfg=not args.no_cfg,
        )
        audit = audit_xml_against_rom_profile(args.xml, rom, profile=prof, rom_label=str(args.rom), index_dir=idx_dir)
        atomic_write_json(args.out, audit)
        print(json.dumps({"out": str(args.out), **audit["summary"]}, sort_keys=True))
        return 0

    if args.cmd == "queue-triage":
        res = triage_unmatched_queue(
            unmatched_tsv=args.unmatched_tsv,
            image_index_tsv=args.image_index_tsv,
            external_claims_tsv=args.external_claims_tsv,
            require_full_geometry=args.require_full_geometry,
            zero_claims_only=args.zero_claims_only,
            cpu_filter=args.cpu,
            limit=args.limit,
        )
        atomic_write_json(args.out, res)
        print(json.dumps({"out": str(args.out), **res["summary"]}, sort_keys=True))
        return 0

    if args.cmd == "dedup-scan":
        res = scan_and_dedup_against_image_index(args.input, image_index_tsv=args.image_index_tsv)
        atomic_write_json(args.out, res)
        print(json.dumps({"out": str(args.out), **res["summary"]}, sort_keys=True))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
