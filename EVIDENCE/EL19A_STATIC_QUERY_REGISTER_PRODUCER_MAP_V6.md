# EL19A Static Query-Register Producer Map — V6 Addendum (FFFF85D8/D9 and FFFF85DA/DB word-field reconciliation)

**Disposition:** RECORD_ONLY; additive static SH-2 writer and copy-field reconciliation. No live logging, ROM, LST, A2L, XML, calibration, scanner, or tooling changes.  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058, big-endian, 1 MiB.  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.  
**Parent evidence:** `EL19A_STATIC_QUERY_REGISTER_PRODUCER_MAP_V4.md`, `EL19A_STATIC_QUERY_REGISTER_PRODUCER_MAP_V5.md`, `EL19A_STATIC_QUERY_REGISTER_PRODUCER_MAP_V3.md`, and WO90260.

## 1. Finding — V4's three unresolved byte labels collapse to two UWORD fields

The V4 inputs `FFFF85D8`, `FFFF85D9`, and `FFFF85DB` are not three unrelated one-byte state values:

- `FFFF85D8/FFFF85D9` are the high and low bytes of **one UWORD**, `U16[FFFF85D8]`. The target writes that word from `sub_3BC68` at PCs `0x3BD12` and `0x3BFA6`.
- `FFFF85DA/FFFF85DB` are the high and low bytes of **one UWORD**, `U16[FFFF85DA]`. The word is written in the BSR delay slot at `0x3477A` from the already-computed `U16[FFFF8596] >> 3` value.

The periodic 40-byte copy `FFFF85C4 -> FFFF859C` preserves these UWORD pairs at matching offsets:

| Source field | Copy offset | Snapshot field | V4 query use |
|---|---:|---|---|
| `U16[FFFF85D8]` | +0x14 | `U16[FFFF85B0]` | `U8[FFFF85B0]` is the high byte; `U8[FFFF85B1]` is the low byte. Both enter the `FFFF11B8` min/max limiting formula. |
| `U16[FFFF85DA]` | +0x16 | `U16[FFFF85B2]` | `U8[FFFF85B3]` is the low byte used by the `FFFF11BC` max formula. |

This corrects the V4 residual wording: the D9 and DB bytes do not need separate byte-store writers once the two enclosing UWORD fields are resolved.

## 2. Writer paths for U16[FFFF85D8] — sub_3BC68

### Callsite and base

The bounded parent sequence at `0x3C45E`–`0x3C476` calls:

1. `sub_3BA88` at `0x3C460`;
2. `sub_3C2FA` at `0x3C464`;
3. **`sub_3BC68` at `0x3C468`;**
4. `sub_3BFC8` at `0x3C46C`;
5. `sub_3C344` at `0x3C470`.

Inside `sub_3BC68`, PC `0x3BC7C` loads `R11=FFFF85C4`. The two confirmed stores use `@(0x14,R11)`, effective address `FFFF85D8`, width UWORD:

- `0x3BD12: mov.w R0,@(0x14,R11)`;
- `0x3BFA6: mov.w R0,@(0x14,R11)`.

### First conditional value path

At `0x3BCEE`, the routine reads `U8[FFFF99F1]`, masks bit6, then executes `tst` / `bt loc_3BD16`:

- `bt` is taken when bit6 is **clear**, skipping the first D8 calculation.
- When `FFFF99F1.bit6` is **set**, the path reads `U8[FFFF1C71]` at `0x3BCF6`, zero-extends it, shifts left six in staged SH-2 steps, compares against `0xFFFF`, and stores the bounded UWORD at `0x3BD12`.

The exact arithmetic on this path is:

```text
U16[FFFF85D8] = min(U8[FFFF1C71] << 6, 0xFFFF)
```

Since the source is a UBYTE, the pre-cap product is at most 16,320. The comparison/cap is nevertheless retained as part of the actual instruction path.

### Alternate calculated path

