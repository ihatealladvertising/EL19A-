# EL19A UNM_121 — zero 16-point lookup and zero multiplicative contribution V1

**Target:** EL19A / FID 8CMCKRN5 / SH7058 big-endian  
**Pinned disassembly:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Parent:** WO90043  
**Disposition:** target-read 16×1 UBYTE all-zero lookup; result is multiplied and rounded into a zero UWORD contribution. Physical meaning unresolved.

## Target object and reader

UNM_121 covers `0x0EE48–0x0EE57`, 16×1 UBYTE:
- EL19A: 16 zero bytes.
- EL13A comparison: `00 00 00 00 00 05 09 0E 15 15 15 15 15 15 15 15`.

The pinned listing's data declaration at `dword_EE28` shows the active 16-byte block at `0x0EE28–0x0EE37` followed by zero-filled bytes; the exact UNM_121 window `0x0EE48–0x0EE57` is all zero. In `sub_40790`, pointer `0x0EE48` is loaded from literal `off_40C40` at `0x40A20`, and `sub_22E10` is called at `0x40A26`. The literal `0x40C40` is a pointer-pool location, not the reader PC.

## Query and helper contract

- GBR is `FFFF1028`; the source byte is read from `FFFF1C6C+5 = FFFF1C71` at `0x40A12`.
- The byte is doubled at `0x40A16`; the UWORD is capped to `0xFF` at `0x40A1A–0x40A1E`.
- Exact query: `q = min(255, 2 × U8[FFFF1C71])`.
- `sub_22E10` uses a 16-point implicit grid `0,16,32,…,240`; for `q >= 0xF0` it returns entry 15, and below that it interpolates adjacent UBYTE entries.
- All sixteen entries are zero, so the helper result is exactly zero for every UBYTE query.
- The returned UBYTE is zero-extended, shifted left one and stored as UWORD at `FFFF1054+0x3CE = FFFF1422` at `0x40A32`.

## First consumer and downstream effect

The first consumer is in the same `sub_40790` routine:
- At `0x40AFA`, the routine sign-extends a separate UBYTE-derived result into R4.
- At `0x40B02`, it reads UWORD `FFFF1422`; at `0x40B06` it multiplies that value by signed R4.
- The product is stored in R2 at `0x40B08`; `sub_223FE` at `0x40B12` arithmetic-shifts R0 right five places. Zero remains zero.
- The caller clamps the result to signed 16-bit range and stores UWORD zero at `FFFF1054+0x428 = FFFF147C` at `0x40B2C`.

The routine later reads `FFFF147C` and `FFFF1054+0x5D2 = FFFF1626`, subtracts the latter from the former, clamps to signed 16-bit range, and stores at `FFFF1054+0x426 = FFFF147A` at `0x40C16`. With this table's zero contribution, the final stored value on this path is `clamp_s16(0 − U16[FFFF1626])`.

Other control paths in `sub_40790` can bypass the table read and initialize the intermediate fields. Do not collapse those branch alternatives into one unconditional path.

## Conclusion and disposition

UNM_121 is a 16×1 UBYTE all-zero lookup on the proven 0–240/step16 helper grid. Its result is doubled into UWORD `FFFF1422`, then used as a multiplicative factor; because it is zero, the product, rounded value and `FFFF147C` contribution are zero. The later signed-difference output is therefore based on `FFFF1626` alone on the observed table path.

No physical meaning is established for `FFFF1C71`, `FFFF1626`, `FFFF147A`, or the routine's gates. No V7 XML object exists at `0x0EE48`; this is a non-tunable constant-surface candidate, not an editable physical curve. No XML change is made.

**Confidence:** HIGH for payload, pointer/read PC, query arithmetic, helper grid/endpoint, result store, first consumer and zero contribution; LOW / unresolved for physical meaning and terminal consumers.

**No-repeat boundary:** do not repeat the 16-zero payload or helper contract. Continue only if producer or terminal-consumer evidence changes the disposition.
