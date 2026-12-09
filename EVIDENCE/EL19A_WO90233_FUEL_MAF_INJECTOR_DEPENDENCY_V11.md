# WO90233 Fuel / MAF / Injector Dependency Checkpoint V11

Date: 2026-12-09
Work order: CONTROL/WO90233.md — IN_PROGRESS
Target ROM: VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a
Stage-16 listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Corrected EA xref: WO65803, blob 2e7771338842e6700874ca00bfafea5fe8f1ceee
Unresolved store inventory: WO65118, blob 9561c1abb75e213815a2efaab115e1ecf945930b
V17 XML: read-only baseline, unchanged

## 1. Disposition

V11 continues upstream tracing of the proven `sub_4A4C8` writer for `U8[FFFF124C]` and checks register-indirect candidates that the generic xref left without a statically known base.

- `FFFF124C` remains a confirmed direct software output of `sub_4A4C8@0x4A566`; its three query paths are now partly traced upstream.
- `FFFF84ED` is a mirror of `FFFF854D`; the source byte has two confirmed writers.
- `FFFF85A9` is a mirror of `FFFF85D1`; the source byte still has no CPU writer in the corrected static access index.
- `FFFF84B8` also has no direct CPU write record in the corrected index (48 reads). Its upstream producer is not resolved.
- `FFFF119C+2×channel` remains producer-open. A new base-proven register-indirect candidate class in `sub_28C36` and its nested setup call has been resolved to non-target offsets.
- No physical MAF/airflow, fuel-mass, injector K/dead-time or timer-unit conclusion is established.

## 2. Query leg A — FFFF84B8

`sub_4A4C8` reads `U8[FFFF84B8]` for the lookup calls using ROM tables `0xE898` and `0xE860`.

The corrected effective-address inventory records 48 direct reads and zero direct CPU writes at `FFFF84B8`. One independent reader, `sub_3C554@0x3C55C`, passes this byte to `sub_22E10` with a ROM table at `0xEDC8), then writes derived bytes into `FFFF1054+0x33D` and `FFFF1054+0x333`. Other readers include `sub_3D9FC), `sub_38F02), `sub_3723C) and several bounded-correction routines.

This establishes that FFFF84B8 is a shared query input to multiple calibration computations. It does not identify its producer, sensor, physical quantity or units. No donor/A2L scaling is imported.

## 3. Query leg B — FFFF84ED ← FFFF854D

The shared block copy in `sub_20DCE` at `0x20EF0` copies `FFFF8534 → FFFF84D4`, length `0x60`. The byte at offset `+0x19` therefore maps `FFFF854D → FFFF84ED`.

### 3.1 FFFF854D has two direct writers

**Writer 1: `sub_28BD0@0x28C2E`**
- Reads `U8[FFFF84BF]` through base `FFFF84BB) + 4.
- Combines it with `U16[FFFF1854]`, scaling/rounding around the `0x8000` term and `sub_223FC`.
- Stores the resulting byte to `FFFF8534+0x19 = FFFF854D`.
- This path does not establish a physical sensor meaning for either input.

**Writer 2: `sub_3723C@0x38056`**
- Uses `U8[FFFF84BF]` as a lookup query through `sub_22DF8` and ROM table `0xE9BC).
- Uses additional state including `U8[FFFF85DF]), a status/threshold branch and the per-function signed interpolation/rounding calculations.
- Clamps the result to U8 `0..255` and stores it to `FFFF8534+0x19 = FFFF854D`.

These are two distinct software producer paths for the source byte that is mirrored into FFFF84ED. Their execution ordering and active branch conditions remain conditional; no exclusive-writer claim is made.

### 3.2 FFFF84BF producer

`sub_35570` is a confirmed writer:
- At `0x35578`, it reads `U8[FFFF84C1]`.
- It rejects values below `0x0A) to zero and saturates the upper range at `0xFF) for inputs at/above `0xAA).
- For the intermediate range, it forms a lookup index and calls `sub_21AC0@0x21AC0`.
- At `0x355AC), it writes `U8[FFFF84BF]`.

The corrected access inventory has 13 direct reads and zero direct CPU writes for `FFFF84C1`. Its upstream producer therefore remains unresolved. The bounded byte is an internal lookup-derived state; its physical input is not proven.

## 4. Query leg C — FFFF85A9 ← FFFF85D1

The second `sub_20DCE` mirror at `0x20F08` copies `FFFF85C4 → FFFF859C`, length `0x28`. Offset `+0x0D) maps `FFFF85D1 → FFFF85A9`.

