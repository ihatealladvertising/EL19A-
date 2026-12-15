"""Typed optional-evidence provider boundary for the SH705x workbench.

Providers expose additive context only. Missing, stale, hash-mismatched or
unparseable inputs yield an explicit ``unavailable`` state with a reason --
never an empty-but-successful result. Providers never gate generic commands.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping, Optional

AVAILABLE = "available"
UNAVAILABLE = "unavailable"

EVIDENCE_CLASS_TARGET = "target"
EVIDENCE_CLASS_DONOR = "donor"
EVIDENCE_CLASS_CROSS_ARCH = "cross_arch"
EVIDENCE_CLASS_HEURISTIC = "heuristic"
EVIDENCE_CLASS_CATALOGUE = "catalogue"

_PROVIDER_SCHEMA_VERSION = "sh705x-evidence-provider-v1"
_SCHEMA_VERSION = "1.0.0"
_SHA256_RE = r"^[0-9a-fA-F]{64}$"


class ProviderError(ValueError):
    """Raised when provider input is malformed."""


def sha256_file(path: str | Path) -> str:
    """Return the SHA-256 hex digest of a file, read in binary mode."""
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        while chunk := stream.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def _validate_sha256(value: Any, field: str) -> str:
    text = str(value) if value is not None else ""
    import re
    if not re.fullmatch(_SHA256_RE, text):
        raise ProviderError("{} must be a 64-character SHA-256 hex string".format(field))
    return text.lower()


class ProviderResult:
    """Typed result from an optional-evidence provider."""

    def __init__(
        self,
        provider_id: str,
        schema_version: str,
        availability_state: str,
        reason: str,
        evidence_class: str,
        source_paths: Optional[list[str]] = None,
        source_hashes: Optional[dict[str, str]] = None,
        payload: Optional[dict[str, Any]] = None,
        payload_reference: Optional[str] = None,
    ) -> None:
        if availability_state not in (AVAILABLE, UNAVAILABLE):
            raise ProviderError("availability_state must be 'available' or 'unavailable'")
        if evidence_class not in (
            EVIDENCE_CLASS_TARGET,
            EVIDENCE_CLASS_DONOR,
            EVIDENCE_CLASS_CROSS_ARCH,
            EVIDENCE_CLASS_HEURISTIC,
            EVIDENCE_CLASS_CATALOGUE,
        ):
            raise ProviderError("unknown evidence_class: {}".format(evidence_class))
        self.provider_id = provider_id
        self.schema_version = schema_version
        self.availability_state = availability_state
        self.reason = reason
        self.evidence_class = evidence_class
        self.source_paths = list(source_paths or [])
        self.source_hashes = dict(source_hashes or {})
        self.payload = dict(payload or {})
        self.payload_reference = payload_reference

    def is_available(self) -> bool:
        return self.availability_state == AVAILABLE

    def to_dict(self) -> dict[str, Any]:
        return {
            "provider_id": self.provider_id,
            "schema_version": self.schema_version,
            "availability_state": self.availability_state,
            "reason": self.reason,
            "evidence_class": self.evidence_class,
            "source_paths": self.source_paths,
            "source_hashes": self.source_hashes,
            "payload": self.payload,
            "payload_reference": self.payload_reference,
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, sort_keys=True)


class Provider:
    """Base class for optional evidence providers.

    Subclasses implement ``_probe_inputs`` (availability check) and
    ``_load_payload`` (data load). ``probe`` and ``fetch`` guarantee that
    unavailable inputs never produce an authoritative empty result.
    """

    provider_id: str = "abstract"
    schema_version: str = _PROVIDER_SCHEMA_VERSION
    evidence_class: str = EVIDENCE_CLASS_HEURISTIC

    def probe(self) -> ProviderResult:
        """Check availability without loading payload.

        Returns AVAILABLE only when every required source file exists and its
        hash matches the expected value. Otherwise returns UNAVAILABLE with a
        reason.
        """
        try:
            missing, mismatched, reason = self._probe_inputs()
        except ProviderError as exc:
            return ProviderResult(
                provider_id=self.provider_id,
                schema_version=self.schema_version,
                availability_state=UNAVAILABLE,
                reason=str(exc),
                evidence_class=self.evidence_class,
            )
        if missing:
            return ProviderResult(
                provider_id=self.provider_id,
                schema_version=self.schema_version,
                availability_state=UNAVAILABLE,
                reason="missing source files: {}".format(", ".join(sorted(missing))),
                evidence_class=self.evidence_class,
                source_paths=list(missing),
            )
        if mismatched:
            return ProviderResult(
                provider_id=self.provider_id,
                schema_version=self.schema_version,
                availability_state=UNAVAILABLE,
                reason="hash mismatch: {}".format(", ".join(sorted(mismatched))),
                evidence_class=self.evidence_class,
                source_paths=list(mismatched),
            )
        return ProviderResult(
            provider_id=self.provider_id,
            schema_version=self.schema_version,
            availability_state=AVAILABLE,
            reason="all source inputs present and hash-validated",
            evidence_class=self.evidence_class,
            source_paths=list(self._source_paths()),
            source_hashes=self._source_hashes(),
        )

    def fetch(self) -> ProviderResult:
        """Load and return payload, or unavailable with reason.

        Generic commands must not depend on this call succeeding.
        """
        probe_result = self.probe()
        if not probe_result.is_available():
            return probe_result
        try:
            payload, reference = self._load_payload()
            if not isinstance(payload, Mapping) or not payload:
                raise ProviderError("provider returned an empty payload")
        except ProviderError as exc:
            return ProviderResult(
                provider_id=self.provider_id,
                schema_version=self.schema_version,
                availability_state=UNAVAILABLE,
                reason="payload load failed: {}".format(exc),
                evidence_class=self.evidence_class,
                source_paths=list(self._source_paths()),
                source_hashes=self._source_hashes(),
            )
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            return ProviderResult(
                provider_id=self.provider_id,
                schema_version=self.schema_version,
                availability_state=UNAVAILABLE,
                reason="payload load failed: {}".format(exc),
                evidence_class=self.evidence_class,
                source_paths=list(self._source_paths()),
                source_hashes=self._source_hashes(),
            )
        return ProviderResult(
            provider_id=self.provider_id,
            schema_version=self.schema_version,
            availability_state=AVAILABLE,
            reason="payload loaded from hash-validated sources",
            evidence_class=self.evidence_class,
            source_paths=list(self._source_paths()),
            source_hashes=self._source_hashes(),
            payload=payload,
            payload_reference=reference,
        )

    def _source_paths(self) -> list[str]:
        return []

    def _source_hashes(self) -> dict[str, str]:
        return {}

    def _probe_inputs(self) -> tuple[list[str], list[str], str]:
        """Return (missing_paths, mismatched_paths, reason)."""
        return [], [], ""

    def _load_payload(self) -> tuple[dict[str, Any], Optional[str]]:
        return {}, None


__all__ = [
    "AVAILABLE",
    "UNAVAILABLE",
    "EVIDENCE_CLASS_TARGET",
    "EVIDENCE_CLASS_DONOR",
    "EVIDENCE_CLASS_CROSS_ARCH",
    "EVIDENCE_CLASS_HEURISTIC",
    "EVIDENCE_CLASS_CATALOGUE",
    "ProviderError",
    "ProviderResult",
    "Provider",
    "sha256_file",
]
