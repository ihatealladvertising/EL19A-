# EL19A UNM_133–UNM_136 — four selected flat vectors collapse to a two-valued branch flag V1

**Target:** EL19A / FID 8CMCKRN5 / SH7058 big-endian  
**Pinned disassembly:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Parent:** WO90043  
**Disposition:** four distinct 8×1 UBYTE vectors selected by branch; two are all zero and two are flat `0x1A`. All share one computed query and one `sub_22DF8` call. Their output is a two-valued branch flag, not a physical curve.

## Target payloads

| ID | Address | EL19A values | EL13A comparison |
|---|---|---|---|
| UNM_133 | `0x0F1AA–0x0F1B1` | `00 × 8` | `1A × 8` |
| UNM_134 | `0x0F1B2–0x0F1B9` | `1A × 8` | `26 × 8` |
| UNM_135 | `0x0F1BA–0x0F1C1` | `00 × 8` | `1A × 8` |
| UNM_136 | `0x0F1C2–0x0F1C9` | `1A × 8` | `13 × 6, 26 × 2` |

The pinned listing data blocks `dword_F1A8`, `dword_F1B0`, and `dword_F1C0` corroborate the target values and extents.

## Correct reader attribution and common helper

All four pointers are selected in `sub_5ADE8`; they are not read by `sub_5B124`. The inventory's `0x5B18C`, `0x5B190`, `0x5B194`, and `0x5B198` are pointer-literal locations, not reader PCs. The actual common helper call is `0x5AFDA` to `sub_22DF8`; the chosen table pointer is loaded into R4 through the stack slot at `0x5AFD6`.

The shared UBYTE query R5 is computed from `U16[FFFF33E6+6] = U16[FFFF33EC]`:
- multiply by `0x2D0E`;
- shift the product right 15 bits;
- subtract `0x20`;
- clamp to `0..0xFF`.

Exact raw-coordinate expression:
`q = clamp_0_255(floor(U16[FFFF33EC] × 0x2D0E / 0x8000) − 32)`.

`sub_22DF8` uses the implicit eight-point grid `0,32,64,96,128,160,192,224`, interpolates below 224, and returns entry 7 for q≥224. Each selected vector is flat, so the output is independent of q:
- UNM_133 / UNM_135 → `0x00`;
- UNM_134 / UNM_136 → `0x1A`.

The selected output is stored as UBYTE at `FFFF2150+0x908 = FFFF2A58` at `0x5AFE4`.

## Branch selection

The four pointers are alternatives selected only on the path reaching `loc_5AF94`. That path is gated by the preceding table/state flags; within it:
1. R6.bit3 must be clear and R2 must be nonzero, otherwise the routine exits through `loc_5AFE6` without performing this lookup.
2. `FFFF99F4+0x0A = FFFF99FE` bit 0 selects one of two duplicate-payload families.
3. UBYTE `FFFF84CA` is already constrained to 1–3 by the preceding checks. Its value chooses the flat level:
   - `FFFF99FE.bit0=1` and `FFFF84CA=1` → UNM_133 at `0x0F1AA` → output 0.
   - `FFFF99FE.bit0=1` and `FFFF84CA=2 or 3` → UNM_134 at `0x0F1B2` → output 0x1A.
   - `FFFF99FE.bit0=0` and `FFFF84CA=1` → UNM_135 at `0x0F1BA` → output 0.
   - `FFFF99FE.bit0=0` and `FFFF84CA=2 or 3` → UNM_136 at `0x0F1C2` → output 0x1A.

Thus the family bit changes which duplicate block is selected but not the output. On the lookup path, the resulting flag depends only on whether `FFFF84CA` is 1 or 2–3.

## First consumer

The first direct consumer of `FFFF2A58` is in `sub_5AFF2` at `0x5B054`:
- it loads UBYTE `FFFF2A58` into R6 and tests it;
- if zero, it branches to `loc_5B068`, which copies ROM byte `0x855D` into `FFFF1F9A+0x3B`;
- if nonzero (target value `0x1A`), it instead reads `FFFF1F9A+0x3B` and uses that state byte in the following branch logic.

Additional reads of `FFFF2A58` occur at `0x5B084` and `0x5B0DE`; they continue the same flag/state gating. Their broader state meaning is unresolved.

## Conclusion and disposition

These are four distinct 8×1 storage vectors, but one conditional lookup path chooses exactly one pointer and performs one helper call. The target payloads collapse to a binary result: zero when `FFFF84CA=1`, or `0x1A` when `FFFF84CA=2/3`; `FFFF99FE.bit0` selects between byte-identical families. The query is calculated but has no effect on the output because all four vectors are flat.

Keep the four extents separate. Do not combine them into a 32×1 curve or assign physical axes/units. If represented, they belong as raw branch-selected constant vectors, not editable physical calibration. No V7 XML change is made.

**Confidence:** HIGH for target bytes, pointer selection, common helper, query transform, result cell and first consumer; MEDIUM for complete upstream gate provenance; LOW / unresolved for physical meaning.

**No-repeat boundary:** do not repeat the four payloads, shared query, common helper or two-valued output. Reopen only if upstream state/selector semantics or the later FFFF2A58 consumers are resolved.
