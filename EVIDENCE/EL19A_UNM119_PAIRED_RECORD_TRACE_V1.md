# EL19A UNM_119 — paired three-byte direct-index byte blocks V1

**Target:** EL19A / FID 8CMCKRN5 / SH7058 big-endian  
**Pinned disassembly:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Parent:** WO90043  
**Disposition:** two adjacent three-byte byte records used as paired indexed fields; not a curve or axis. Target table-derived pair is constant `[0xFF,0x00]` for both reachable selector values. Physical semantics unresolved.

## Frozen inventory baseline

UNM_119 records `0x0ED2E–0x0ED33` (6 bytes, 5 differing):
- EL19A: `02 00 00 06 FF FF`
- EL13A comparison: `00 01 00 00 04 00`

The two three-byte spans are:
- record A: `0x0ED2E–0x0ED30` = `02 00 00`;
- record B: `0x0ED31–0x0ED33` = `06 FF FF`.

The inventory's `0x49420` and `0x49424` references are literal-pool locations, not the byte-read instruction PCs. Those literals contain pointers to `0x0ED31` and `0x0ED2E`, respectively. Actual indexed byte reads are at `0x49332` and `0x4933C`.

## Caller and entry state

`sub_491BC` is called at `0x47C2C`. The caller prepares R4, R5, R6 and R7 from its local state and a UWORD at the pointer in R6. Inside `sub_491BC`:
- R9 is set to `FFFF1054`.
- R10 is set to `FFFF1D7C`.
- R7 is loaded from `U8[FFFF1054+0x19F] = U8[FFFF11F3]`.
- The routine tests `U8[FFFF1D7C+5].bit7`; if clear, it takes the early alternative to `loc_493BE` and does not execute the two UNM_119 table reads. The table-read path is therefore conditional, not unconditional.

## Selector and actual byte reads

The table-read branch reaching `0x49308` derives R6 as 1 or 2 from UBYTE `FFFF1054+0x1E7 = FFFF123B` and the two ROM bytes at `0x8DC8` / `0x8DC9`:
- If `U8[FFFF123B] >= U8[0x8DC8]`, R6 becomes 2.
- Otherwise it compares against `U8[0x8DC9]`: if the value is also below this second threshold, R6 becomes 1; otherwise R6 becomes 2.

The selected R6 value is therefore 1 or 2 on this branch.

1. At `0x4932A`, the routine loads pointer `0x0ED31` from literal `off_49420`. At `0x49332`, it reads `U8[0x0ED31+R6]`:
   - R6=1 → `0x0ED32 = 0xFF`
   - R6=2 → `0x0ED33 = 0xFF)
   The result is stored at `FFFF1054+0x560 = FFFF15B4` at `0x49338`.

2. At `0x49336`, the routine loads pointer `0x0ED2E` from literal `off_49424`. At `0x4933C`, it reads `U8[0x0ED2E+R6]`:
   - R6=1 → `0x0ED2F = 0x00`
   - R6=2 → `0x0ED30 = 0x00)
   The result is stored at `FFFF1054+0x55E = FFFF15B2` at `0x49344` (BRA delay slot).

Thus the target's selected pair is always `FFFF15B4=0xFF` and `FFFF15B2=0x00` for either reachable selector value. The selector R6 is also written to `FFFF15B3` at `0x4932C`, but that byte is later overwritten by R7 at `0x493DC`; do not treat the temporary selector store as a persistent output.

The first byte of each three-byte span (`0x0ED2E=0x02` and `0x0ED31=0x06`) is not read by these two indexed operations. Its role is unresolved.

## First consumer and target sentinel path

- At `0x49380–0x49386`, the routine reads `FFFF15B4`, zero-extends it, and compares it with `0xFF`.
- Because both reachable table entries in record B are `0xFF`, the equality branch to `loc_493C0` is always taken on this table-read path.
- At `loc_493C0`, bit 2 of `U8[FFFF3628+6]` controls whether the routine rewrites default bytes. If bit 2 is clear, it writes `FFFF15B4=0xFF`, `FFFF15B2=0x00` and `FFFF15B1=0x00`; these match the table-derived values for the first two destinations. If bit 2 is set, the selected values remain.
- The later read of `FFFF15B2` at `0x493A6` is on the alternative path where `FFFF15B4 != 0xFF`; the current target payload bypasses that read whenever the table-read branch is taken.
- Other branches in `sub_491BC` set defaults or take early exits without reading UNM_119. Preserve those alternatives.

A full-listing search found no other direct literal-pointer loads to `0x0ED2E` or `0x0ED31`. No later direct absolute consumer of `FFFF15B2`, `FFFF15B3` or `FFFF15B4` was established; this does not exclude indirect/base-relative use elsewhere.

## Conclusion and representation

UNM_119 is not a six-point calibration curve. It is two adjacent three-byte data records whose second/third bytes are indexed at selector 1 or 2 by a conditional path in `sub_491BC`. On the target bytes, the selected pair is invariant `[0xFF,0x00]`; the first byte in each record is not read by these two operations. The first selected byte is immediately recognized as `0xFF` sentinel, with default-reset logic preserving the same `FFFF15B4` / `FFFF15B2` pair.

Retain the six-byte region as raw/provisional record data; do not create a 6×1 curve, assign an axis, or infer what the two record headers mean. No XML change is made. The exact byte payload above is taken from the frozen UNM inventory; this pass did not independently extract the bytes from the hash-pinned ROM.

**Confidence:** HIGH for pointer values, read PCs, selector range 1–2, effective byte addresses, target selected pair and sentinel branch; MEDIUM for the full upstream path condition; LOW / unresolved for record-header and physical meanings, and later indirect consumers.

**No-repeat boundary:** do not repeat the two selected fields or their constant target pair. New work should identify the producer/domain of `FFFF123B`, the two ROM threshold bytes' function, or any indirect consumers of the RAM outputs.
