# EL19A — FFFF85A4 RPM-scale erratum

**Date:** 2026-12-31 (America/Montevideo)  
**Disposition:** RECORD-ONLY CORRECTION — target-side arithmetic supports `Axis_RPM_x50` for direct UBYTE `FFFF85A4` queries; the `×400` disposition is withdrawn.  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058, big-endian, 1 MiB  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Repository base:** `main` at `d8cd24c397d32f0aa62ce4984fdb83c1f0aafd9e`.

## 1. Correction in one sentence

The `FFFF85A4` byte is produced on the known path as `min(U16[FFFF8596] >> 8, 255)`; the same routine produces `U16[FFFF85DA] = U16[FFFF8596] >> 6), and PID 0C encodes the latter as 12.5 diagnostic RPM/count. Therefore the former is a 50 diagnostic RPM/count coordinate, not 400 RPM/count.

This resolves the arithmetic discrepancy in the current working records. It does **not** prove the timer/capture hardware's independent clock calibration, globally exclude every alternate writer, or guarantee a fresh sample at every map call.

## 2. Decisive target instructions

The following are from the pinned Stage-16 listing, not inferred from table shape or donor calibration:

1. **GBR and common source.** At `0x34716–0x34718`, `loc_3470C` loads `GBR = FFFF8594`. At `0x3471A`, it reads UWORD `FFFF8596` into R0. The shifts at `0x34722` (`SHLR2`) and `0x34724` (`SHLR`) form `R13 = U16[FFFF8596] >> 3`; `0x3472C` stores that word to `FFFF85CE`.

2. **The PID 0C source word.** Later in the same routine, `0x34770` is another `SHLR2 R13` and `0x34772` is `SHLR R13`. Thus R13 becomes `U16[FFFF8596] >> 6`. At `0x34776`, this is copied to R0. The BSR at `0x34778` calls `sub_34680`; its delay-slot instruction at `0x3477A` stores the pre-call R0 to `GBR+0x46 = FFFF85DA`. The stored word is therefore `U16[FFFF8596] >> 6`, not `>>3` and not the helper's return value.

3. **The 25-RPM byte.** `sub_346E0` at `0x346E6` reads `U16[FFFF85CE]`. The only two shift instructions before the unsigned cap are `SHLR2` at `0x346EA` and `SHLR2` at `0x346EC`: the operation is `>>4`, not `>>6`. The capped byte is returned in R0 and written to `FFFF85D1` in the RTS delay slot at `0x346F8`. The `0x28`-byte snapshot from `FFFF85C4` to `FFFF859C` mirrors source offset `+0x0D` (`FFFF85D1`) to `FFFF85A9`. Therefore `FFFF85A9 = min(U16[FFFF8596] >> 7, 255)`.

4. **The 50-RPM byte.** Back in `loc_3470C`, `0x34780–0x3478C` loads `FFFF85CE`, shifts it right by five, and caps the result at 255. `0x34790` is `BF` (not `BF/S`); it has no delay slot. At `0x34796`, the routine issues `BSR sub_3459C`; the delay-slot instruction at `0x34798` executes before entering that subroutine and stores R0 to `GBR+0x38 = FFFF85CC`. The value is `min(U16[FFFF85CE] >> 5, 255) = min(U16[FFFF8596] >> 8, 255)`. The later `sub_3459C` return value does not supply this byte.

5. **Snapshot into the map query.** `sub_20DCE` calls `sub_21FFC` at `0x20F08` with source `FFFF85C4`, destination `FFFF859C`, and length `0x28`. This copies source offset `+0x08` (`FFFF85CC`) to destination offset `+0x08` (`FFFF85A4`). Thus the known snapshot path gives `U8[FFFF85A4] = min(U16[FFFF8596] >> 8, 255)`.

## 3. Diagnostic RPM conversion

The K-line and CAN Mode 01 PID 0C handlers both read UWORD `FFFF85DA), multiply by 50, cap the two-byte result at `0xFFFF`, and serialize it as PID bytes A,B. Applying the PID 0C interpretation `RPM = (256*A + B) / 4` gives, before saturation:

```
diagnostic_RPM = FFFF85DA * 50 / 4
               = FFFF85DA * 12.5
```

Since `FFFF85DA = U16[FFFF8596] >> 6` and `FFFF85A4 = min(U16[FFFF8596] >> 8, 255)`, the latter is the former shifted right two places. One `FFFF85A4` count therefore represents four `FFFF85DA` counts:

```
50 RPM/count = 4 * 12.5 RPM/count
FFFF85A4 = floor(diagnostic_RPM / 50), capped at 255
```

Equivalently, the known producer path supports `Axis_RPM_x50` for raw breakpoints used with the direct UBYTE query `FFFF85A4`. It also independently supports `Axis_RPM_x25` for the `FFFF85A9` byte. These are two distinct shifts of the same upstream word and must not be conflated.

