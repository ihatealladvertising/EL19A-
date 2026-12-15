# EL19A FFFF9932 — Immediate Producer Expression (V1)

**Disposition:** RECORD_ONLY — immediate arithmetic lineage; input meanings and physical units remain unresolved.
**Target:** UWORD at RAM address `0xFFFF9932`.
**Code entry in annotated listing:** `loc_687DC`.
**Writer PC:** `0x00068808`.
**Trace date:** 2026-12-04.

## Result

`loc_687DC` writes UWORD `FFFF9932` as the low 16 bits of a subtraction between two sign-extended word loads:

`FFFF9932 = U16(S16[0xFFFF2CAC] - S16[0xFFFFB2E2])`

The first operand is loaded from `FFFF2CAC` by `MOV.W @R2,R4`; the second is loaded from `FFFFB2E2` by `MOV.W @(2,R7),R0`. Both loads sign-extend to 32-bit registers. `R4` is copied to `R2`, the signed `R0` operand is subtracted, and the result is stored as a word. A separate `EXTU.W R4,R5` creates an unsigned copy solely for a later threshold comparison; it does **not** alter the subtraction operand.

The store at `0x68808` is the delay-slot instruction of `BF/S loc_68896` at `0x68806`. The slot executes before the branch is taken or not taken. Consequently, whenever control reaches `0x68806`, the `FFFF9932` store occurs on both branch outcomes. The threshold comparison selects later control flow; it does not gate or feed the producer expression.

## Effective address and related word

`R14=0xFFFF9916` is the base for the UWORD write at `0x68808`. Opcode bytes `81 EE` encode `MOV.W R0,@(disp,R14)` with raw displacement nibble `0xE`, scaled once by two to byte displacement `0x1C`. Therefore `0xFFFF9916 + 0x1C = 0xFFFF9932`.

A companion store at `0x687F2` uses opcode `81 EF`, raw displacement nibble `0xF`, scaled once to byte displacement `0x1E`; it writes the low word of `R4` to `0xFFFF9934` (`0xFFFF9916 + 0x1E`). The same address is read back at `0x6884A` and is consumed by later local validation logic. This is `FFFF9934`, **not** `FFFF9952`; the displayed displacement `h'1E` is already byte-scaled and must not be doubled again.

## Instruction-level lineage

| PC | Bytes | Instruction / effect |
|---|---|---|
| `0x687DC` | — | `loc_687DC` entry |
| `0x687E2`–`0x687E4` | `D0 31 40 1E` | Set `GBR=0xFFFF1E44`; this is separate from the R14 base used for the UWORD stores |
| `0x687E8` | `D2 30` | Load `R2=0xFFFF2CAC` |
| `0x687EA` | `9E 5B` | Load `R14=0xFFFF9916` |
| `0x687EC` | `64 21` | `MOV.W @R2,R4`: read `S16[0xFFFF2CAC]` with sign extension |
| `0x687EE` | `97 5A` | Load `R7=0xFFFFB2E0` |
| `0x687F0`–`0x687F2` | `60 43 81 EF` | Copy `R4` to `R0`, then store its low word to `0xFFFF9934` |
| `0x687F4` | `85 71` | `MOV.W @(2,R7),R0`: read and sign-extend `S16[0xFFFFB2E2]` |
| `0x687F6` | `62 43` | Copy signed `R4` to `R2` |
| `0x687FA` | `65 4D` | `EXTU.W R4,R5`: make an unsigned copy for the later comparison |
| `0x687FC`–`0x687FE` | `32 08 60 23` | `R2=R2-R0`; copy the 32-bit subtraction result to `R0` |
| `0x68800`–`0x68802` | `62 61 62 2D` | Read ROM word at `0x91C6` and zero-extend it into `R2` |
| `0x68804` | `35 23` | `CMP/GE R2,R5`: compare unsigned-domain `U16[FFFF2CAC]` against the threshold |
| `0x68806` | `8F 46` | `BF/S loc_68896` |
| `0x68808` | `81 EE` | Delay-slot `MOV.W R0,@(0x1C,R14)`: store low 16 bits to `FFFF9932` |
| `0x6884A` | `85 EF` | Later read from the same `R14+0x1E = FFFF9934` companion word |

## Branch and ROM threshold

The ROM UWORD at `0x91C6` is `0x003C` (60 decimal; raw bytes `00 3C`). At `0x68804`, it is zero-extended and compared with `R5=U16[FFFF2CAC]`, which was explicitly produced by `EXTU.W` at `0x687FA`. These operands are within the nonnegative 16-bit range, so the signed `CMP/GE` instruction implements the intended comparison of these zero-extended quantities.

At `0x68806`, `BF/S` branches to `loc_68896` when the T bit is clear, i.e. when the comparison `R5 >= 0x003C` failed. The instruction at `0x68808` is executed as the delay slot before that branch completes. The threshold therefore controls subsequent checks/exit, not whether `FFFF9932` is written.

## Table-dispatch context and xref label discrepancy

The big-endian longword at ROM `0x217C0` is `0x000687DC`, pointing to `loc_687DC`. A bounded listing search found no direct named `BSR loc_687DC`; the pointer supports a table-dispatched entry, but does not establish the dispatcher, runtime cadence, or invocation frequency.

The corrected global RAM xref records PC `0x68808` as a write to `FFFF9932`, but tags its owner as `sub_685A6`. The annotated listing shows `sub_685A6`'s return at `0x685A2`/`0x685A4` and then a later code entry `loc_687DC` at `0x687DC`; PC `0x68808` falls under that `loc_` entry. The xref's effective-address row is consistent with the exact opcode and base, but its function-owner label is not adopted as a verified function boundary.

## Evidence pins and byte validation

- Target ROM: repository-root `VERSA f501.bin`, 1,048,576 bytes; MD5 `46991697c502052752a2cabcb84c9e27`; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, 27,045,080 bytes; MD5 `99635224d16ab7705445e27bf233e549`; SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- The target binary and listing were independently materialized and hash-verified. All listing-emitted bytes in ROM interval `[0x687DC,0x688A4)` were compared against the binary: **200 bytes checked, zero mismatched rows**.
- Raw target bytes at `0x68808` are `81 EE`; at `0x687F2` they are `81 EF`; the two `MOV.W` reads are `64 21` at `0x687EC` and `85 71` at `0x687F4`.
- ROM bytes at `0x91C6` are `00 3C`, confirming the UWORD threshold `0x003C`.

## Instruction-set references

- Renesas, *SH-2E Software Manual*, instruction table for `MOV.W @(disp,Rm),R0` and `MOV.W R0,@(disp,Rn)`, including the `10000001mmmmdddd` / `10000001nnnndddd` encodings and `disp×2` addressing: https://www.renesas.com/en/document/mas/sh-2e-software-manual
- Renesas, *SH-1/SH-2/SH-DSP Software Manual*, BF/S description: the instruction immediately following BF/S executes before the branch completes: https://www.renesas.com/en/document/mas/sh-1sh-2sh-dsp-software-manual

## Open boundaries

- The upstream producers, initialization and refresh timing of `FFFF2CAC` and `FFFFB2E2` are outside this trace.
- The dispatcher and runtime cadence for the `0x217C0` table entry are unresolved.
- The xref file's owner label discrepancy is preserved; no global writer uniqueness is claimed.
- No physical meaning, units, donor equivalence, or calibration conversion is assigned to `FFFF9932`, `FFFF2CAC`, `FFFFB2E2`, or `FFFF9934`.

## Change controls

This is additive evidence only. No ROM, listing, calibration XML, calibration inventory, workbook, donor A2L, shared query crosswalk, or Findings file was changed.

