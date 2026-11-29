"""Processor backends for the modular ROM engineering toolkit.

This package contains processor semantics only. ECU-specific bands, identities
and calibration constants belong in :mod:`lib.romtool.profiles`.
"""

from .sh705x import (
    HelperCallPolicy,
    HelperSpec,
    InstructionFields,
    classify_delay_slot,
    decode_instruction,
    extract_helper_calls,
    instruction_support,
    resolve_pc_relative_pool,
    s12,
    s16,
    s8,
    track_register_window,
    u16,
    u32,
)

__all__ = [
    "HelperCallPolicy",
    "HelperSpec",
    "InstructionFields",
    "classify_delay_slot",
    "decode_instruction",
    "extract_helper_calls",
    "instruction_support",
    "resolve_pc_relative_pool",
    "s12",
    "s16",
    "s8",
    "track_register_window",
    "u16",
    "u32",
]
