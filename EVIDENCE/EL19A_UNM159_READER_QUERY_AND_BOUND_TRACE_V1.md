# UNM_159 — actual reader, dynamic query producer and paired bound use

Date: 2026-12-05  
Target: EL19A / 8CMCKRN5 / SH7058  
Source listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
Pinned LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
Source WO: WO90043.

## 1. Correct reader attribution

The inventory's `sub_69D1C@0x69FFC` attribution is incorrect. `sub_69D1C` is a separate routine ending before the literal pool. The pointer literal at `0x69FFC` resolves to `0x11714`; it is consumed by reader block `loc_69DA4`, which is also present in the dispatch table at `0x218B8`.

The actual UWORD reads of the UNM_159 pair are:
- First word `U16[0x11714]=0x0FA7`: `0x69E2A`, `0x69E4E`, `0x69F4A`, `0x69F9A`.
- Second word `U16[0x11716]=0x0315`: `0x69E5A`, `0x69F56`.

The pair is two UWORD_BE values at `0x11714–0x11717`. The target values are exact copies of the separated target words `U16[0x095A6]=0x0FA7` and `U16[0x095B4]=0x0315`; this is a duplicate fingerprint, not proof of a shared physical structure.

## 2. Dynamic query producer: U16[FFFF8572]

`sub_69B24`, called from `loc_69C2A` at `0x69C2C`, produces the RAM value read by `loc_69DA4`.

When `FFFF8CD3.bit7` is clear, it computes a candidate for `U16[FFFF8570]`:
- Reads `U32[FFFF2D18]`, arithmetic-shifts it right by five.
- Forms `18 × (U32[FFFF2D18] >> 5)`.
- Calls `sub_21AC0` with divisor `0x0AC8`.
- Caps the result at `U16[FFFF8566]` and stores it to `FFFF8570`.

When `FFFF8CD3.bit7` is set, the `FFFF8570` recomputation is skipped.

The `FFFF1E4D.bit7` gate then controls `FFFF8572`:
- Bit 7 clear: copy `U16[FFFF8570]` directly to `U16[FFFF8572]`.
- Bit 7 set: blend the new `FFFF8570) value with the previous `FFFF8572) value using ROM byte `U8[0x8E22]` as the 8-bit weight, with rounding and UWORD clamping.

Thus `U16[FFFF8572]` is a stateful, potentially smoothed UWORD input, not a ROM axis value. Its physical meaning remains unresolved.

## 3. Reader behavior and first RAM consumers

`loc_69DA4` reads `U16[FFFF8572]` at `0x69E1E` and tests it for zero.

- If zero, the first pair word `0x0FA7` is read at `0x69E2A` and copied to `U16[FFFF1740]` at `0x69E2E`.
- On a nonzero path, `sub_21BE4` computes a scaled quotient using `U16[FFFF8572]` as divisor and a numerator derived from `U16[0x11744]`; the result is compared against both pair words. The first word is read at `0x69E4E), the second at `0x69E5A), and the branch result is stored to `U16[FFFF1744]` at `0x69E66`.
- A second scaled-division path uses `U16[FFFF8570]` as the numerator source and the same `U16[FFFF8572]` divisor. It reads the pair at `0x69F4A) / `0x69F56` and stores the bounded result to `U16[FFFF1744]` at `0x69F62`.
- A later fallback reads the first pair word at `0x69F9A` and stores `0x0FA7` to `U16[FFFF1742]` at `0x69F9C`.

The first word is therefore both a fallback constant and one comparison bound. The second word participates in the branch-specific comparison/bound sequence; it is not directly copied to RAM. Do not assign a physical label to either value.

## 4. Disposition

**Established:** exact target values; duplicate words at `0x095A6) / `0x095B4); correct reader block and six actual UWORD read PCs; dispatch-table reference; dynamic `FFFF8572) producer; zero fallback; quotient/bound use; first RAM stores.

**Corrected:** replace `sub_69D1C@0x69FFC` with `loc_69DA4` and the six actual read PCs. The literal pool address is not a reader PC.

**Unresolved:** physical meaning/units; full external consumers of `FFFF1740`, `FFFF1742), and `FFFF1744`; exact producer semantics of the underlying U32/U16 inputs beyond the traced arithmetic. Keep UNM_159 raw and separate from UNM_160. No XML change.
