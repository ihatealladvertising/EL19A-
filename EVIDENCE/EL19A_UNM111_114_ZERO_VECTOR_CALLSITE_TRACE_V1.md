# EL19A UNM_111–UNM_114 Zero-Vector Callsite Trace (V1)

## Scope

Bounded trace for four 8×1 UBYTE zero vectors at ROM `0x0E5D0–0x0E5EF`
(`UNM_111`–`UNM_114` in `VERSA f501.bin` (EL19A). Read-only analysis of the
pinned disassembly listing; no ROM/LST/A2L/XML/Findings/tools modified and no
semantic inference beyond code/data flow.

## Pinned inputs

- Target ROM: `VERSA f501.bin`
  SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
- Listing: `out/wo90063/el19a.lst`
  SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`
- Inventory: `INDEX/el19a_vs_el13a_unmapped_targets.tsv` (UNM_111–UNM_114 rows)
- Comparator ROM: `EVIDENCE/23710-EL13A-08-C11-MR18DE-CVT.bin` (nonzero bytes at
  the same offsets; EL19A bytes are all `00`

## Callsite

- Function: `sub_5B336` (ROM `0x5B336`
- Single caller located: `bsr sub_5B336` at `0x5BF04` inside the `0x5BEC8…`
  block, after `sub_5B124` / `sub_5B1F4` / `sub_5B29C`.
- The function is invoked only when the surrounding `0x5BECC` test path permits
  it (r6==0 at `0x5BECC`; otherwise it is skipped.

## Control flow inside sub_5B336 (relevant branch)

1. GBR set to `FFFF84C9`; r5 = `(byte_8CD3 & 0x10) ? ...` path flag.
2. The `0x5B368` path is taken when the `0x8CD3` bit4 flag or the
   `FFFF85FF` bit6 condition holds; otherwise the `0x5B3E0` path.
3. In the `0x5B4CE` sub-path (FFFF85FF bit3 set and the `0x8CD3` bit4 flag
   clear), r7 is the raw `U8[FFFF84CB]` value. A separate copy is clamped to
   1..4 for an earlier lookup; this branch compares raw r7 with 1. R6 is
   `U8[FFFF99FE].bit0`, read from RAM via `FFFF99F4+0x0A` at `0x5B4FE`.
4. Query index r5 is computed from RAM word `FFFF33EC`:
   `r5 = ((FFFF33EC * 0x2D0E) >> 15) - 32`, clamped to `0..255`.
5. Branch selection at `0x5B560`:
   - r6==0 (RAM flag clear): raw r7>1 → `0xE5D8` (UNM_112); else `0xE5E0` (UNM_113).
   - r6==1 (RAM flag set): raw r7>1 → `0xE5D0` (UNM_111); else `0xE5E8` (UNM_114).
   The producer/freshness of `FFFF99FE.bit0` is not established here; no family
   is fixed by ROM byte `0x99FE`.
6. The selected table base (r4) and query (r5) are passed to `sub_22DF8` at
   `0x5B57E`; the four table-pointer loads occur at `0x5B56A`, `0x5B56E`,
   `0x5B576` (table pointer load), and `0x5B57A`.

## sub_22DF8 contract

- Input: r4 = base of an 8-byte UBYTE table, r5 = query byte (0..255).
- If r5 >= 0xE0 (224): return `table[7]` (clamp).
- Else: `loc_23508` uses the implicit grid `0,32,64,96,128,160,192,224`
  and interpolates the adjacent UBYTE values.
- Return value in r0 is an unsigned byte.

All four target tables are all zero, so whichever conditional alternative is
selected, `sub_22DF8` returns `0` for any query.

## Result sink

- `r2 = sub_22DF8_result` (0 on EL19A).
- `r6 = extu.b` of RAM byte at `FFFF2A58` (`FFFF2150+0x908`.
- Product `r2 * r6` stored as UWORD to `FFFF115A` (`mov.w r2, @(0x106, FFFF1054)`.
  On EL19A this is always `0`.

## First meaningful consumer

- `0x5BA2E…0x5BA48`: loads UWORD at `FFFF14E8` (`FFFF1054+0x494`; if nonzero,
  reads `FFFF115A`, subtracts it, clamps the result to >=0, and stores back to
  `FFFF14E8`. Thus `FFFF115A` acts as a subtrahend in an error/accumulator
  update. With the zeroed vectors the contribution is 0.

## EL19A byte verification

- `0x0E5D0`: `00 00 00 00 00 00 00 00` (UNM_111)
- `0x0E5D8`: `00 00 00 00 00 00 00 00` (UNM_112)
- `0x0E5E0`: `00 00 00 00 00 00 00 00` (UNM_113)
- `0x0E5E8`: `00 00 00 00 00 00 00 00` (UNM_114)
- ROM flag byte `0x99FE` = `0xFF` (r6=1 on EL19A).

## Guardrails

- Read-only: ROM, listing, A2L, XML, Findings, and tools were not modified.
- No XML parsing or schema changes.
- No semantics/physical-meaning inference beyond observed code/data flow;
  RAM symbol names above are address labels only.
- No new FND/REC created (no material change beyond the trace deliverable).

## Deliverables

- `EVIDENCE/EL19A_UNM111_114_ZERO_VECTOR_CALLSITE_TRACE_V1.md`
- `EVIDENCE/EL19A_UNM111_114_ZERO_VECTOR_CALLSITE_TRACE_V1.tsv`

## Audit correction — RAM selector, not ROM constant (2026-12-05)

The original reachability statement above was incorrect and is superseded by this correction.

At `0x5B4FC–0x5B508`, the code loads base pointer `FFFF99F4`, reads byte `FFFF99FE` at offset `+0x0A), masks bit 0, and moves that RAM bit into R6. It does **not** read ROM address `0x99FE`. The ROM byte value `0xFF` therefore cannot establish R6=1.

The four conditional pointer choices are:
- `R6=0`, raw `U8[FFFF84CB]>1` → `UNM_111` (`0x0E5D0)).
- `R6=0`, raw `U8[FFFF84CB]<=1` → `UNM_114` (`0x0E5E8)).
- `R6=1`, raw `U8[FFFF84CB]>1` → `UNM_112` (`0x0E5D8)).
- `R6=1`, raw `U8[FFFF84CB]<=1` → `UNM_113` (`0x0E5E0)).

The separate 1–4 clamp prepared earlier in the routine is not the selector used by these four branches; this branch compares raw R7 with 1. The actual common `sub_22DF8` call is at `0x5B57E`. The four pointer-load sites are `0x5B56A`, `0x5B56E`, `0x5B576` (table pointer load), and `0x5B57A`.

The helper's implicit query grid is `0,32,64,96,128,160,192,224`; q≥`0xE0` returns the final point. Since every target vector is all zero, every selected branch returns zero, and `FFFF115A` is zero. The first consumer at `0x5BA3A` subtracts that zero from `FFFF14E8` on its guarded path.

**Unresolved:** producer/freshness and full operating-state domain of RAM `FFFF99FE.bit0`; do not claim which family is active in every operating mode. The ROM byte at `0x99FE` is irrelevant to this branch.
