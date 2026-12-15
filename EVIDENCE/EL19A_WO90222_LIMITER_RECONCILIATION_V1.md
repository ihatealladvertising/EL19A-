# WO90222 — Rev/speed limiter and 97-scalar Tier-B reconciliation

Status: BOUNDED COMPLETE — CLOSED (2026-12-06)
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


## Frozen input and disposition-register completeness

- Canonical source: `INDEX/el19a_vs_el13a_unmapped_targets.tsv`, blob `347a9fd5645607e976743811513100f3496cfbb7`; 168 rows total, exactly 97 classified `scalar_or_flag_run`.
- Register: `EVIDENCE/EL19A_WO90222_97_SCALAR_DISPOSITION_V1.tsv`, blob `0822986ec74ee209efe0d73e1d1259d97cb16e02`; **97 rows / 97 unique target IDs / 97 unique start addresses**.
- All 15 frozen source columns are retained exactly for all 97 rows, including `classification` and `evidence_notes`; nine additional disposition / role / XML / donor / scaling / confidence columns extend the source.
- Every retained field shared with the earlier disposition register was compared against the frozen input; no target ID, address, extent, target/EL13A byte, reader PC or caller row was changed.
- The exact-start-address join to the 1,643-row SH7058 donor crosswalk returned 0 matches. This is a literal address-key join only, not a relocated-symbol or donor-family absence scan.

## V8 publication checkpoint

- Exact V8 XML blob: `1e9b9d5ba8b9d66c22bfcbbffd505921aa405047`.
- Structural inventory: **330 calibration roots / 352 child axes / 682 inline scalings / 310 raw / 20 non-raw**.
- Six raw target objects were added and one target-proven Q16 unitless coefficient display was promoted. F426 was reclassified from the donor-only mTTXNEL/Fuel Cut identity to a generic raw query lookup.
- No engine-RPM rev limiter, road-speed limiter or actuator-level fuel-cut surface is demonstrated by the reviewed target evidence. No RPM or km/h conversion is introduced.
- Final validation is **pending** for this exact XML blob; the earlier PASS on the previous XML does not carry forward.

## Remaining boundaries

Physical source identity for 0x09372, physical units for 0x097AE and 0x097B2, timer divisor for 0x097F6/0x097F8/0x097FA, common physical domain for 0x09534 and any actual RPM/vehicle-speed actuator endpoint remain unresolved. No cold-start reset, ATU interrupt-priority, SCI/K-line, M4R shape-only or blocker-hint investigation was performed.


## Final donor / Stage-3 coverage boundary

- The frozen `INDEX/el19a_vs_el13a_unmapped_targets.tsv` remains the 97-row authority. The disposition register preserves every source field and adds one evidence-backed disposition per candidate.
- Literal exact-start-address join against the 1,643-row donor crosswalk returned zero matches. A separate literal-address scan of the Stage-3 Markdown and JSON returned no exact-start-address rows for these 97 scalar candidates. This is a bounded address-key check, not a claim that relocated donor analogues do not exist or that donor functions are globally absent.
- The separately reviewed 0x0F426 / Juke mTTXNEL lead was traced through WO64838, WO65291 and WO64908; the target query/consumer path supports only a generic raw internal lookup, not RPM/fuel-cut semantics.
- WO90043 and its closed FND/REC records are reused for UNM_074/075/076/078/079 and the associated counter/threshold paths. No closed negative-only scans or hard-stop investigations were repeated.

Source pins: Stage-3 Markdown `c9f6b536ef95e71c76310f5e9c3ad712894b8aed`; Stage-3 JSON `909584adf41b822be5c441b7d1ad7633c4bd9c62`; donor crosswalk `39929bfc941cf38bbe345de645e40fb196c55b85`.

## Final validation and bounded closeout — 2026-12-06

- Exact V8 XML blob: `1e9b9d5ba8b9d66c22bfcbbffd505921aa405047`; validation source commit `0050e75a3f204e04bd096f332498efbd18145618`.
- **EL19A Tunable V8 Validation:** run **47710032632 — SUCCESS**. Pinned target ROM: 1,048,576 bytes, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`. XML audit: **330 tables / 352 axes / errors=0 / warnings=145 / unavailable=0 / swapped=0 / valid=True**. Exporter regression tests: **22 PASS**. `tools/wo_registry.py validate`: **PASS**. Audit artifact ID `16011889238`.
- **Work-Order Metadata Validation:** run **47710032584 — SUCCESS**.
- **Work-Order Inbound Reference Audit:** run **47710032637 — SUCCESS**.
- Register integrity: **97 rows / 97 unique target IDs / 97 unique start addresses**; all 15 canonical input columns are retained, plus nine review columns.
- V8 inventory: **330 roots / 352 axes / 682 inline scalings / 310 raw / 20 non-raw**; 79 provisional/consensus roots (69 raw / 10 non-raw).
- Tier-A intake: **63 CLOSED WO/report pairs**. No Tier-A lifecycle or owner field was changed; open Tier-A reports were not ingested.
- Bounded disposition: one target-proven unitless Q16 conversion at 0x093EC; six other new structures remain raw. F426 donor-only mTTXNEL/RPM/fuel-cut semantics were removed. No engine-RPM or road-speed limiter was proven; no RPM/km/h conversion is assigned. Unknown physical domains remain explicit.

**Disposition:** WO90222 CLOSED / BOUNDED COMPLETE. All 97 candidates are dispositioned within the review scope. No global absence claim is made for relocated donor equivalents or actuator functions outside the bounded evidence.
