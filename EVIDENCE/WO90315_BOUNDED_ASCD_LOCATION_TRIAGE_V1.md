# WO90315 — Bounded ASCD-location triage checkpoint

**Date:** 2026-12-15  
**Work order:** `WO90315`  
**Status:** Interim evidence; WO remains OPEN.  
**Scope:** Read-only comparison of the four ASCD-associated offsets and their immediate decoded-image context. This checkpoint deliberately does not launch a broad reader trace.

## 1. Pinned comparison basis

The source cohort remains the eight matched pairs JD60D↔JD80D through JD67D↔JD87D documented in `EVIDENCE/JD60_JD87_ASCD_CROSS_COHORT_V1.md`. The four offsets reproduce the same ASCD-present versus ASCD-absent values across all eight pairs:

| Offset | ASCD-present JD60–JD67 | ASCD-absent JD80–JD87 |
|---|---|---|
| `0x06D6B` | `09,09,49,49,09,09,49,49` | `08,08,48,48,08,08,48,48` |
| `0x09AAC` | `60` in all eight | `00` in all eight |
| `0x09AB4` | `7C` in all eight | `70` in all eight |
| `0x0BDCC` | `FA` in all eight | `00` in all eight |

Representative decoded-image pins:
- JD60D: SHA-256 `7af167c5d0aac16e2c0d8714bea51c3d4d481cfa21a095bf2f364a96e4034c5d`
- JD80D: SHA-256 `8df9dcfa69f62ac1f82199881f2f1b97f35196f063653213a2b630aaf4eeb7c2`

Both representative DATs decoded to 16,562 valid `%6` frames. This is a context check against the existing cohort report, not a replacement for its 16-image validation.

## 2. Immediate byte-context observations

### `0x06D6B`

The two-byte neighborhood is `09 A2` in JD60D and `08 A2` in JD80D; for the CVT pair it is `49 E2` versus `48 E2`. The ASCD covariance is specifically bit 0 of the first byte. The CVT covariance is separately present in bit 6 of that same byte. The adjacent byte at `0x06D6C` also varies by transmission (`A2/E2`), so the two-byte word must not be treated as one ASCD flag.

Existing static scan notes report 41 PC-relative `MOV.W` loads of literal `0x6D6B`, with at least 15 candidate bit-0 test/branch sequences. These are candidates, not 41 proven reads. The earlier branch-polarity correction remains in force: SH-2 `TST #1,R0` sets T when bit 0 is clear; BT/BT-S therefore branches on clear, BF/BF-S on set. No ASCD-specific executable patch exists between the cohorts, so any effect must be data-selected through shared code.

### `0x09AAC` and `0x09AB4`

The immediate region is part of the variant/configuration window, not executable code. JD60D bytes around the two offsets include:

```
09AA0  BB FF F8 00 00 00 00 B5 AF 01 71 E0 60 00 00 00
09AB0  00 00 00 7B 7C 00 00 36 C0 00 00 FF 38 05 01 20
```

JD80D has `00` at `0x09AAC` and `70` at `0x09AB4`; surrounding bytes shown above remain unchanged. The offsets are eight bytes apart in the same local data neighborhood, but no recognized table payload extent, axis address, or table call in the existing JD60–JD67 crosswalk points to either address. This supports treating them as unclassified configuration/data bytes for now; it does not establish a common structure or runtime use.

A prior candidate relationship to a pointer value near `0x9A93` is not promoted: no actual GBR-relative access to either offset has been demonstrated.

### `0x0BDCC`

The local JD60D context is:

```
0BDA0  00 00 00 00 12 01 00 10 00 0F C0 00 C0 20 00 00
0BDB0  00 3F 00 00 00 00 00 10 00 00 00 00 3F 00 00 FE
0BDC0  00 00 00 10 BB 0F 20 20 E6 CF 90 00 FA 00 00 00
```

`0x0BDCC` is `0xFA` in JD60D and `0x00` in JD80D. It is located at offset `+0x28` from `0x0BDA4`. A prior scan found 160 PC-relative `MOV.L` literal loads of `0xBDA4`; this is only a base-address candidate. No actual `+0x28` memory access has been established. The existing table crosswalk has no table extent, axis reference, or call entry at `0x0BDCC`.

## 3. What this checkpoint changes

- Confirms the four values and their immediate local byte contexts on representative ASCD and non-ASCD images.
- Confirms that none of the four locations is an identified table payload, axis, or call target in the existing JD60–JD67 crosswalk.
- Narrows the next code task to a single discriminating `0x06D6B.bit0` reader rather than a blanket trace of all 41 address loads.
- Explicitly defers the 160-reference `0xBDA4` investigation; it has no demonstrated connection to the ASCD question.

## 4. Next bounded operation

Select one `0x06D6B` reader that directly loads the byte, masks/tests bit 0, and branches. Verify the instruction bytes and branch target/delay slot, then inspect only enough of the destination block to classify its immediate role. Stop if it does not distinguish an ASCD-related initialization/availability path. Do not continue into unrelated callees or expand to the remaining reader census unless this first path is inconclusive.

## 5. Limits

No field is named `FASCD`; no ASCD strategy, initialization, or availability semantics are claimed. No ROM, A2L, XML, calibration, scanner, or semantic-definition files were changed.
