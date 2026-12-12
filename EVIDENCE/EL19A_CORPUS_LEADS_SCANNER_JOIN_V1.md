# EL19A corpus leads ↔ scanner catalogue reconciliation — V1

**Status:** Read-only baseline reconciliation. This joins the published 292-row Nissan corpus sweep output to the hash-pinned EL19A context-scanner catalogue. It does not yet substitute for the new manifest-backed end-to-end run required by WO90279.

## Pinned inputs

- Target ROM: `VERSA f501.bin`, FID `8CMCKRN5`, SH705822N, decoded SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Scanner catalogue: `EVIDENCE/context_scan/validation/EL19A_minimal_run_2026-12-05/catalogue.json`, Git blob SHA-1 `615b85c6017338a249fbe5e8a7cae22426627c58`, 291 table candidates and 146 axes.
- Corpus lead source: `EVIDENCE/EL19A_V22_541ROM_319XML_TRANSITIVE_LEADS_V1.tsv`, Git blob SHA-1 `7997f8ba2a4f84d7bc3c688e195832ea10caa314`, 292 rows.
- Source definition baseline: `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml` (read-only).

The corpus TSV predates the new sweep sidecar manifest. The updated sweep now emits `NISSAN_RENAULT_CORPUS_AUTO_DEF_SWEEP_V1.manifest.json`; scanner-side provider ingestion requires that manifest and external SHA-256 pins for both it and the TSV.

## Join rules

A `V22_ROOT` row is joined only to a target scanner table candidate. A `V22_RAW_AXIS` row is joined only to a target scanner axis. Address namespaces must both be `file_offset`. An exact match requires the same address, byte extent and payload SHA-256. A same-address object of the other type is `ADDRESS_ONLY`, not a match. Donor names, symbols and cross-ROM payload matches remain hypotheses; no semantics, units, conversions or XML labels are promoted.

## Results

| Corpus object role | Input rows | Exact same-role matches | Cross-type address-only | No scanner counterpart | Same-role extent/hash conflicts |
|---|---:|---:|---:|---:|---:|
| V22 table roots | 200 | 178 | 3 | 19 | 0 |
| V22 raw axes | 92 | 89 | 0 | 3 | 0 |
| **Total** | **292** | **267** | **3** | **22** | **0** |

The three cross-type address-only rows are:

- `0x10BD8` — V22_ROOT lead (16 bytes) collides with scanner axis; no same-role exact join.
- `0x12B9E` — V22_ROOT lead (64 bytes) collides with scanner axis; no same-role exact join.
- `0x12BDE` — V22_ROOT lead (64 bytes) collides with scanner axis; no same-role exact join.

The 22 corpus rows without a scanner counterpart are:

- `0x09DAE` — V22_ROOT, 256 bytes, [P] Ignition Degrees Candidate Family (9DAE; bit7 unresolved)
- `0x0F4CA` — V22_RAW_AXIS, 8 bytes, Raw Query X [U16 FFFF8494 >> 8] @ 0x0F4CA; query FFFF8494
- `0x0AF72` — V22_ROOT, 64 bytes, RAW_0x0AF72_3D_AXIS_uint8_8x8 [TARGET QUERY-VERIFIED; RAW Z]
- `0x0F50A` — V22_RAW_AXIS, 8 bytes, Raw Query X [U16 FFFF8494 >> 8] @ 0x0F50A; query FFFF8494
- `0x0E848` — V22_ROOT, 8 bytes, RAW_0x0E848_2D_IMPL_uint8_8x1 [P: TARGET READER; RAW QUERY FFFF85A8]; query FFFF85A8
- `0x0E858` — V22_ROOT, 8 bytes, RAW_0x0E858_2D_IMPL_uint8_8x1 [P: TARGET READER; RAW QUERY FFFF85A8]; query FFFF85A8
- `0x0EDA0` — V22_ROOT, 16 bytes, Coolant-Temperature Soft Plausibility Threshold Curve [P] (0x0EDA0)
- `0x10226` — V22_ROOT, 32 bytes, [SH7058-CONSENSUS] mTBASPDL2 — Pedal Progressivity Curve B (0x10226)
- `0x10BAE` — V22_ROOT, 16 bytes, RAW_0x10BAE_2D_DIRECT_INDEX_UWORD_8x1 [SH7058-TARGET] - Q15-style coefficient vector (selector U8[FFFF84AE]; physical role unresolved); query FFFF84AE
- `0x10CE2` — V22_ROOT, 32 bytes, [SH7058-CONSENSUS] mTBASPDL2 — Alternate Pedal Progressivity Curve B (0x10CE2)
- `0x10D1A` — V22_ROOT, 8 bytes, [SH7058-CONSENSUS] mTSTPTRN — Low-Branch Operating Gain (0x10D1A)
- `0x1005E` — V22_RAW_AXIS, 32 bytes, FFFFA324-derived query axis (raw) @ 0x1005E; query FFFFA324
- `0x12A6E` — V22_ROOT, 32 bytes, [SH7058-CONSENSUS] mTBASPDL2_S — Mirror Pedal Progressivity Curve B (0x12A6E)
- `0x12B3E` — V22_ROOT, 32 bytes, [PROVEN] Mirror Pedal-Ratio Upper Envelope (paired with 0x12B5E) (0x12B3E)
- `0x12D38` — V22_ROOT, 32 bytes, [SH7058-CONSENSUS] mTBASPDL2_S — Alternate Mirror Pedal Progressivity Curve B (0x12D38)
- `0x0C956` — V22_ROOT, 512 bytes, Correction Surface B [SH7058-CONSENSUS] (0x0C956)
- `0x119C4` — V22_ROOT, 512 bytes, Correction Surface A Mirror [SH7058-CONSENSUS] (0x119C4)
- `0x0D656` — V22_ROOT, 512 bytes, Weighted Correction Surface B [SH7058-CONSENSUS] (0x0D656)
- `0x123C4` — V22_ROOT, 512 bytes, Weighted Correction Surface B Mirror [SH7058-CONSENSUS] (0x123C4)
- `0x09392` — V22_ROOT, 14 bytes, [P] Raw UWORD Sample Vector (0x09392)
- `0x0F316` — V22_ROOT, 8 bytes, [P] Raw UBYTE Direct-Index Vector (0x0F316)
- `0x093DA` — V22_ROOT, 8 bytes, Fueling Pulsewidth Piecewise Shaping Parameters (4x1 UWORD) [SH7058-TARGET] (0x093DA)

## Evidence boundary

All 292 rows retain their original corpus source fields and are marked `evidence_class=donor`, `is_target_proof=false`, `semantic_equivalence_asserted=false`, and `physical_units_or_conversions_promoted=false`. The 267 exact structural joins establish only target object identity at the address/extent/payload level; they do not independently prove physical function or calibration semantics.

## Reproduction

The role-aware reconciliation is the same join contract implemented by `lib/romtool/context_scan.py` in WO90279. Re-run `tools/sweep_nissan_renault_corpus.py` to obtain its generated hash-pinned manifest, then use `tools/context_aware_scantool.py` with both `--variant-source` files and both `--expected-variant-hash` pins.
