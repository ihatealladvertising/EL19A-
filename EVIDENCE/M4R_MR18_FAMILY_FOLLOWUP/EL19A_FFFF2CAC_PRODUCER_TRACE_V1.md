# EL19A FFFF2CAC — Peripheral Sample Producer (V1)

**Disposition:** RECORD_ONLY — address-level hardware data provenance; signal identity and physical units remain unresolved.
**Target:** UWORD at RAM address `0xFFFF2CAC`.
**Writer:** `loc_252E4@0x00025388`.
**Peripheral read:** UWORD at `0xFFFFF80E` via `sub_2AA64` selector 7.
**Trace date:** 2026-12-04.

## Result

`loc_252E4` obtains a UWORD from `sub_2AA64` with selector argument `R4=7`. The helper's selector-7 branch configures and polls a memory-mapped control/status pair at `FFFFF819` / `FFFFF818`, then reads UWORD `FFFFF80E`. It zero-extends this word into the return register `R0`. The caller zero-extends the result again, shifts right by two three times, and stores the result as UWORD to `FFFF2CAC`.

Exact expression:

`FFFF2CAC = U16(U16[0xFFFFF80E] >> 6)`

The three `SHLR2` instructions perform a total six-bit logical right shift. The stored value is therefore in the mathematical range `0..0x03FF` for a UWORD source. This is a raw arithmetic description only; no sensor name, signal role, physical unit or calibration conversion is assigned.

## Writer, selector and immediate arithmetic

| PC | Bytes | Instruction / effect |
|---|---|---|
| `0x21768` | `00 02 52 E4` | Pointer-table word `0x000252E4`, referencing `loc_252E4` |
| `0x252E4` | — | `loc_252E4` code entry |
| `0x2537A` | `4E 0B` | `JSR @R14` to `sub_2AA64` |
| `0x2537C` | `E4 07` | Delay slot sets `R4=7`, the helper selector |
| `0x2537E` | `62 0D` | `EXTU.W R0,R2`, zero-extend helper return |
| `0x25380` | `D5 5A` | Load `R5=0xFFFF2CAC`, the destination pointer |
| `0x25382` | `42 09` | First `SHLR2 R2` |
| `0x25384` | `42 09` | Second `SHLR2 R2` |
| `0x25386` | `42 09` | Third `SHLR2 R2` |
| `0x25388` | `25 21` | `MOV.W R2,@R5`, store UWORD at `FFFF2CAC` |

The helper's result is already zero-extended at `0x2AB26`; the caller's `EXTU.W` is redundant for sign handling but explicitly confirms the UWORD interpretation before scaling.

## `sub_2AA64` selector-7 path

At helper entry, `EXTU.B R4,R5` converts the call argument to selector `7`. The comparison at `0x2AA86` tests whether selector exceeds `0x0B`; selector 7 does not, so execution takes the first address-selection branch.

That branch sets:

- `R10 = 0xFFFFF800` (load signed immediate `-8`, then shift left eight).
- `R12 = 0xFFFFF819` (base plus `0x19`).
- `R14 = 0xFFFFF818` (base plus `0x18`, set in a delayed-branch slot).

The helper manipulates control bits in the two byte registers, writes the selected channel value, and polls bit 7 at `FFFFF818` until it becomes set. It then performs its final indexed data read:

| PC | Bytes | Effect |
|---|---|---|
| `0x2AB20` | `60 5C` | `R0=U8(R5)=7` |
| `0x2AB22` | `40 00` | `R0=R0<<1=0x0E` |
| `0x2AB24` | `02 AD` | Read `MOV.W @(R0,R10),R2`; address `FFFFF800+0x0E=FFFFF80E` |
| `0x2AB26` | `60 2D` | `EXTU.W R2,R0`; return the peripheral word as UWORD |
| `0x2AB30` | `00 0B` | Return to caller; `R0` retains the sample |

The indexed read is not a scaled-address guess: the code explicitly doubles selector 7 at `0x2AB22`, then uses the unscaled indexed `MOV.W` at `0x2AB24`.

## Corrected xref and entry-label disposition

The corrected global RAM xref has a direct UWORD write row for PC `0x25388`, with base `FFFF2CAC` and opcode `25 21`. Its owner label is `INT_TRAPA62`; the annotated listing labels the corresponding code entry `loc_252E4`. Both labels are preserved as source metadata; the effective write is established from the exact PC, opcode, register setup and raw ROM bytes.

The pointer-table word at ROM `0x21768` is `0x000252E4`. A direct named BSR to `loc_252E4` was not found in the bounded reference search. The table entry does not establish dispatch cadence or runtime frequency.

A separate xref row at `0x20A3C` writes `FFFF2CAA`, not `FFFF2CAC`; the adjacent word must not be merged with this target.

## Evidence pins and byte validation

- Target ROM: repository-root `VERSA f501.bin`, 1,048,576 bytes; MD5 `46991697c502052752a2cabcb84c9e27`; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, 27,045,080 bytes; MD5 `99635224d16ab7705445e27bf233e549`; SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- Independent target-ROM/listing comparisons: pointer `[0x21768,0x2176C)` — 4 bytes, zero mismatches; caller `[0x252E4,0x253A2)` — 190 bytes, zero mismatches; helper `[0x2AA64,0x2AB34)` — 208 bytes, zero mismatches.
- Raw target bytes confirm `JSR`/selector `4E 0B E4 07` at `0x2537A`, the target store `25 21` at `0x25388`, selector-path code and peripheral read `02 AD 60 2D` at `0x2AB24`/`0x2AB26`.
- Corrected xref: `EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv`, blob `2e7771338842e6700874ca00bfafea5fe8f1ceee`; exact effective-address write row at PC `0x25388`.

## Open boundaries

- The electrical/functional identity of peripheral register `FFFFF80E` is not established here.
- The upstream hardware source of the register value, conversion timing beyond the observed bit-7 poll, update cadence of `loc_252E4`, and table dispatcher remain unresolved.
- Additional writers outside the reviewed xref/code paths are not globally excluded.
- The meaning and units of `FFFF2CAC` remain unresolved. No donor semantics or calibration interpretation is assigned.

## Change controls

This is additive evidence only. No ROM, listing, calibration XML, calibration inventory, workbook, donor A2L, shared query crosswalk, or Findings file was changed.
