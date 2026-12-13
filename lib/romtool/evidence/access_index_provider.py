"""Optional evidence provider for static access/index artifacts.

Wraps tools/rom_access_indexer.py and tools/build_static_indices.py outputs.
Validates ROM MD5, listing SHA-256 and index TSV presence/hashes before
exposing any payload. Missing or mismatched inputs yield unavailable.
"""

from __future__ import annotations

import csv
import os
import re
from pathlib import Path
from typing import Any

from .provider import (
    AVAILABLE,
    EVIDENCE_CLASS_HEURISTIC,
    Provider,
    ProviderError,
    ProviderResult,
    sha256_file,
)

_HEX_EA = re.compile(r"^(?:0x)?([0-9A-Fa-f]{1,8})$")


class AccessIndexProvider(Provider):
    provider_id = "sh705x.access_index"
    evidence_class = EVIDENCE_CLASS_HEURISTIC

    def __init__(
        self,
        rom_path: str | os.PathLike[str],
        listing_path: str | os.PathLike[str],
        index_dir: str | os.PathLike[str] = "INDEX",
        expected_rom_md5: str = "46991697c502052752a2cabcb84c9e27",
        expected_listing_sha256: str = "148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549",
    ) -> None:
        self.rom_path = str(rom_path)
        self.listing_path = str(listing_path)
        self.index_dir = str(index_dir)
        self.expected_rom_md5 = expected_rom_md5
        self.expected_listing_sha256 = expected_listing_sha256
        self._index_files = [
            "wo65115_validation.tsv",
            "function_gbr_map.tsv",
            "catalog_179_consumer_summary.tsv",
        ]

    def _source_paths(self) -> list[str]:
        return [self.rom_path, self.listing_path] + [
            str(Path(self.index_dir) / name) for name in self._index_files
        ]

    def _source_hashes(self) -> dict[str, str]:
        hashes: dict[str, str] = {}
        for path in (self.rom_path, self.listing_path):
            p = Path(path)
            if p.exists():
                hashes[p.name] = sha256_file(p)
        for name in self._index_files:
            p = Path(self.index_dir) / name
            if p.exists():
                hashes[name] = sha256_file(p)
        return hashes

    def _probe_inputs(self) -> tuple[list[str], list[str], str]:
        import hashlib

        missing: list[str] = []
        mismatched: list[str] = []
        reason = ""

        rom = Path(self.rom_path)
        if not rom.exists():
            missing.append(self.rom_path)
        else:
            actual_md5 = hashlib.md5(rom.read_bytes()).hexdigest()
            if actual_md5.lower() != self.expected_rom_md5.lower():
                mismatched.append(self.rom_path)
                reason += "ROM MD5 mismatch; "

        lst = Path(self.listing_path)
        if not lst.exists():
            missing.append(self.listing_path)
        else:
            actual_lst_sha = sha256_file(lst)
            if actual_lst_sha.lower() != self.expected_listing_sha256.lower():
                mismatched.append(self.listing_path)
                reason += "listing SHA-256 mismatch; "

        for name in self._index_files:
            p = Path(self.index_dir) / name
            if not p.exists():
                missing.append(str(p))

        if missing or mismatched:
            return missing, mismatched, reason.rstrip("; ") or "source input validation failed"

        return [], [], ""

    def _load_payload(self) -> tuple[dict[str, Any], str | None]:
        payload: dict[str, Any] = {}
        for name in self._index_files:
            p = Path(self.index_dir) / name
            rows: list[dict[str, str]] = []
            with open(p, "r", encoding="utf-8", newline="") as stream:
                reader = csv.DictReader(stream, delimiter="\t")
                for row in reader:
                    rows.append(row)
            if not rows:
                raise ProviderError("index TSV contains a header but no data rows: {}".format(p))
            payload[name] = {
                "row_count": len(rows),
                "columns": list(rows[0].keys()) if rows else [],
                "first_row": rows[0] if rows else {},
            }
        reference = "INDEX/{}".format(", ".join(self._index_files))
        return payload, reference


__all__ = ["AccessIndexProvider"]
