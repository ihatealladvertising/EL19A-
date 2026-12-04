# EL19A FFFF10FC — Target-Side Stateful Update Trace (V1)

**Disposition:** RECORD_ONLY — implementation-level RAM provenance; physical purpose and units remain unresolved.  
**Target:** UWORD at RAM address `0xFFFF10FC`.  
**Primary routine:** `sub_6502C`, ROM `0x0006502C`.  
**Trace date:** 2026-12-04.

## Result

`FFFF10FC` is a **retained, conditionally updated 16-bit state word**, not a direct alias or simple copy of either `FFFF9932` or `FFFF9936`. `sub_6502C` reads its previous value, may force it to `0xFFFF`, hold it, increase it by four toward a selected ROM threshold, or decrease it by four (with `0xFFFF` on underflow). It then reads the updated word and uses it to limit the selected candidate written to `FFFF9858`.

The three direct UWORD write alternatives to `FFFF10FC` inside this routine are:

| PC | Opcode | Value written | Control path |
|---|---|---|---|
| `0x65092` | `01 25` | `0xFFFF` | exceptional sentinel branch; delayed store before branch to final output |
| `0x650FE` | `01 E5` | `R14` | increase/ceiling branch; delayed store before branch to post-update read |
| `0x65116` | `01 65` | `R6` | decrease/underflow branch |

The word is read at `0x650D2` and again at `0x6511E`. The latter read is the post-update value used in the final unsigned minimum against the candidate.

## Evidence pins and validation

- Target ROM: `VERSA f501.bin`, 1,048,576 bytes; MD5 `46991697c502052752a2cabcb84c9e27`; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, 27,045,080 bytes; MD5 `99635224d16ab7705445e27bf233e549`; SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- The ROM and listing were independently materialized and hashed. Every emitted listing byte in ROM interval `[0x6502C, 0x6513E)` was compared with the target binary: **zero byte mismatches**.
- The effective address is established from target instructions, not an inferred label: `R1=0xFFFF1054`, `R0=0xA8`, and the SH-2 indexed forms `mov.w @(R0,R1),Rn` / `mov.w Rn,@(R0,R1)` address `R1+R0 = 0xFFFF10FC`.
- The two ROM step bytes are `ROM[0x8464]=0x04` and `ROM[0x8465]=0x04`. The two UWORD threshold constants are `ROM[0x91A8]=0x0088` and `ROM[0x91AA]=0x002D` (big-endian bytes `00 88 00 2D`).

## Corrected false lead: WO65341 §3.3

The earlier attribution of `sub_AEE10@0xAEE86` to `FFFF10FC` is incorrect. That instruction has `R9=0xFFFF1054` and `R0=0x6A8`, giving `0xFFFF16FC`, not `0xFFFF10FC`. The same function reads that location back at `0xAEF3C`. The exact ROM bytes at `0xAEE80` and `0xAEF36` confirm the base, index and local readback. This corrects the effective-address statement in `CONTROL/WO65341.md` §3.3; that older artifact was not modified here.

## Candidate feeding the state update

At entry, `GBR=0xFFFF9858`.

1. `0x65036` reads UWORD `FFFF9936` (GBR + `0xDE`). `cmp/pz` tests it as a signed 16-bit value; a negative value is replaced by `IVECT1=0xFFFFFFFF`, which is later consumed as UWORD `0xFFFF`. Otherwise the nonnegative word is retained in `R2`.
2. `0x65040` reads UWORD `FFFF9932` (GBR + `0xDA`). The same signed nonnegative test is applied; a negative value becomes `0xFFFF` in `R5`.
3. The initial comparison operands are `R4=normalized(FFFF9936)` and `R5=normalized(FFFF9932)`. If `U8[FFFF1E64].bit6` is set, the additional selector logic applies:
   - `U8[FFFF1E64].bit7` set replaces `R5` with the `FFFF9936` candidate; clear leaves the `FFFF9932` candidate in `R5`.
   - `U8[FFFF1E63].bit0` set replaces `R4` with the saved `FFFF9932` candidate; clear leaves `R4) as the `FFFF9936` candidate.
4. The common comparison at `0x65076–0x6507C` makes `R5=min(R5,R4)`. Thus the selector-adjusted candidate is an unsigned minimum of the selected/sanitized input words.
5. After the selector, `R5` is forced to `0xFFFF` if `U8[FFFF860D].bit3` is set, or (when that bit is clear) if `U8[FFFF8602].bit7` is set.

The signed tests are code behavior only; no physical units or semantic labels are assigned to either input word.

## FFFF10FC exceptional, hold and update paths

Let `S=U16[0xFFFF10FC]` on entry to the update logic and `C=R5` after the candidate selection/override above.

### Exceptional sentinel

At `0x6507E–0x65092`, the exceptional path writes `S'=0xFFFF` and jumps directly to the final `FFFF9858) output store when **both** conditions hold:

