"""ECU profile data for the modular ROM engineering toolkit."""

from .nissan_sh705x import (
    CALL_SITE_BAND_MARGIN,
    CAL_WINDOW_EXCLUSION_MARGIN,
    EL19A_CHECKSUM_OFFSETS,
    EL19A_IDENTITY,
    HELPER_SEARCH_HI,
    HELPER_SEARCH_LO,
    NISSAN_HELPER_BANDS,
    REGISTER_WINDOW_BYTES,
    SUB_HELPER_FLOOR,
    TARGET_FOLLOW_LIMIT,
    build_call_context,
    classify_search_sub,
    discover_helpers,
    infer_layout,
    make_helper_call_policy,
    profile_summary,
)

__all__ = [
    "CALL_SITE_BAND_MARGIN",
    "CAL_WINDOW_EXCLUSION_MARGIN",
    "EL19A_CHECKSUM_OFFSETS",
    "EL19A_IDENTITY",
    "HELPER_SEARCH_HI",
    "HELPER_SEARCH_LO",
    "NISSAN_HELPER_BANDS",
    "REGISTER_WINDOW_BYTES",
    "SUB_HELPER_FLOOR",
    "TARGET_FOLLOW_LIMIT",
    "build_call_context",
    "classify_search_sub",
    "discover_helpers",
    "infer_layout",
    "make_helper_call_policy",
    "profile_summary",
]
