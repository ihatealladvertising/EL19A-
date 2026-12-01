"""Optional evidence provider for variant/cross-ROM metadata artifacts.

Wraps tools/analyze_el19a_el13a_diff.py and related variant/cross-ROM
comparison outputs. Validates source file presence and SHA-256 hashes before
exposing any payload. Donor/cross-architecture classes are kept explicit and
never promoted to target proof.
"""

from __future__ import annotations

import csv
import hashlib
import os
from pathlib import Path
from typing import Any

from .provider import (
    EVIDENCE_CLASS_CROSS_ARCH,
    EVIDENCE_CLASS_HEURISTIC,
    Provider,
    ProviderError,
    ProviderResult,
    sha256_file,
)


class VariantProvider(Provider):
    provider_id = "sh705x.variant_metadata"
    evidence_class = EVIDENCE_CLASS_CROSS_ARCH

    def __init__(
        self,
        source_paths: list[str | os.PathLike[str]],
        expected_hashes: dict[str, str] | None = None,
    ) -> None:
        self.source_paths = [str(p) for p in source_paths]
        self.expected_hashes = dict(expected_hashes or {})

    def _source_paths(self) -> list[str]:
        return list(self.source_paths)

    def _source_hashes(self) -> dict[str, str]:
        hashes: dict[str, str] = {}
        for path in self.source_paths:
            p = Path(path)
            if p.exists():
                hashes[p.name] = sha256_file(p)
        return hashes

    def _probe_inputs(self) -> tuple[list[str], list[str], str]:
        missing: list[str] = []
        mismatched: list[str] = []
        reason = ""

        for path in self.source_paths:
            p = Path(path)
            if not p.exists():
                missing.append(path)
                continue
            actual = sha256_file(p)
            expected = self.expected_hashes.get(p.name)
            if expected is not None and actual.lower() != expected.lower():
                mismatched.append(path)

        if missing or mismatched:
            return missing, mismatched, reason or "source input validation failed"

        return [], [], ""

    def _load_payload(self) -> tuple[dict[str, Any], str | None]:
        payload: dict[str, Any] = {}
        for path in self.source_paths:
            p = Path(path)
            if p.suffix.lower() == ".tsv":
                rows: list[dict[str, str]] = []
                with open(p, "r", encoding="utf-8", newline="") as stream:
                    reader = csv.DictReader(stream, delimiter="\t")
                    for row in reader:
                        rows.append(row)
                payload[p.name] = {
                    "row_count": len(rows),
                    "columns": list(rows[0].keys()) if rows else [],
                    "first_row": rows[0] if rows else {},
                }
            elif p.suffix.lower() == ".json":
                import json

                with open(p, "r", encoding="utf-8") as stream:
                    payload[p.name] = json.load(stream)
            else:
                payload[p.name] = {"bytes": p.stat().st_size}
        reference = ", ".join(Path(p).name for p in self.source_paths)
        return payload, reference


__all__ = ["VariantProvider"]
