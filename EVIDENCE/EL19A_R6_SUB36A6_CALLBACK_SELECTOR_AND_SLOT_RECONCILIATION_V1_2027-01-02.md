# EL19A R6 sub_36A6 callback selector and slot reconciliation V1

**Date:** 2027-01-02  
**Workstream:** WO90394 / Master Function Atlas / R6 indirect-call reconciliation  
**Target:** Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**ROM MD5:** `46991697c502052752a2cabcb84c9e27`  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Corrected RAM xref:** `EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv`, blob `2e7771338842e6700874ca00bfafea5fe8f1ceee`  
**Disposition:** RECORD_ONLY. No generated graph, unresolved register, or count products were modified.

## Scope

This pass addresses the two `sub_36A6` R6 indirect calls:

- `0x3718`: record `+16` pointer, selector from channel 1 then channel 0.
- `0x384C`: record `+20` pointer, selector from channel 0.

It also records the selector-source boundary relevant to these sites. It does **not** resolve `sub_3B90`'s separate R6 call at `0x3CCA`.

## Selector reads in `sub_36A6`

At `0x36B2–0x36C0`, the routine sets GBR to `FFFF8220`, table base R11 to `0x4D84`, pointer-field base R13 to `0x4D94`, and R14 to 1. The loop then executes for R14=1 followed by R14=0:

1. At `0x36CC`, it reads the status byte at `FFFF8220 + 4*R14`. If bit 2 is set, that pass skips the R6 lookup.
2. Otherwise, it clears that status bit, reads the selector byte at `FFFF8221 + 4*R14` (`0x3704)), multiplies the byte by 24, and loads the record `+16` dword from `0x4D94 + 24*index` (`0x3712`).
3. The loaded dword is tested at `0x3714`; zero skips the JSR, nonzero reaches `JSR @R6` at `0x3718`.

The effective selector order is therefore `FFFF8225` (R14=1), then `FFFF8221` (R14=0). No upper-bound check is performed at the callsite.

At `0x381E–0x384C`, a separate flag test reads `FFFF8231`. When bit `0x10` is clear, the code clears that bit, reads `FFFF8221` at `0x383C`, and loads the record `+20` dword from `0x4D98 + 24*index` at `0x384A). It then issues `JSR @R6` at `0x384C` without a local null check.

## Record fields and bounded in-table outcomes

The seven-record table occupies `[0x4D84, 0x4E2C)`, with 0x18-byte records and in-table indices 0..6.

| Index | `+16` dword | `+20` dword |
|---:|---:|---:|
| 0 | `0x00003F44` | `0x00000000` |
| 1 | `0x00000000` | `0x00000000` |
| 2 | `0x00000000` | `0x00000000` |
| 3 | `0x0000154E` | `0x00000000` |
| 4 | `0x00000000` | `0x00000000` |
| 5 | `0x00000000` | `0x00000000` |
| 6 | `0x00000000` | `0x00000000` |

Consequences, conditional on an in-table selector (0..6):

- At `0x3718`, the local null check reduces the possible static callees to `0x3F44` (index 0) or `0x154E` (index 3). The other five records skip the call.
- At `0x384C`, every in-table `+20` slot is zero. The instruction still executes `JSR @R6` without testing R6; for an in-table selector the register value is therefore exactly zero. This is not a resolved ROM helper target or proof of a valid callable routine at address zero.

## Selector-source evidence

The parser path in `sub_3458` establishes a constrained value on a successful SID-map path:

- At `0x3494–0x349A`, the first receive-buffer byte indexes the ROM map at `0x4E2C`.
- At `0x34A4–0x34AC`, the map result is compared with `0xFF`. A non-`0xFF` result takes the accepted branch and is stored at `FFFF821D` by the delay-slot store at `0x34AE`; the `0xFF` case goes to the error route instead.
- The accepted values in `0x4E2C` are exactly 0..6 (SID `0x10, 0x21, 0x27, 0x31, 0x34, 0x35, 0x3E` respectively).
- At `0x3574–0x358A`, the saved byte at `FFFF821D` is copied to the per-channel selector at `FFFF8221 + 4*channel`. The channel stride is derived from R12 at entry to `sub_3458`; the two known `sub_36A6` calls pass channel 1 at `0x37E8` and channel 0 at `0x381A`.

