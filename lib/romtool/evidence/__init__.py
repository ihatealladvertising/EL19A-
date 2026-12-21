"""Optional evidence providers for the SH705x workbench.

Providers expose additive context only. Missing, stale, hash-mismatched or
unparseable inputs yield an explicit ``unavailable`` state with a reason --
never an empty-but-successful result. Providers never gate generic commands.
"""

from .access_index_provider import AccessIndexProvider
from .diagnostic_provider import DiagnosticProvider, DtcProvider, filter_dtc_payload
from .provider import (
    AVAILABLE,
    UNAVAILABLE,
    EVIDENCE_CLASS_CATALOGUE,
    EVIDENCE_CLASS_CROSS_ARCH,
    EVIDENCE_CLASS_DONOR,
    EVIDENCE_CLASS_HEURISTIC,
    EVIDENCE_CLASS_TARGET,
    Provider,
    ProviderError,
    ProviderResult,
    sha256_file,
)
from .masterrom_provider import MasterRomApplicationContextProvider
from .reader_trace_provider import ReaderTraceProvider
from .variant_provider import VariantProvider

__all__ = [
    "AccessIndexProvider",
    "DiagnosticProvider",
    "DtcProvider",
    "filter_dtc_payload",
    "ReaderTraceProvider",
    "VariantProvider",
    "MasterRomApplicationContextProvider",
    "Provider",
    "ProviderError",
    "ProviderResult",
    "sha256_file",
    "AVAILABLE",
    "UNAVAILABLE",
    "EVIDENCE_CLASS_TARGET",
    "EVIDENCE_CLASS_CATALOGUE",
    "EVIDENCE_CLASS_DONOR",
    "EVIDENCE_CLASS_CROSS_ARCH",
    "EVIDENCE_CLASS_HEURISTIC",
]