- `U8[FFFF1E64].bit6 == 0`; and
- `U8[FFFF1E6C].bit7 == 0`.

The second polarity is important: the code branches away from the sentinel write when bit 7 is set. The sentinel write at `0x65092` is in the delay slot of the branch at `0x65090`; it bypasses the normal post-update read/min sequence.

### Hold

If the exceptional branch is not taken and `U8[FFFF864A].bit7 == 0`, the code branches to `0x65118` without writing `FFFF10FC`. The prior state is held and then read for the final comparison.

### Threshold selection

When `U8[FFFF864A].bit7 == 1`, the routine selects an unsigned UWORD ceiling:

- default: `T=U16[ROM 0x91A8]=0x0088`;
- alternate: `T=U16[ROM 0x91AA]=0x002D`, selected if any of `U8[FFFF3617].bit4`, `U8[FFFF3619].bit7`, or `U8[FFFF3619].bit6` is set.

These are raw ROM constants; no physical conversion or calibration meaning is inferred.

### Increase or decrease

The old state is loaded as UWORD at `0x650D2) and zero-extended. The selected candidate `C` is also zero-extended for the comparison.

- **Increase branch:** taken only when `C >= S` and `U8[FFFF362F].bit3 == 0`. The ROM increment byte at `0x8464` is `4`. The result is `S' = min(S + 4, T)`, written as UWORD at `0x650FE`.
- **Decrease branch:** taken when `C < S` **or** `U8[FFFF362F].bit3 == 1`. The ROM decrement byte at `0x8465` is `4`. If `S >= 4`, the result is `S'=S-4`; if `S < 4`, the code writes the sentinel `0xFFFF` rather than zero. The result is written as UWORD at `0x65116`.

This ordering is important: setting `FFFF362F.bit3` inhibits increase and selects the decrease path. The flag is not an increase-enable bit.

## Post-update consumer

At `0x6511E), the routine reads the updated/held `U16[FFFF10FC]` into `R4`. Both `R4` and `R5` are zero-extended, then the code computes:

`C_out = min(C, U16[FFFF10FC])`

and stores `C_out` as UWORD to `FFFF9858` at `0x6512C` (GBR is still `FFFF9858`). The exceptional sentinel path sets the state to `0xFFFF` and branches to the same output store without the explicit min; because the state is the maximum UWORD value, the omitted min would not reduce `C`.

## Invocation context

The annotated listing contains one direct `bsr sub_6502C` site, at `0x64CDA`, inside `loc_64CC4`. The word at ROM `0x217C8` is `0x00064CC4`, a pointer-table entry to that routine body. Within this entry, `sub_64CEE` and `sub_64E18` precede `sub_6502C`; `sub_65174`, `sub_652FE`, and `sub_65376` follow it. This grounds the call context but does **not** prove a periodic schedule, runtime cadence, or relative timing against other callback paths. The trace does not claim that this is the only possible indirect invocation.

## Open boundaries

- The upstream writers and refresh logic for `FFFF9932`, `FFFF9936`, and the status bytes remain outside this trace.
- The initial/reset value of `FFFF10FC) and any writers outside `sub_6502C` have not been exhaustively established.
- The physical meaning, units, and control-system role of this state word and the ROM thresholds remain unresolved. No donor semantics or calibration conversion is proposed.
- The global RAM cross-reference does not fully represent these register-indexed effective addresses; the result is therefore bounded to the exact instruction/dataflow evidence above rather than a global-writer uniqueness claim.

## Change controls

No ROM, listing, calibration XML, calibration inventory, workbook, donor A2L, shared query crosswalk, or Findings file was changed. This report and its JSON/TSV companions are additive evidence only.
