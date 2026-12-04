# EL19A FFFF9936 — Immediate Producer Expression (V1)

**Disposition:** RECORD_ONLY — immediate arithmetic lineage; input semantics and physical units remain unresolved.
**Target:** UWORD at RAM address `0xFFFF9936`.
**Producer helper:** `sub_64BE6`, ROM `0x00064BE6`.
**Trace date:** 2026-12-04.

## Result

`sub_64BE6` writes UWORD `FFFF9936` from two RAM words. It first reads `U16[FFFF2CAE]`, explicitly zero-extends it, doubles it, and stores that doubled term as companion UWORD `FFFF9938`. It then reads `FFFFB2E4` with `MOV.W` (sign-extended), subtracts that signed 16-bit value from the 32-bit doubled term, and stores the low 16 bits to `FFFF9936`.

Exact expressions:

- `FFFF9938 = U16(2 * U16[FFFF2CAE])`
- `FFFF9936 = U16((2 * U16[FFFF2CAE]) - S16[FFFFB2E4])`

`U16(...)` denotes truncation to the low 16 bits. The helper has no conditional branch or saturation step in this expression. It saves and restores GBR around the two stores.

## Evidence pins and byte validation

- Target ROM: repository-root `VERSA f501.bin`, 1,048,576 bytes; MD5 `46991697c502052752a2cabcb84c9e27`; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, 27,045,080 bytes; MD5 `99635224d16ab7705445e27bf233e549`; SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- The target binary and listing were independently materialized and hashed. Every listing-emitted byte in ROM interval `[0x64BDC,0x64C06)` was compared to the target ROM: **zero mismatched rows**.
- The two destination addresses are derived from target GBR setup and target store instructions, not inferred from symbol spelling.

## Instruction-level lineage

| PC | Instruction / opcode | Proven effect |
|---|---|---|
| `0x64BE6` | `sub_64BE6` entry | Save GBR and begin helper |
| `0x64BE8`–`0x64BEA` | `90 60`; `40 1E` | Load `0x9916` and set `GBR=0xFFFF9916` |
| `0x64BEC` | `D6 30` | Load `R6=0xFFFF2CAC` |
| `0x64BEE` | `95 5E` | Load `R5=0xFFFFB2E0` |
| `0x64BF0` | `85 61` | Read word at `R6+2 = 0xFFFF2CAE` into `R0` (MOV.W sign-extends) |
| `0x64BF2`–`0x64BF4` | `62 0D`; `42 00` | `extu.w R0,R2`, then `shll R2`; this makes `R2=2*U16[FFFF2CAE]` |
| `0x64BF8` | `C1 11` | Store low 16 bits of doubled term at `GBR+0x22 = 0xFFFF9938` |
| `0x64BFA` | `85 52` | Read word at `R5+4 = 0xFFFFB2E4` into `R0` using signed MOV.W load |
| `0x64BFC`–`0x64BFE` | `32 08`; `60 23` | `R2=R2-R0`; copy result to `R0` |
| `0x64C00` | `C1 10` | Store low 16 bits at `GBR+0x20 = 0xFFFF9936` |
| `0x64C02`–`0x64C04` | `00 0B`; `4F 17` | Return and restore original GBR |

The effective offsets follow the SH-2 `MOV.W @(disp,GBR)` encoding, where the encoded displacement is scaled by two: `0x11*2=0x22` for `FFFF9938`, and `0x10*2=0x20` for `FFFF9936`.

## Caller context

`loc_64BDC` is a table-referenced routine entry: the big-endian word at ROM `0x217C4` is `0x00064BDC`. It executes `bsr sub_64BE6` at `0x64BDE`, followed by `nop`, then branches to `loc_64C06` at `0x64BE2`; the branch delay slot restores PR. The helper therefore runs whenever this entry is executed, but this trace does not identify the dispatcher, cadence, or runtime scheduling.

The annotated listing has one direct named `bsr sub_64BE6` reference in this local search (the call at `0x64BDE`) plus the helper definition. This is not a claim that indirect or unindexed invocation is impossible.

## Relationship to the FFFF9858 candidate path

`sub_6502C` later reads `U16[FFFF9936]` as one candidate input. It tests that UWORD with `cmp/pz`; a negative/signed value is replaced by `0xFFFF` before candidate selection. This later signed test does not change the producer equation above; it is a separate consumer-side normalization.

## Open boundaries

- The upstream producers, update cadence, initialization and physical semantics of `FFFF2CAE` and `FFFFB2E4` are not traced here.
- The direct helper expression is proven; no global census of other possible writers to `FFFF9936` is claimed.
- No physical unit, calibration meaning, conversion, or donor equivalence is assigned to either source word or the result.

## Change controls

This is additive evidence only. No ROM, listing, calibration XML, calibration inventory, workbook, donor A2L, shared query crosswalk, or Findings file was changed.