The corrected access inventory records zero direct CPU writes and seven direct reads of `FFFF85D1). Relevant consumers include:
- `sub_3459C@0x345BA` and `@0x345F4`: reads the byte under the `FFFF20A5) / `FFFF1E54+5) flag gates, mirrors it to `FFFF85D2), and updates monitoring/shadow bytes in the `FFFF1990) block.
- `sub_43964@0x43982): reads and thresholds it as part of a state/monitor path.
- `calculate_bounded_correction_1088@0x46D30`: consumes it in a bounded-correction routine alongside `FFFF84C1` and state inputs.
- Other reads occur in `sub_3459C`, `sub_3723C`, `sub_7B768` and `sub_98C78`.

No CPU producer is identified by the static effective-address index. It may be an externally refreshed/captured field or have a computed/indirect writer, but neither mechanism is proven. It is not labeled MAF, airflow or any other physical channel.

## 5. FFFF119C+2×channel — register-indirect candidate resolution

A prior broad unresolved-store inventory did not identify the base for every `mov.* @Rn` instruction. V11 revisited a high-value function that establishes the target structure base explicitly.

### 5.1 `sub_28C36` establishes R8 = FFFF1054

At `0x28CEC`, the function loads `R8 = FFFF1054`. Its register-indirect stores in the examined path resolve to explicit offsets, including:
- `0x29338`: `@R8` → FFFF1054.
- `0x2933A`: `@(4,R8)` → FFFF1058.
- `0x29344`: `@(0x90,R8)` → FFFF10E4.
- `0x2934E`: `@(0x94,R8)` → FFFF10E8.
- `0x2935A`: `@(0x38F,R8)` → FFFF13E3.

The remaining examined R8-relative stores in this function use other literal offsets (for example `0x240), `0x47B..0x47E`, `0x4AC..0x4AE`, `0x4E0..0x4E2`, `0x704..0x70B`, `0x212), `0x210), `0x230), `0x22E), `0x22C), `0x314..0x313), `0x317..0x315`, `0x34), `0x606), `0x62B..0x62A), `0x337` and the later monitor fields. None resolves to `+0x148), `+0x14A), `+0x14C) or `+0x14E).

### 5.2 Nested `sub_56AAA` setup candidate

`sub_28C36` calls `sub_2A024@0x29B9A`; that setup routine calls `sub_56AAA@0x2A03A`. On this call path, `R8) remains the caller-established `FFFF1054` base through the setup helpers.

The `sub_56AAA` stores through that inherited R8 resolve to:
- `0x5711C`: `+0x94) → FFFF10E8.
- `0x57126`: `+0x90) → FFFF10E4.
- `0x5712C`: `+4) → FFFF1058.
- `0x57138`: `@R8) → FFFF1054.
- `0x57146`: `+0x110) → FFFF1164.

The alternate branch uses `R13=FFFF1054` and stores at the same `+0x94), `+0x90), `+4), `+0) and `+0x110) offsets, plus `+0x3EF). None writes the channel U16 array.

This removes these specific base-proven register-indirect candidates. It is not a whole-program no-writer conclusion; other register bases, pointer tables, hand-written copy loops and callbacks remain unresolved.

## 6. Current combined state

- `FFFF124C): direct writer confirmed; immediate query-byte paths partially identified; upstream physical domains remain open.
- `FFFF84B8): 48 reads, no direct CPU write in the corrected index; producer and physical domain unresolved.
- `FFFF84ED): mirrored from `FFFF854D); two direct writers for 854D confirmed.
- `FFFF84BF): direct writer `sub_35570@0x355AC) confirmed; query input FFFF84C1 has no direct writer in the corrected index.
- `FFFF85A9): mirrored from `FFFF85D1); source has zero direct writers and seven reads in the corrected index.
- `FFFF119C+2×channel): remains producer-open after fixed GBR, statically resolved FFFF1054 index, shared copy helper and the newly resolved sub_28C36/sub_56AAA register-base candidates.

Physical MAF signal, air-mass conversion, fuel-mass endpoint, injector K/dead-time, base fuel, AFR/lambda, and injector timer timebase/duration units all remain NOT ESTABLISHED.

## 7. Source pins and validation

- ROM and listing hashes pinned above.
- Corrected xref and unresolved xref blob IDs pinned above.
- V10 matrix baseline passed 52-row × 10-column validation; V11 preserves that schema.
- V17 XML baseline blob remains `e9aa71f1de6efd1b49cd014ca4dea2e4146ad8ba`; no XML write.
- Integration gate was UNLOCKED before publication.
- Only V11 report, V11 matrix and this additive WO checkpoint are changed.

**Disposition:** V11 advances the upstream producer graph for FFFF124C but leaves its physical query sources open. The FFFF119C producer remains unresolved; two base-proven register-indirect candidate families are now excluded. WO90233 remains IN_PROGRESS.
