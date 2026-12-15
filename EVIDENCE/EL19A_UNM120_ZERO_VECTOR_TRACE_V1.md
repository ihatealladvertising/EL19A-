# EL19A UNM_120 — 16-point zero vector and zeroed contribution to FFFF85D8 V1

**Target:** EL19A / FID 8CMCKRN5 / SH7058 big-endian  
**Pinned disassembly:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Parent:** WO90043  
**Disposition:** target-read 16×1 UBYTE all-zero lookup; exact zero result; the downstream multiplicative contribution is zero and the final `FFFF85D8` calculation reduces to `U8[FFFF1C71] × 64`. Physical meaning unresolved.

## Target object and reader

UNM_120 covers `0x0ED8C–0x0ED9B`, 16×1 UBYTE:
- EL19A: 16 zero bytes.
- EL13A comparison: `00 00 00 00 00 1B A4 A6 A6 A6 A6 A6 A6 A6 A6 A6`.

The pinned listing's data declaration at `0x0ED8C` explicitly shows sixteen `0x00` bytes. In `sub_3BC68`, pointer `0x0ED8C` is loaded from literal `off_3BF54` at `0x3BE7E`; `sub_22E10` is called at `0x3BE84`. The JSR delay slot at `0x3BE86` zero-extends R5 after the call.

## Query construction

The initial UBYTE input is `U8[FFFF1C71]`, loaded through GBR `FFFF1C6C+5`:
- If this byte is zero, the query is set to zero and the division helper is skipped.
- If nonzero, ROM byte `U8[0x8399].bit3` selects one of two `sub_21BE4` input paths:
  - bit3 set: R0 = `10 × U8[FFFF1C71]`; R1 = `U16[FFFF8534+0x36] << 10`.
  - bit3 clear: R0 = `U8[FFFF1C71]`; R1 = `U8[FFFF848A+6] << 11`.
- `sub_21BE4` returns the transformed value in R0. The caller caps it to `0xFF` at `0x3BE70–0x3BE7A`; that capped UBYTE becomes the lookup query in R5.

The operands and helper path are proven; no physical units are assigned to the transformed query.

## Lookup helper contract and result

`sub_22E10`:
- For query `q >= 0xF0`, returns table entry 15 (the `mov.b @(0xF,r4),r0` RTS delay slot).
- For `q < 0xF0`, enters `loc_2350C), which derives the four-bit interval index and fractional position, then interpolates adjacent UBYTE entries. The implicit grid is `0,16,32,...,240` (16 points, step 16).
- With all 16 entries at `0x0ED8C–0x0ED9B` equal to zero, the result is exactly zero for every UBYTE query, including the endpoint path.

The UBYTE result is stored at `FFFF1990+0x296 = FFFF1C26` at `0x3BE8E`.

## First consumer and sink

The first consumer is in the same `sub_3BC68` routine:
- At `0x3BF70–0x3BF74`, the code tests bit 6 of `U8[FFFF8602+1]`.
- If set, `0x3BF7E` reads `U8[FFFF1C26]`, multiplies it by the current UBYTE in R6, and shifts the product right three bits at `0x3BF82–0x3BF88`.
- If the bit is clear, the alternate path loads `IVECT1` into R5 (zero) and bypasses the read.
- Both paths store the resulting UWORD at `FFFF1990+0x20C = FFFF1B9C` at `0x3BF8E`. Because the table result is zero, `FFFF1B9C` is zero on either path.

The routine then loads `U8[FFFF1C71]`, shifts it left eight, adds the UWORD at `FFFF1B9C`, and shifts right two. With `FFFF1B9C=0`, the final value is exactly `U8[FFFF1C71] × 64`, stored as UWORD at `FFFF85C4+0x14 = FFFF85D8` at `0x3BFA6`. The maximum is 16,320, so the subsequent UWORD saturation does not bind for a UBYTE source.

Thus the zero vector's output is consumed conditionally but contributes exactly zero to the downstream product. The final `FFFF85D8` value is independent of the vector on the observed path.

## Unresolved boundaries and disposition

- The physical meaning and producer/domain of `FFFF1C71`, `FFFF8534+0x36`, `FFFF848A+6`, and `FFFF85D8` remain unresolved.
- The meaning of the `0x8399.bit3` and `FFFF8602+1.bit6` branch gates is unresolved.
- The full terminal consumers of `FFFF85D8` were not established in this bounded pass.
- No V7 XML object exists at `0x0ED8C`. The 16×1 zero vector is a strong non-tunable constant-surface candidate; if represented, use the proven raw query grid 0–240 step16 or a static index axis, without physical units. No XML change is made.

**Confidence:** HIGH for table bytes, pointer/read PC, helper grid and endpoint, zero result, first consumer and final arithmetic reduction; LOW / unresolved for physical meanings and terminal consumers.

**No-repeat boundary:** do not repeat the all-zero payload or 16-point helper contract. Continue only if producer/terminal-consumer evidence changes the disposition.
