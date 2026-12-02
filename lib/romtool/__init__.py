"""Reusable, processor-neutral ROM engineering primitives."""

from .address_registry import (
    AddressRegistryError,
    format_address,
    load_address_registry,
    normalize_address,
    query_address,
    validate_address_registry,
    validate_source_crosswalk,
)
from .application_context import (
    attach_application_context,
    attach_observations_to_masterrom,
    build_masterrom_application_context,
    context_graph_source,
    extract_ecm_part_numbers,
    resolve_image_application_context,
)

__all__ = [
    "AddressRegistryError",
    "format_address",
    "load_address_registry",
    "normalize_address",
    "query_address",
    "validate_address_registry",
    "validate_source_crosswalk",
    "attach_application_context",
    "attach_observations_to_masterrom",
    "build_masterrom_application_context",
    "context_graph_source",
    "extract_ecm_part_numbers",
    "resolve_image_application_context",
]