The same `sub_3BC68` contains a second store at `0x3BFA6`. It is reached through a conditional branch tree beginning with `U8[FFFF861E].bit5` and, on the other route, checks involving `U8[FFFF8626].bit2`, `U8[FFFF1E59].bit4`, ROM `0x8CD3.bit7`, `U8[FFFF11D6]` (base `FFFF1054+0x1E2`), and `U8[FFFF1E58+4]`.

Resolved subpaths include:

- If `FFFF861E.bit5` is set, the calculation forms `min(U8[FFFF1C71], U8[ROM 0x899D]) << 6` before the common store at `0x3BFA6`.
- Other branches use the raw input `U8[FFFF1C71]`, `U16[FFFF859A+2]`, ROM byte `0x83FE`, and lookup objects `0xED8C`, `0xEE08`, and `0xEE28` through `sub_22E10`. The target's ROM `0x8CD3.bit7` is set (`ROM[0x8CD3]=0x80)), selecting the set-bit side of that gate.

The complete combined alternate expression is intentionally **not** collapsed into a single calibration formula in this addendum: several conditionally selected/interpolated paths feed the common UWORD store. The store width, effective address, call context, listed source operands, and branch boundaries are confirmed. A single engineering interpretation is not.

## 3. Writer of U16[FFFF85DA] — caller delay slot at 0x3477A

The source word `U16[FFFF85DA]` is written by the SH-2 delay-slot instruction at `0x3477A`, not by a store inside the called helper:

- `loc_3470C` establishes `GBR=FFFF8594` at `0x34716`–`0x34718`.
- `0x3471A` reads `U16[FFFF8596]`.
- The `extu.w`, `shlr2`, and `shlr` sequence at `0x3471E`–`0x34726` forms `R13=U16[FFFF8596] >> 3`.
- `0x34776` copies `R13` to `R0`.
- `0x34778` issues `bsr sub_34680`.
- The BSR delay slot at `0x3477A` executes before control enters `sub_34680`: `mov.w R0,@(0x46,GBR)`. Since `GBR=FFFF8594`, its effective destination is `FFFF85DA`.

Therefore:

```text
U16[FFFF85DA] = U16[FFFF8596] >> 3
U8[FFFF85DB]   = low_byte(U16[FFFF8596] >> 3)
```

The call to `sub_34680` at `0x34778` is adjacent control flow, but it does not produce the value consumed by the delay-slot store: the delay-slot instruction executes before the callee body. This distinction matters when assigning the writer.

## 4. Consequence for the V4 query formula

With the word groupings corrected, the V4 query formulas can be restated at the source-field level:

- `U8[FFFF85B0]` = high byte of the copied `U16[FFFF85D8]`;
- `U8[FFFF85B1]` = low byte of the copied `U16[FFFF85D8]`;
- `U8[FFFF85B3]` = low byte of the copied `U16[FFFF85DA]`, where `U16[FFFF85DA]=U16[FFFF8596]>>3).

Thus V4's `U8[FFFF11B8]` min/max formula consumes both bytes of the copied D8 UWORD, while `U8[FFFF11BC]` takes the maximum of the copied `FFFF858A` byte and the low byte of the copied DA UWORD.

## 5. Explicit limits

- The D8 word has two confirmed stores in `sub_3BC68`; the alternate `0x3BFA6` branch family is not reduced to one formula here.
- `U8[FFFF1C71]` has no A2L symbol match in the inspected `64811000p2_m.a2l` file and no physical/sensor identity is assigned from its address or use.
- `FFFF99F1.bit6` is a different selector from V4's `FFFF99F0.bit6`; do not merge their semantics.
- The listing scan of explicit `FFFF85C4` base loads and constant-displacement stores found the D8 word stores at `+0x14`; it did not identify separate byte writes at `+0x15` or `+0x17`. This is a bounded instruction-pattern result, not global exclusion of indirect/copy/alias writers.
- No engineering units, sensor names, runtime cadence, runtime execution, or global writer exclusion are claimed.
- No ROM/LST/A2L/XML, calibration baseline, scanner, tools, Findings, or Population-B denominator was changed.
