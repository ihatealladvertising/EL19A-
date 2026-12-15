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
import json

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
        target_sha256: str = "",
    ) -> None:
        self.source_paths = [str(p) for p in source_paths]
        self.expected_hashes = dict(expected_hashes or {})
        self.target_sha256 = str(target_sha256 or "").strip().lower()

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
        tsv_rows: dict[str, list[dict[str, str]]] = {}
        json_docs: dict[str, dict[str, Any]] = {}
        paths_by_name = {Path(raw).name: Path(raw) for raw in self.source_paths}
        for path in self.source_paths:
            p = Path(path)
            if p.suffix.lower() == ".tsv":
                rows: list[dict[str, str]] = []
                with open(p, "r", encoding="utf-8", newline="") as stream:
                    reader = csv.DictReader(stream, delimiter="\t")
                    for row in reader:
                        rows.append(dict(row))
                tsv_rows[p.name] = rows
                payload[p.name] = {
                    "row_count": len(rows),
                    "columns": list(rows[0].keys()) if rows else [],
                    "first_row": rows[0] if rows else {},
                    "rows": rows,
                }
            elif p.suffix.lower() == ".json":
                with open(p, "r", encoding="utf-8") as stream:
                    document = json.load(stream)
                if isinstance(document, dict):
                    json_docs[p.name] = document
                payload[p.name] = document
            else:
                payload[p.name] = {"bytes": p.stat().st_size}

        corpus_name = "EL19A_V22_541ROM_319XML_TRANSITIVE_LEADS_V1.tsv"
        corpus_rows = tsv_rows.get(corpus_name)
        if corpus_rows is not None:
            manifest_name = "NISSAN_RENAULT_CORPUS_AUTO_DEF_SWEEP_V1.manifest.json"
            manifest = json_docs.get(manifest_name)
            if manifest is None:
                raise ProviderError("Nissan corpus lead TSV requires its sweep provenance manifest")
            if manifest.get("schema") != "nissan-corpus-auto-def-sweep-manifest-v1":
                raise ProviderError("Nissan corpus sweep manifest schema is missing or unsupported")
            if not self.target_sha256:
                raise ProviderError("target decoded-ROM SHA-256 is required for Nissan corpus lead joins")
            manifest_target = str((manifest.get("target") or {}).get("decoded_rom_sha256") or "").lower()
            if manifest_target != self.target_sha256:
                raise ProviderError("Nissan corpus sweep target-ROM SHA-256 does not match scanned target")

            if corpus_name not in self.expected_hashes or manifest_name not in self.expected_hashes:
                raise ProviderError("Nissan corpus lead TSV and manifest both require --expected-variant-hash pins")
            lead_path = paths_by_name[corpus_name]
            manifest_path = paths_by_name[manifest_name]
            lead_sha = sha256_file(lead_path)
            manifest_sha = sha256_file(manifest_path)
            manifest_output = next(
                (row for row in (manifest.get("outputs") or [])
                 if Path(str(row.get("path") or "")).name == corpus_name),
                None,
            )
            if manifest_output is None or str(manifest_output.get("sha256") or "").lower() != lead_sha.lower():
                raise ProviderError("Nissan corpus manifest does not pin the supplied lead TSV hash")

            required_columns = {
                "role", "addr", "bytes", "payload_sha256", "lock_tier",
                "is_raw_v22", "v22_name", "external_xml_names",
            }
            if not corpus_rows or not required_columns.issubset(set(corpus_rows[0])):
                raise ProviderError("Nissan corpus lead TSV is missing required schema columns")
            payload["corpus_leads"] = {
                "schema": "nissan-v22-corpus-leads-v1",
                "row_count": len(corpus_rows),
                "rows": corpus_rows,
                "manifest": manifest,
                "manifest_sha256": manifest_sha,
                "lead_tsv_sha256": lead_sha,
                "target_rom_sha256": manifest_target,
                "evidence_class": "donor",
                "is_target_proof": False,
                "semantic_equivalence_asserted": False,
            }

        reference = ", ".join(Path(p).name for p in self.source_paths)
        return payload, reference


__all__ = ["VariantProvider"]
