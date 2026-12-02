"""Typed optional-evidence provider for MasterROM application context."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping, Optional

from ..application_context import build_masterrom_application_context, load_tsv, sha256_file
from .provider import EVIDENCE_CLASS_CATALOGUE, Provider


class MasterRomApplicationContextProvider(Provider):
    """Hash-validating optional provider over the canonical Nissan sources."""

    provider_id = "nissan-masterrom-application-context"
    schema_version = "nissan-masterrom-application-context-v1"
    evidence_class = EVIDENCE_CLASS_CATALOGUE

    def __init__(
        self,
        family_index_json: str | Path,
        vehicle_catalog: str | Path,
        ecu_fid_catalog: str | Path,
        expected_hashes: Optional[Mapping[str, str]] = None,
    ) -> None:
        self.paths = {
            "family_index": Path(family_index_json),
            "vehicle_catalog": Path(vehicle_catalog),
            "ecu_fid_catalog": Path(ecu_fid_catalog),
        }
        self.expected_hashes = {str(key): str(value).lower() for key, value in (expected_hashes or {}).items()}

    def _source_paths(self) -> list[str]:
        return [str(path) for _, path in sorted(self.paths.items())]

    def _source_hashes(self) -> dict[str, str]:
        return {
            str(path): sha256_file(path)
            for _, path in sorted(self.paths.items())
            if path.is_file()
        }

    def _probe_inputs(self) -> tuple[list[str], list[str], str]:
        missing, mismatched = [], []
        for key, path in sorted(self.paths.items()):
            if not path.is_file():
                missing.append(str(path))
                continue
            expected = self.expected_hashes.get(key)
            if expected and sha256_file(path).lower() != expected:
                mismatched.append(str(path))
        return missing, mismatched, ""

    def _load_payload(self) -> tuple[dict[str, Any], Optional[str]]:
        family_path = self.paths["family_index"]
        vehicle_path = self.paths["vehicle_catalog"]
        ecu_path = self.paths["ecu_fid_catalog"]
        family = json.loads(family_path.read_text(encoding="utf-8"))
        source_pins = {
            key: {"path": str(path), "sha256": sha256_file(path), "bytes": str(path.stat().st_size)}
            for key, path in sorted(self.paths.items())
        }
        context = build_masterrom_application_context(
            family.get("images", []),
            family.get("master_rom_codes", []),
            family.get("master_rom_groups", []),
            load_tsv(vehicle_path),
            load_tsv(ecu_path),
            source_pins,
            relationship_rows=family.get("relationships", []),
            identifier_rows=family.get("identifiers", []),
        )
        return context, "context_sha256:" + context["context_sha256"]


__all__ = ["MasterRomApplicationContextProvider"]
