# EL19A V10 Target-Conflict Reconciliation — WO90226

**Date:** 2026-12-06 (America/Montevideo)  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 big-endian  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`

## Scope

This is a narrowly additive V9-to-V10 correction. It does not repeat the closed fuel, limiter, VTC/MAF, ignition callsite, or 0xAB62/0xAB72 target traces. It brings current XML presentation into agreement with their existing target-side results.

## Ignition-family maps

Affected addresses: `0x09B2E`, `0x09C2E`, `0x09DAE`.

WO90063 establishes:
- Nine target callsites enter `sub_22CB8`; all three map placements are reached.
- Interpolation masks sampled values with `0x7F`; bit 7 is separately restored from P00.
- `sub_4410E` reads the staged bytes, masks bit 7 and computes nonnegative differences used in selector/correction offset arithmetic.
- The bounded path contains no degree constant, multiplier, added base advance or final spark-advance consumer.

V9's provisional donor-derived `raw−64 deg` presentation therefore conflicts with the target-side use. V10 switches only these three data-cell scalings to Raw_UBYTE and changes their titles/categories to an internal ignition-family selector/correction lookup. Existing dimensions, storage, and axis entries are preserved. Bit 7 remains called out as a flag.

The generic OBD PID 0x0E conversion is a diagnostic-data convention, not a map-cell contract. In SAE J1979 the PID value is A/2 − 64 degrees (0.5°/count), not a 1°/count conversion. More importantly, WO90063 does not establish that these map values feed that PID. No degree scaling is retained.

## 0x0AB62 / 0x0AB72

REC-000042 and WO90221 establish separate raw 4×4 UBYTE lookups with identical payloads, common raw axes and different query-1 sources:
- 0x0AB62: `UBYTE[FFFF33E6+8]`
- 0x0AB72: `UBYTE[FFFF859C+8]`

The second query is caller-stack supplied. Fuel Cut/MBT/Fresh Air Rate identities are not proven. V10 removes only the stale Fuel Cut titles/categories, replacing them with the neutral provisional lookup title/category. Raw data and axes remain unchanged; neither placement is merged.

## Explicitly unchanged

- 0x0ED64 remains the coolant-temperature strict plausibility threshold, cells raw.
- 0x0F426 remains the raw internal qualification lookup.
- 0x0F406 retains the provisional SH7058-consensus raw−50°C NTC output conversion; AVref and channel identity remain unresolved.
- The rest of the V9 sensor, airflow, transient, VTC/MAF and ETC surface candidates are left untouched pending their own bounded functional/conversion evidence.

## V10 inventory delta

- Top-level roots: 346 (unchanged).
- Child axes: 364 (unchanged).
- Inline scaling declarations: 710 (unchanged).
- Raw-scaled roots: 329 (V9: 326).
- Non-raw roots: 17 (V9: 20).
- Updated map roots: five; added/deleted roots: zero; axes added/deleted: zero.
- ROM bytes and all protected V1–V9 files are unchanged.

## Required validation

The workflow now runs the pinned-ROM XML audit for V8, V9 and V10, then runs exporter tests and the work-order registry validator. This report will be completed with the actual V10 blob and run identifiers after the Actions result is read back.
