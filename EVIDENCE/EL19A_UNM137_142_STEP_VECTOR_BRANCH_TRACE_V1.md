# EL19A UNM_137–UNM_142 — six branch-selected step vectors share one fixed-grid lookup V1

**Target:** EL19A / FID 8CMCKRN5 / SH7058 big-endian  
**Pinned disassembly:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Parent:** WO90043  
**Disposition:** six distinct 8×1 UBYTE step vectors with identical target payload `00 85 85 85 85 85 85 85`; branch-selected alternatives share one query and one `sub_22DF8` call. No physical axis or units.

## Target objects

| ID | Address | EL19A values | EL13A comparison |
|---|---|---|---|
| UNM_137 | `0x0F1CA–0x0F1D1` | `00 85 85 85 85 85 85 85` | `40 4D 4D 4D 80 80 99 99` |
| UNM_138 | `0x0F1D2–0x0F1D9` | `00 85 85 85 85 85 85 85` | `26 66 80 A6 B3 B3 B3 B3` |
| UNM_139 | `0x0F1DA–0x0F1E1` | `00 85 85 85 85 85 85 85` | `26 26 33 40 40 40 40 40` |
| UNM_140 | `0x0F1E2–0x0F1E9` | `00 85 85 85 85 85 85 85` | `40 4D 4D 4D 80 80 99 99` |
| UNM_141 | `0x0F1EA–0x0F1F1` | `00 85 85 85 85 85 85 85` | `26 66 80 A6 B3 B3 B3 B3` |
| UNM_142 | `0x0F1F2–0x0F1F9` | `00 85 85 85 85 85 85 85` | `26 26 33 40 40 40 40 40` |

The pinned LST data block `dword_F1C0` confirms the six target vectors are consecutive and each has the same eight-byte payload.

## Reader and helper attribution correction

All six pointers are selected in `sub_5ADE8`. The inventory's `0x5AF1C`, `0x5AF28`, `0x5AF36`, `0x5AEF8`, `0x5AF04`, and `0x5AF12` locations load pointers; they are not helper call PCs. The selected pointer is passed to the common `sub_22DF8` call at `0x5AFDA`.

This is **not** the `sub_22EFC` / explicit-axis path at `0x5AE88` that uses axis pointer `0x0F186` for a different table family. UNM_137–UNM_142 use `sub_22DF8` and its implicit fixed grid.

## Query and helper

The shared UBYTE query R5 is computed from UWORD `U16[FFFF33E6+6] = U16[FFFF33EC]`:
- multiply by `0x2D0E`;
- shift right 15 bits;
- subtract `0x20`;
- clamp to `0..0xFF`.

`q = clamp_0_255(floor(U16[FFFF33EC] × 0x2D0E / 0x8000) − 32)`.

`sub_22DF8` uses the implicit eight-point grid `0,32,64,96,128,160,192,224`. With each selected table equal to `[0,0x85,0x85,0x85,0x85,0x85,0x85,0x85]`:
- q at/below the first point returns 0;
- the first interval interpolates from 0 to `0x85`;
- q at/above the second point returns the flat `0x85` level, including the endpoint branch.

The selected result is stored at UBYTE `FFFF2150+0x908 = FFFF2A58` at `0x5AFE4`.

## Branch selection

The table-selection path is reached through `loc_5AE98` after the selector range check:
- `FFFF84CA` must be 1–3.
- `FFFF1D7C.bit7` selects the family:
  - bit7 clear → UNM_137 / 138 / 139 at `0x0F1CA`, `0x0F1D2`, `0x0F1DA`;
  - bit7 set → UNM_140 / 141 / 142 at `0x0F1E2`, `0x0F1EA`, `0x0F1F2`.
- Within either family, `FFFF84CA=1` selects the first vector, `=2` the second, and `=3` the third.

All six target vectors are byte-identical, so neither family bit nor selector 1–3 changes the returned curve. They change only the selected storage pointer. The query remains meaningful because the vector steps from 0 to `0x85` over the first 32 query units.

## First consumer

The first direct consumer of `FFFF2A58` is `sub_5AFF2` at `0x5B054`:
- zero result branches to `loc_5B068`, copying ROM byte `0x855D` into `FFFF1F9A+0x3B`;
- nonzero result follows a different path that reads `FFFF1F9A+0x3B` and uses that state byte in subsequent branching.

This consumer treats the curve result as a zero/nonzero control value. Additional reads at `0x5B084` and `0x5B0DE` continue the same state/flag logic. Physical meaning of the selector, query and state remains unresolved.

## Conclusion and disposition

These are six separate 8×1 UBYTE vectors selected as alternatives in one routine. They all share one target payload and one fixed-grid helper, so the output is the same step curve regardless of which pointer is selected. Do not combine the six extents into one 48×1 curve; retain separate addresses if represented. No physical axis is established. No V7 XML change is made.

**Confidence:** HIGH for payloads, branch family/selector, shared query, helper, output cell and first consumer; LOW / unresolved for physical meaning and later state consumers.

**No-repeat boundary:** do not repeat the six payloads, shared query or helper. Reopen only if the state/selector or downstream `FFFF2A58` consumers gain proven external meaning.
