# WO90141 Correction V2 — 0x0E974 has three target reader callsites

**Date:** 2026-12-06  
**Work order:** WO90141  
**Target:** Nissan EL19A / VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB  
**Target ROM SHA-256 (project-pinned):** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Annotated listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
**Listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## Correction

The V1 report and CLOSED checkpoint asserted that 0x0E974 had no code reference. That negative is **superseded and incorrect**. The pinned annotated listing contains three explicit table-base literals for 0x0E974, each immediately followed by a call to `sub_22E10`:

- 0x3BB16 loads R4=0x0E974; call at 0x3BB1A in `sub_3BA88`.
- 0x3C03E loads R4=0x0E974; call at 0x3C042 in `sub_3BFC8`.
- 0x4130A loads R4=0x0E974; call at 0x4130E in `sub_412B8`.

These are real target-listing callsites, not resolver-only candidates.

## Object

The listing places 16 bytes at 0x0E974:

`00 05 18 18 18 18 20 20 20 23 26 29 2C 2E 31 34`

All three calls use the 16-point UBYTE lookup helper `sub_22E10`. The helper accepts query indices below 0xF0; the caller clamps the derived query to an unsigned byte. No physical engineering unit or table function is assigned here.

## Callsite traces

### 1. 0x3BB1A — sub_3BA88

- GBR is explicitly set to FFFF1E54 at 0x3BA98.
- The caller loads U16[FFFF85C4+0x12] = U16[FFFF85D6] at 0x3BB0A, zero-extends it, shifts right once at 0x3BB0E, and caps it at 0xFF before the lookup.
- The call at 0x3BB1A passes R4=0x0E974 and R5=query to `sub_22E10`.
- The byte result is stored at GBR+0xB8 = FFFF1F0C at 0x3BB32.
- The same routine reads FFFF1F0C at 0x3BBE4 and tests it at 0x3BBE6. A zero result takes the branch to 0x3BC20, which sets bit 0x04 in the state byte at FFFF8626. A nonzero result continues through additional state and threshold gates before the routine updates that state byte. Thus the result is consumed as a state-gating input, not merely staged.

### 2. 0x3C042 — sub_3BFC8

- GBR is explicitly set to FFFF1E54 at 0x3BFD8.
- The caller loads U16[FFFF85C4+0x12] = U16[FFFF85D6] at 0x3C032, shifts right once at 0x3C036, and caps it at 0xFF.
- The call at 0x3C042 passes R4=0x0E974 and R5=query to `sub_22E10`.
- The byte result is stored at GBR+0xB9 = FFFF1F0D at 0x3C052.
- The same routine reads FFFF1F0D at 0x3C104 and tests it at 0x3C106. This result participates in the branch/gate sequence at 0x3C108–0x3C12E; the resulting state byte is written to FFFF1E54 at 0x3C138, with bit 0x20 set on one branch and cleared on the alternate branch. Other state and `sub_223FE` comparisons also participate, so this does not prove the lookup alone controls that bit.

### 3. 0x4130E — sub_412B8

- GBR is explicitly set to FFFF1D80 at 0x412CA.
- The caller loads U16[FFFF859C+0x12] = U16[FFFF85AE] at 0x412FE, shifts right once at 0x41302, and caps it at 0xFF.
- The call at 0x4130E passes R4=0x0E974 and R5=query to `sub_22E10`.
- The byte result is stored at FFFF1EBD+0x51 = FFFF1F0E at 0x41318.
- The same routine reads FFFF1F0E at 0x41330. When the result is zero, the branch at 0x41334 reaches the clear of bit 0x10 in FFFF1D80+0x94 = FFFF1E14 at 0x4133C. The routine reloads and tests that flag at 0x4135E–0x41362 before proceeding through further state logic. The result is therefore used in a state-gating path.

## Reader-chain disposition

All three lookup callsites and their first result consumers are now confirmed from the same pinned listing. The two FFFF85D6 queries and the FFFF85AE query are source-cell proven, but their physical domains are **not** established by this trace. In particular, no RPM, timer, speed, cam-phasing or actuator label is assigned. The subsequent state-machine consumers have only been followed to their first consequential status gates; the terminal physical effect remains unresolved.

The original V1 “no code reference” claim must not be reused in WO90228 or any cohort-wide negative. This root now has three confirmed reader paths, but its physical interpretation and terminal output chain remain open.

## Required follow-up

1. Continue from the state flags affected by each of the three result channels and identify their later readers/terminal consumers.
2. Independently identify the producer and physical domain of FFFF85D6 and FFFF85AE. Do not borrow the dashpot/timer interpretation from other callers without proof.
3. Preserve 0x0E974 as raw UBYTE data pending physical-function evidence; no XML change is justified.

**Disposition:** correction published; WO90141 is reopened to `IN_PROGRESS`. The V1 report remains in the repository for audit history but is superseded by this V2 correction.