**Scope of the RPM term:** this is the ECU's target-side diagnostic PID 0C representation, cross-checked to the same RAM word. It is not an independent measurement of the timer input-capture clock, trigger wheel, or external tachometer. The upstream timer/capture source and its absolute clock basis remain unresolved.

## 4. Why the ×400 interpretation is rejected

The conflicting `×400` conclusion came from two upstream shift errors in the 2026-12-09 `WO90260` narrative:

- It treated the `0x3477A` delay-slot value as though it were `U16[FFFF8596] >> 3`. It omitted the additional shifts at `0x34770` and `0x34772`, so it assigned the wrong scale to `FFFF85DA`.
- It described `sub_346E0` as shifting `FFFF85CE` by six. The pinned instructions at `0x346EA` and `0x346EC` are two `SHLR2` operations: four bits total.

Combining the correct relations:
```
FFFF85DA = Q >> 6
FFFF85A4 = Q >> 8
FFFF85A4 = FFFF85DA >> 2
```
The ratio is four, not 32. The PID-derived scale is therefore 50 RPM/count for `FFFF85A4`, not 400.

The `WO90232` reconciliation document contains both an initial ×400 conclusion and a later ×50 provisional presentation. This erratum upgrades the latter from a contextual/range-based hypothesis to the target-supported diagnostic scale above. The older V18 action-C report already recorded the correct `FFFF85DA`, `FFFF85A9`, and `FFFF85A4` shift relationships; the pinned-listing recheck here confirms those shift counts.

## 5. Axis application boundaries

Apply ×50 only to an axis view whose actual callsite query is UBYTE `FFFF85A4`. The seven views enumerated by WO90232 are:

- `0x0A0E2` — Y vector `0x0E006`
- `0x0A652` and `0x0AC12` — Y vector `0x0E2A1`
- `0x0AB72` — Y vector `0x0F54E`
- `0x0B012`, `0x0B112`, and `0x0B212` — Y vector `0x0E0BE`

Two important exceptions prevent vector-address-only promotion:

- `0x0AB62` shares vector `0x0F54E` with `0x0AB72`, but its first query is `FFFF33EE`, not `FFFF85A4`. Keep its physical Y domain unresolved/raw.
- `0x0A272` shares vector `0x0E006` with `0x0A0E2`, but consumes UWORD `FFFF85DA` under a different reader comparison convention. Its ×50 presentation is supported separately; it is not evidence that all users of vector `0x0E006` share one query contract.

No Z/output unit, map function name, or actuator role follows from this axis correction.

## 6. Remaining limits and confidence

- **High confidence — instruction arithmetic:** source registers, shifts, widths, GBR offsets, delay-slot ordering, clamp operations, and the snapshot offset mapping are explicit in the pinned listing.
- **High confidence — diagnostic scale:** K-line and CAN PID 0C serialize the same `FFFF85DA` RAM word with the same `×50` encoding; the standard PID decoding gives 12.5 diagnostic RPM per word count.
- **High confidence — derived `FFFF85A4` scale on the known writer path:** `85A4 = 85DA >> 2`, hence 50 diagnostic RPM per byte count, until UBYTE saturation.
- **Bounded/open — writer completeness:** the documented scans identify the known `FFFF85CC` writer and the snapshot transfer to `FFFF85A4`, but do not mathematically exclude every computed-pointer, alternate-base, DMA, or indirect callback write across the firmware.
- **Bounded/open — freshness:** the value at a map call is the most recently copied snapshot. Producer callback dispatch and snapshot timing are gated; no claim is made that each consumer sees a newly generated sample.
- **Open — physical timer calibration:** no independent counter-clock/tachometer calibration is supplied here. The diagnostic encoding is the basis of the axis display.

## 7. Integration boundary

This is an additive evidence erratum only.

- No XML/XDF/calibration manifest, ROM, LST, A2L, scanner/tooling, workbook, closed work order, or existing historical report was modified.
- No work-order lifecycle/status was changed.
- The seven direct-`FFFF85A4` V23 axis views should be treated as ×50 on the next authorized calibration-definition integration; no such XML edit is part of this commit.
- `CONTROL/WO90232.md` and `CONTROL/WO90260.md` are left intact as historical work-order records; this file is the superseding arithmetic clarification.

## 8. Evidence references

- [Pinned listing and producer/copy trace — WO90260 evidence](EL19A_WO90260_FFFF85CC_SOURCE_VALUE_RECONCILIATION_V1.md)
- [PID 0C same-cell serialization — WO65245](../CONTROL/WO65245.md)
- [Earlier correct multi-shift derivation — V18 Action C](EL19A_V18_ACTION_A_TO_C_AND_AXIS_CONSOLIDATION_V1.md)
- [Conflicting axis reconciliation and callsite exception — WO90232 evidence](EL19A_WO90232_FFFF85A4_RPM_DOMAIN_RECONCILIATION_V1.md)
- [Current WO90232 scope and seven-view integration history](../CONTROL/WO90232.md)
- [Current WO90260 writer/mirror history](../CONTROL/WO90260.md)
