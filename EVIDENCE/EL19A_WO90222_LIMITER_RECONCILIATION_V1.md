# WO90222 — Rev/speed limiter and 97-scalar Tier-B reconciliation

Status: BOUNDED COMPLETE — proposed closeout (2026-12-06)
Source main: 2afc75e278ef3d75a4e2c5041bc29b1a42a0a3f2

97-row register covers all unique scalar_or_flag_run rows. Exact-start-address match to 1,643 donor crosswalk rows: 0; no donor name/unit transfer from this join.

Only 0x093EC is promoted: target UWORD 0x2000 read by sub_C1F78@0xC2210 is Q16 raw/65536 = 0.125, unitless, used by one-sided proportional envelope. Physical source remains unresolved.

Raw additions: 0x0928A parent vector (0x0928B is its low byte), 0x09372 gate, 0x09534 shared coefficient, 0x097AE two-channel cap, 0x097B2 internal counter threshold, 0x097F6 timer-count ladder. F426 is generic raw query lookup; target consumers only establish internal status/qualification. Juke mTTXNEL match is structural only; donor RPM/fuel-cut title/axis/x12.5 conversion removed.

0x09372 input units unresolved; 0x097AE=6700 cap; 0x097B2=100 compares internal counters; 0x097F6/0x097F8/0x097FA=10469/6250/5312 timer-capture counts; no RPM/km/h conversion. This is not a global absence claim.

Disposition tally:
RAW_STRUCT_BYTES_OR_MIXED_OBJECT: 7
RAW_ROLE_OR_UNIT_UNRESOLVED: 37
RAW_ZERO_VARIANT_UNRESOLVED: 11
RAW_NO_READER_OR_BOUNDED_REFERENCE_ONLY: 22
RAW_FF_SENTINEL_LIKE: 4
STRUCTURE_PARENT_CORRECTION: 1
UWORD_SENTINEL_NOT_BYTE_SCALAR: 1
RAW_DIRECT_GATE_THRESHOLD: 1
PROMOTE_TARGET_PROVEN_Q16_FRACTION: 1
RAW_SHARED_COEFFICIENT: 1
PART_OF_U32_CONSTANT: 3
RAW_GATED_STATUS_PARAMETER: 1
RAW_THRESHOLD_PAIR: 1
RAW_UNREAD_VECTOR_MEMBER: 2
RAW_GATED_ZERO_WORD: 1
RAW_TWO_BYTE_BITMASK: 1
RAW_NO_READER: 2