The corrected xref shows reset writes of `0xFF` to `FFFF8221` and `FFFF8225` at `0x291A/0x2922` and `0x3656/0x3682`. It shows a single direct byte writer to the saved source `FFFF821D`: `0x34AE`. No reset write to `FFFF821D` was found in that xref.

Overlapping longword writers to `FFFF8220` / `FFFF8224` must also be included. `sub_33E90` writes zero to both longwords (`0x33EC4/0x33ECA)); `sub_2BEAC` writes small values (1, 3, 5, or 0/1 in the observed paths), whose second big-endian byte is zero. These writes therefore produce selector byte 0, not arbitrary 0..255 values.

Potentially misleading unresolved indexed stores were also adjudicated against their register setup:

- `0x2914` in `sub_28EE` uses R0=0 and writes the status byte at `FFFF8220`, not a selector.
- `sub_2BEAC` indexed flag operations at `0x2BF12, 0x2BF30, 0x2BF48, 0x2BF5A, 0x2BF70, 0x2BF8C, 0x2BFCA` use constant offsets `0xC0`, `0xC1`, or `0xC3` from GBR=`FFFF8220`; none addresses `FFFF8221` or `FFFF8225`.
- The `sub_38BA/sub_389C` writes in this neighborhood use GBR=`FFFF8230` and update status byte `FFFF8231`, not either selector.

### Remaining initialization/state caveat

Do not promote the selector domain to a globally proven `0..6` invariant yet. The ordinary accepted-SID path writes `0..6` to `FFFF821D`, and reset/longword initialization paths establish `0xFF` or `0` at the per-channel selectors. However, `FFFF821D` has no confirmed reset writer in the corrected xref. The path at `0x3486–0x3574` can copy this saved byte under a status-bit gate; while the ordinary lifecycle sets that gate after the accepted parser path, the complete cold-start initialization and all alternate setters of that gate have not been proven. Thus the static selector state is **conditionally constrained** by the accepted parser lifecycle, not unconditionally bounded for every state entering `sub_36A6`.

## Out-of-table sentinel and unresolved target cases

For selector `0xFF`, the table arithmetic leaves the seven-record table. The exact target ROM `VERSA f501.bin` was recovered from the Library and hash-verified (size 1,048,576 bytes; MD5 `46991697c502052752a2cabcb84c9e27`; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`). Direct big-endian reads give:

- `0x3718` computes the `+16` field at `0x657C`; `U32[0x657C]=0xFFFFFFFF`. Its local null test therefore does **not** suppress the call; the JSR target value is `0xFFFFFFFF`.
- `0x384C` computes the `+20` field at `0x6580`; `U32[0x6580]=0xFFFFFFFF`. It has no null check and the JSR target value is also `0xFFFFFFFF`.

Both locations are in the ROM's FF-filled area, outside the seven-record table. `0xFFFFFFFF` is not a valid in-table callback pointer. Static evidence now establishes the exact loaded value, but does not establish what the SH7058 does after attempting this invalid indirect transfer or whether the relevant state gates occur at runtime.

## Separate `0x3CCA` boundary

`0x3CCA` is inside `sub_3B90`, not `sub_36A6`. Its selector comes from caller-supplied R4 (`R14 = extu.b(R4)`), and its table lookup uses a separate path. It is not entitled to inherit the `sub_36A6` selector range. It remains unresolved pending caller-by-caller R4 provenance and a bounded index domain.

## Reconciliation boundary

The current published call graph remains Batch 13: **6,436 resolved edges; 121 unresolved observations (13 R6 + 108 non-R6)**. This note is evidence-only and does not remove any R6 observation from the generated unresolved register. In particular, `0x3718`, `0x384C`, and `0x3CCA` remain open. No ROM, calibration, A2L, XML/XDF, annotated listing, ECU state, hardware, or tooling was changed.
