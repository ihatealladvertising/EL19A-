"""Deterministic priority-queue triage and WO90016/WO90017 decoded-SHA index dedup.

Read-only helper over `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/` artifacts
(`UNMATCHED_23710_PRIORITY_MANIFEST_*.tsv`, `nissan_rom_image_index.tsv`,
`nissan_external_catalogue_claims.tsv`) and `tools.sh705x_rom_loader`.

Never mutates frozen EVIDENCE manifests, image indexes, or raw binaries.
"""

from __future__ import annotations

import csv
import hashlib
import sys
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
_TOOLS_DIR = _REPO_ROOT / "tools"
for _p in (str(_REPO_ROOT), str(_TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from sh705x_rom_loader import load_any_rom, parse_nissan_metadata  # noqa: E402

SCHEMA_QUEUE_TRIAGE = "nissan-unmatched-queue-triage-v1"
SCHEMA_DEDUP_SCAN = "nissan-decoded-sha-dedup-v1"


def _read_tsv(path: Path) -> List[dict]:
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def _split_semi(raw: Optional[str]) -> List[str]:
    return [x.strip() for x in str(raw or "").split(";") if x.strip()]


def load_image_index_lookup(image_index_tsv: Path) -> Dict[str, Any]:
    """Load `nissan_rom_image_index.tsv` keyed by both `image_id` and `decoded_rom_sha256`."""
    rows = _read_tsv(image_index_tsv)
    by_id: Dict[str, dict] = {}
    by_sha: Dict[str, List[dict]] = {}
    for row in rows:
        iid = (row.get("image_id") or "").strip()
        sha = (row.get("decoded_rom_sha256") or "").strip().lower()
        if iid:
            by_id[iid] = row
        if sha:
            by_sha.setdefault(sha, []).append(row)
    return {"row_count": len(rows), "by_id": by_id, "by_sha": by_sha}


def triage_unmatched_queue(
    *,
    unmatched_tsv: Path,
    image_index_tsv: Path,
    external_claims_tsv: Optional[Path] = None,
    require_full_geometry: bool = False,
    zero_claims_only: bool = False,
    cpu_filter: Optional[str] = None,
    limit: Optional[int] = None,
) -> dict:
    """Join `UNMATCHED_23710_PRIORITY_MANIFEST` rows with CPU/FID/source context and stratify."""
    unmatched_rows = _read_tsv(unmatched_tsv)
    idx = load_image_index_lookup(image_index_tsv)
    by_id = idx["by_id"]

    claims_loaded = bool(external_claims_tsv is not None and external_claims_tsv.exists())
    claims_by_pn: Dict[str, List[dict]] = {}
    if claims_loaded and external_claims_tsv is not None:
        for c in _read_tsv(external_claims_tsv):
            pn = (c.get("part_number") or c.get("ecu_part_number") or "").strip().upper()
            if pn:
                claims_by_pn.setdefault(pn, []).append(dict(c))

    cpu_counts: Counter = Counter()
    fg_cpu_counts: Counter = Counter()
    enriched: List[dict] = []

    for row in unmatched_rows:
        image_ids = _split_semi(row.get("image_ids"))
        cpus: Set[str] = set()
        fids: Set[str] = set()
        loaders: Set[str] = set()
        source_paths: List[str] = []
        for iid in image_ids:
            img = by_id.get(iid)
            if not img:
                continue
            cpus.update(_split_semi(img.get("cpu_tags")))
            fids.update(_split_semi(img.get("fid_values")))
            loaders.update(_split_semi(img.get("loader_values")))
            for sp in _split_semi(img.get("source_paths")):
                if sp not in source_paths:
                    source_paths.append(sp)

        fg_count = int(row.get("full_geometry_image_count") or 0)
        obs_count = int(row.get("full_geometry_table_observation_count") or 0)
        ext_claims = int(row.get("external_claim_count") or 0)
        rank = int(row.get("rank") or 0)
        pn_str = (row.get("part_number") or "").strip()
        matched_claim_rows = [dict(c) for c in claims_by_pn.get(pn_str.upper(), [])]
        claim_sources = sorted(
            {
                str(c.get("source_type") or "").strip()
                for c in matched_claim_rows
                if str(c.get("source_type") or "").strip()
            }
        )
        matched_claim_count = len(matched_claim_rows)
        claim_discrepancy = (ext_claims - matched_claim_count) if claims_loaded else None

        cpu_key = ";".join(sorted(cpus)) or "UNSPECIFIED_CPU"
        cpu_counts[cpu_key] += 1
        if fg_count > 0:
            fg_cpu_counts[cpu_key] += 1

        if require_full_geometry and fg_count <= 0:
            continue
        if zero_claims_only and (ext_claims > 0 or matched_claim_count > 0):
            continue
        if cpu_filter and not any(cpu_filter.upper() in c.upper() for c in cpus):
            continue

        enriched.append(
            {
                "rank": rank,
                "part_number": pn_str,
                "suffix": (row.get("suffix") or "").strip(),
                "full_geometry_image_count": fg_count,
                "full_geometry_table_observation_count": obs_count,
                "external_claim_count": ext_claims,
                "matched_external_claim_rows": matched_claim_count,
                "claim_count_discrepancy": claim_discrepancy,
                "claim_sources": claim_sources,
                "external_claims": matched_claim_rows,
                "distinct_decoded_rom_hash_count": int(row.get("distinct_decoded_rom_hash_count") or 0),
                "cpu_tags": sorted(cpus),
                "fid_values": sorted(fids),
                "loader_values": sorted(loaders),
                "decoded_rom_sha256_values": _split_semi(row.get("decoded_rom_sha256_values")),
                "image_ids": image_ids,
                "sample_source_paths": source_paths[:8],
            }
        )

    enriched.sort(
        key=lambda r: (
            -r["full_geometry_image_count"],
            -r["full_geometry_table_observation_count"],
            r["external_claim_count"],
            r["rank"],
            r["part_number"],
        )
    )
    if limit is not None and limit >= 0:
        enriched = enriched[:limit]

    return {
        "schema": SCHEMA_QUEUE_TRIAGE,
        "summary": {
            "total_unmatched_rows": len(unmatched_rows),
            "image_index_rows": idx["row_count"],
            "external_claims_loaded": claims_loaded,
            "external_claim_rows_loaded": sum(len(v) for v in claims_by_pn.values()),
            "selected_count": len(enriched),
            "targets_with_matched_claims": sum(1 for r in enriched if r["matched_external_claim_rows"] > 0),
            "targets_with_claim_count_discrepancy": sum(
                1 for r in enriched if r["claim_count_discrepancy"] not in (None, 0)
            ),
            "full_geometry_total": sum(fg_cpu_counts.values()),
            "cpu_distribution_all": dict(sorted(cpu_counts.items())),
            "cpu_distribution_full_geometry": dict(sorted(fg_cpu_counts.items())),
            "filters": {
                "require_full_geometry": require_full_geometry,
                "zero_claims_only": zero_claims_only,
                "cpu_filter": cpu_filter,
                "limit": limit,
            },
        },
        "targets": enriched,
    }


def _iter_candidate_specs(paths: Sequence[Path]) -> List[str]:
    """Expand files, directories, and multi-member `.zip` archives into loader specs."""
    specs: List[str] = []
    exts = {".bin", ".dat", ".s19", ".mot", ".srec", ".hex", ".ihex", ".ols", ".zip"}

    def _add_zip(zp: Path) -> None:
        try:
            with zipfile.ZipFile(zp) as zf:
                members = [m.filename for m in zf.infolist() if not m.is_dir()]
            for mem in sorted(members):
                if Path(mem).suffix.lower() in {".bin", ".dat", ".s19", ".mot", ".srec", ".hex", ".ihex", ".ols"}:
                    specs.append(f"{zp}!{mem}")
        except (OSError, zipfile.BadZipFile):
            specs.append(str(zp))

    for p in paths:
        if "!" in str(p):
            specs.append(str(p))
            continue
        if p.is_dir():
            for child in sorted(p.rglob("*")):
                if not child.is_file():
                    continue
                if child.suffix.lower() == ".zip":
                    _add_zip(child)
                elif child.suffix.lower() in exts:
                    specs.append(str(child))
        elif p.is_file():
            if p.suffix.lower() == ".zip":
                _add_zip(p)
            else:
                specs.append(str(p))
    return specs


def scan_and_dedup_against_image_index(
    input_paths: Sequence[Path],
    *,
    image_index_tsv: Path,
) -> dict:
    """Decode local ROM/DAT/ZIP artifacts and classify ALREADY_INDEXED vs NEW_UNINDEXED by decoded SHA-256."""
    idx = load_image_index_lookup(image_index_tsv)
    by_sha = idx["by_sha"]
    specs = _iter_candidate_specs(input_paths)

    records: List[dict] = []
    seen_new_shas: Dict[str, str] = {}
    counts: Counter = Counter()

    for spec in specs:
        try:
            rom = load_any_rom(Path(spec))
            decoded_sha = hashlib.sha256(rom).hexdigest().lower()
            meta = parse_nissan_metadata(rom)
            existing = by_sha.get(decoded_sha, [])
            if existing:
                status = "ALREADY_INDEXED"
            elif decoded_sha in seen_new_shas:
                status = "DUPLICATE_OF_NEW_UNINDEXED"
            else:
                status = "NEW_UNINDEXED"
                seen_new_shas[decoded_sha] = spec
            counts[status] += 1
            records.append(
                {
                    "spec": spec,
                    "status": status,
                    "decoded_rom_sha256": decoded_sha,
                    "rom_size_bytes": len(rom),
                    "fid": meta.get("fid") or "",
                    "cpu": meta.get("cpu") or "",
                    "existing_image_ids": sorted({r.get("image_id", "") for r in existing if r.get("image_id")}),
                    "existing_rom_codes": sorted(
                        {c for r in existing for c in _split_semi(r.get("observed_rom_codes"))}
                    ),
                    "duplicate_of_spec": seen_new_shas.get(decoded_sha) if status == "DUPLICATE_OF_NEW_UNINDEXED" else None,
                    "error": "",
                }
            )
        except Exception as exc:
            counts["LOAD_REJECTED"] += 1
            records.append(
                {
                    "spec": spec,
                    "status": "LOAD_REJECTED",
                    "decoded_rom_sha256": "",
                    "rom_size_bytes": 0,
                    "fid": "",
                    "cpu": "",
                    "existing_image_ids": [],
                    "existing_rom_codes": [],
                    "duplicate_of_spec": None,
                    "error": str(exc),
                }
            )

    return {
        "schema": SCHEMA_DEDUP_SCAN,
        "summary": {
            "total_specs": len(specs),
            "already_indexed": counts["ALREADY_INDEXED"],
            "new_unindexed": counts["NEW_UNINDEXED"],
            "duplicate_of_new_unindexed": counts["DUPLICATE_OF_NEW_UNINDEXED"],
            "load_rejected": counts["LOAD_REJECTED"],
            "unique_new_decoded_hashes": len(seen_new_shas),
        },
        "records": records,
    }
