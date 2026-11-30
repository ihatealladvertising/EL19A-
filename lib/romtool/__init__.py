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

__all__ = [
    "AddressRegistryError",
    "format_address",
    "load_address_registry",
    "normalize_address",
    "query_address",
    "validate_address_registry",
    "validate_source_crosswalk",
]
