"""Optional evidence provider for reader trace artifacts.

Wraps EVIDENCE/READER_TRACE_* and tools/reader_trace_* outputs. Validates
source file presence and SHA-256 hashes before exposing any payload. Golden
graph fixtures and production-enriched graphs are treated as heuristic
evidence; they never prove target semantics.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

from .provider import (
    EVIDENCE_CLASS_HEURISTIC,
    Provider,
    ProviderError,
    ProviderResult,
    sha256_file,
)


class ReaderTraceProvider(Provider):
    provider_id = "sh705x.reader_trace"
    evidence_class = EVIDENCE_CLASS_HEURISTIC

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
            if p.suffix.lower() == ".json":
                with open(p, "r", encoding="utf-8") as stream:
                    document = json.load(stream)
                if document is None or document == {} or document == []:
                    raise ProviderError("reader trace JSON contains no records: {}".format(p))
                payload[p.name] = document
            elif p.suffix.lower() == ".tsv":
                import csv

                rows: list[dict[str, str]] = []
                with open(p, "r", encoding="utf-8", newline="") as stream:
                    reader = csv.DictReader(stream, delimiter="\t")
                    for row in reader:
                        rows.append(row)
                    columns = list(reader.fieldnames or [])
                if not rows:
                    raise ProviderError("reader trace TSV contains a header but no data rows: {}".format(p))
                payload[p.name] = {
                    "row_count": len(rows),
                    "columns": columns,
                    "first_row": rows[0],
                    "rows": rows,
                    "truncated": False,
                }
            else:
                payload[p.name] = {"bytes": p.stat().st_size}
        reference = ", ".join(Path(p).name for p in self.source_paths)
        return payload, reference


__all__ = ["ReaderTraceProvider"]
