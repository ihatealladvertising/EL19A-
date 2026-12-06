# UNM_160 — two actual UWORD readers and zero-divisor / zero-numerator effects

Date: 2026-12-05  
Target: EL19A / 8CMCKRN5 / SH7058  
Source listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
Pinned LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
Source WO: WO90043.

## 1. Correct reader PCs

UNM_160 is `U16_BE[0x0000]` at `0x11722–0x11723`. The two pointer literals are not reader PCs:
- `0x6A1A0` resolves to `0x11722`; actual UWORD read at `0x6A0FA` in `sub_6A0D4`.
- `0x6A4A0` resolves to `0x11722`; actual UWORD read at `0x6A2C0` in `sub_6A2A4`.

The inventory's `sub_69D1C@0x69FFC` attribution is unrelated to these reads. UNM_160 is separate from UNM_159 despite residing in the same `dword_11700` region.

## 2. Reader 1 — zero divisor and error side effect

In `sub_6A0D4`, the routine forms a numerator from RAM values in the `FFFF1054` work area, then loads `U16[0x11722]` into `R6`. The delay-slot instruction at `0x6A102` moves this UWORD into `R0), the divisor argument to `sub_21AC0`.

Because `U16[0x11722]=0`, `sub_21AC0` takes its explicit zero-divisor path:
- writes `0x044E` to `U32[FFFF983C]`;
- returns `0`.

The caller clamps the returned value and stores `U16[FFFF1764]=0) at `0x6A11E`.

## 3. Reader 2 — zero multiplicand and zero result

In `sub_6A2A4`, the routine first requires `U16[FFFF1782]` and `U16[FFFF173C]` to be nonzero. It then reads `U16[0x11722]` at `0x6A2C0), multiplies it by `U16[FFFF1770]`, and passes the product as numerator to `sub_21AC0`, with the already-checked `U16[FFFF1782]` as divisor.

The UNM_160 zero value forces the numerator to zero; the division returns zero without taking the zero-divisor error path. The routine ultimately stores `U16[FFFF178E]=0) at `0x6A324). If either earlier RAM precondition is zero, the routine also stores zero through its explicit fallback branch.

## 4. Disposition

**Established:** target UWORD value; two actual reader functions and read PCs; first use as a divisor; second use as a multiplicand; `sub_21AC0` zero-divisor error value `0x044E); RAM sinks `FFFF983C), `FFFF1764), and `FFFF178E).

**Corrected:** the old reader attribution to `sub_69D1C@0x69FFC` is false. Actual readers are `sub_6A0D4@0x6A0FA` and `sub_6A2A4@0x6A2C0`.

**Unresolved:** producers and broader physical meaning of RAM operands `FFFF173C`, `FFFF1770`, `FFFF1782), and `FFFF1786); external consumers of the error/result cells. No physical units and no XML change.
