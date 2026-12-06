# UNM_160 — two actual UWORD readers and shared scaling-factor use

**Correction to the initial draft:** the target UWORD at `0x11722` is `0x2D42`, not zero. The initial zero-value/divide-by-zero interpretation is withdrawn. The raw LST bytes at `dword_1171C` and the unmapped-target inventory both show `2D 42`.

Date: 2026-12-05  
Target: EL19A / 8CMCKRN5 / SH7058  
Source listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
Pinned LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
Source WO: WO90043.

## 1. Target value and reader PCs

UNM_160 is `U16_BE=0x2D42` at `0x11722–0x11723). It is an exact target-side duplicate of `U16[0x0971A]=0x2D42`; this is a duplicate fingerprint, not proof of shared physical meaning.

The two pointer literals are not reader PCs:
- `0x6A1A0` resolves to `0x11722); actual UWORD read at `0x6A0FA` in `sub_6A0D4`.
- `0x6A4A0` resolves to `0x11722`; actual UWORD read at `0x6A2C0` in `sub_6A2A4`.

The previous `sub_69D1C@0x69FFC` attribution is unrelated. These are two separate reader routines.

## 2. Reader 1 — divisor in a signed scaling calculation

In `sub_6A0D4`, the routine forms a numerator from values in the `FFFF1054` work area, then loads `U16[0x11722]=0x2D42`. The delay-slot instruction at `0x6A102` moves this UWORD into `R0), the divisor argument to `sub_21AC0`.

Because the divisor is nonzero, the normal division path runs; the helper's `FFFF983C=0x044E` zero-divisor error path is **not** taken. The quotient is clamped to signed 16-bit range `[-32768,32767]` and stored at `U16[FFFF1764]` by `0x6A11E).

## 3. Reader 2 — multiplicand in a second signed scaling calculation

In `sub_6A2A4`, the routine first requires `U16[FFFF1782]` and `U16[FFFF173C]` to be nonzero. It then reads `U16[0x11722]=0x2D42) at `0x6A2C0`, multiplies it by `U16[FFFF1770]`, and passes that product as numerator to `sub_21AC0`, with the already-checked `U16[FFFF1782]` as divisor.

The resulting value is bounded, scaled, and divided again using `U16[FFFF173C]`; the final signed 16-bit result is stored at `U16[FFFF178E]` by `0x6A324`. If either initial RAM precondition is zero, the routine takes its explicit zero fallback.

## 4. Disposition

**Established:** target value `0x2D42); exact duplicate at `0x0971A); two actual reader functions and read PCs; first use as divisor; second use as multiplicand; signed RAM outputs `FFFF1764` and `FFFF178E`.

**Corrected:** the earlier draft's zero-value and divide-by-zero claims are withdrawn. With the actual nonzero value `0x2D42`, neither reader triggers the helper's zero-divisor error on account of UNM_160.

**Unresolved:** producers and broader physical meaning of RAM operands `FFFF173C`, `FFFF1770`, `FFFF1782), and `FFFF1786); external consumers of the result cells. No physical units and no XML change.
