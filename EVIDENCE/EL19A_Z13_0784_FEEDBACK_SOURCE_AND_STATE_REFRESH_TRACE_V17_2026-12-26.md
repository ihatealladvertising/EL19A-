# EL19A Z13 0x784 feedback source and state-refresh trace — V17

Date: 2026-12-26  
Disposition: RECORD_ONLY / bounded target-LST source, selector and feedback-chain trace. No ROM, LST, calibration definitions, XML/XDF, A2L, scalings, scanner/tool source, zone boundaries or work-order lifecycle changed.

**Target:** Nissan VERSA `f501.bin`, 1 MiB, FID `8CMCKRN5`, SH7058 / SH705822N.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Pinned listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Result

The target word `U16[FFFF28D4]` (`FFFF2150+0x784`) is a **conditional state refresh/hold field** inside `sub_5FA70`, not a directly acquired sensor sample. The routine chooses between a newly calculated word at `FFFF8F2E` and a retained word at `FFFF8E22`, then commits the selected value back to the retained word for the next pass.

The selector is exact:

```
if (U8[FFFF8E8C] != 0 && U32[FFFF9234] == 0):
    U16[FFFF28D4] = U16[FFFF8F2E]
else:
    U16[FFFF28D4] = U16[FFFF8E22]
```

At the end of the same routine:
- selected `U16[FFFF28D4]` is copied to `U16[FFFF8E22]`;
- a current-pass result/status byte is stored into `FFFF8E8C`, becoming part of the next invocation's selector state;
- `FFFF8E28` is refreshed from `U16[FFFF9072] << 1`.

The fresh-candidate path has a concrete prior-state lineage:
```
sub_22F80 return (r0) -> U16[FFFF9072]
U16[FFFF9072] << 1 -> U16[FFFF8E28]        [end of pass]
next sub_5FA70 pass:
U16[FFFF8E28] -> arithmetic / sub_21CD4 / sub_21BE4
                -> U16[FFFF8F2E]
selector: FFFF8F2E or retained FFFF8E22
                -> U16[FFFF28D4]
                -> U16[FFFF8E22]            [end of pass]
```

This is a feedback/state-update loop. It does **not** establish what physical quantity the UWORD represents, its engineering units, or a physical sensor. Those remain OPEN.

## 2. Exact selector and destination instructions

`sub_5FA70` selects `GBR=FFFF8E54` at `0x5FA84–0x5FA86`. Therefore the relevant effective addresses are:
- `GBR+0x38 = FFFF8E8C`
- `GBR+0xDA = FFFF8F2E`
- `GBR+0x3E0 = FFFF9234`
- `GBR+0xE4 = FFFF8F38` and `GBR+0xE8 = FFFF8F3C` (separate copied record fields; do not conflate them with the +0xDA source).

At `0x62554–0x62568`:
- `0x62554`: read `U8[FFFF8E8C]`.
- `0x62556`: test zero; zero branches to the retained-source path at `0x6259C`.
- `0x6255A`: read `U32[FFFF9234]`.
- `0x6255C`: test zero; nonzero branches to the retained-source path.
- If `FFFF8E8C != 0` and `FFFF9234 == 0`, `0x62560` reads `U16[FFFF8F2E]`, and `0x62568` stores that word at `FFFF2150+0x784 = FFFF28D4`.

Retained-source path at `0x6259C–0x625A4`:
- `0x6259C`: load address `FFFF8E22`.
- `0x625A0`: read `U16[FFFF8E22]`.
- `0x625A4`: store the word at `FFFF2150+0x784 = FFFF28D4`.

Thus both paths write the same UWORD field. The new candidate is selected only when the first status byte is nonzero and the second U32 selector is zero.

## 3. Fresh-candidate producer: `FFFF8E28 -> FFFF8F2E`

The fresh candidate is written at `0x6119E` as `U16[GBR+0xDA] = r0`. The value is calculated in the immediately preceding block `0x61124–0x6119C`:

- `0x61124` loads `U16[FFFF8E28]).
- The word is zero-extended and divided/scaled through shifts; its transformed forms are compared with a ROM byte and used in bounded arithmetic.
- One guarded path calls `sub_21CD4`; a later path calls `sub_21BE4`.
- If the intermediate exceeds `0x7F`, the word `0xFE00` (ROM literal `word_6123A`) is selected.
- Other invalid/underflow paths use the `0xFFFF` sentinel. The valid arithmetic branch stores a computed UWORD.
- `0x6119E` stores the selected result to `FFFF8F2E).

The physical interpretation of this derived word is unassigned. The function does not read a named raw ADC input directly at this point; it consumes prior-pass state plus helper results.

## 4. Prior-pass source: `sub_22F80 -> FFFF9072 -> FFFF8E28`

At `0x623A2–0x623B0`, the caller prepares:
- `r4 = 0x1061C`
- `r5 = 0xF982`
- `r2 = sub_22F80`
- `r12 = FFFF34B3`
- `r6` carries an earlier bounded calculation, with a sentinel path selected if `U16[FFFF9076]` is zero.

After `sub_22F80) returns at `0x623AA`, the UWORD result in `r0` is stored at `U16[FFFF9072]` at `0x623B0`.

At the end of the larger routine:
- `0x64400` loads `U16[FFFF9072]`.
- `0x6440E` zero-extends it.
- `0x64412` shifts it left one.
- `0x6441A` stores the doubled value at `U16[FFFF8E28]`.

This proves the prior-pass state handoff into the next invocation's fresh-candidate calculation. It does not name the underlying physical quantity represented by `sub_22F80` or by the scaled state.

## 5. Selector-state producers / lifecycle

### `FFFF9234` — clear polarity selects the fresh path

`FFFF9234 = U32[GBR+0x3E0]` is written at `0x61E42` from the local `r5) qualification result. The code initializes the local result to 1 and clears it only if the preceding predicate chain passes. The chain checks several state values, including:
- `GBR+0x3DC`, `+0x3F0`, `+0x3FC`, `+0x3EC`, `+0x3E4);
- `U8[GBR+0x36]);
- `GBR+0x338)-related status and other guard bytes;
- `U8[0x86D9]).

A failed prerequisite leaves the stored value nonzero and forces the retained-source branch. A successful prerequisite bundle permits zero, which is necessary—but not sufficient by itself—for the fresh-source branch because `FFFF8E8C) must also be nonzero.

### `FFFF8E8C` — prior-pass selector byte

At `0x6441C`, the routine writes `r6) into `U8[GBR+0x38] = FFFF8E8C`. The next call tests this byte at `0x62554). This confirms a persistent state byte feeding the next pass. Its semantic name and the complete producer lineage of `r6) remain open.

### `FFFF8E22` — retained UWORD

At `0x64430), the selected UWORD is read from `U16[FFFF2150+0x784]`; at `0x64434), it is written to `U16[FFFF8E22]`. That makes `FFFF8E22) the retained copy used when the next pass does not qualify for refresh. This is distinct from the actual function `sub_644B2), which begins at `0x644B2); the transfer belongs to the preceding routine ending at `0x644AE).

## 6. Bounded consumer census of `FFFF28D4`

The relevant accesses inside the Z13 routine are:

| PC | Operation | Immediate consequence |
|---|---|---|
| `0x62568` | U16 write | Select fresh candidate into `FFFF28D4` |
| `0x625A4` | U16 write | Select retained `FFFF8E22` into `FFFF28D4` |
| `0x6276A` | U16 read | Scaled/lookup arithmetic using `U8[0x8ADD]`; result passes through `sub_21AC0` and is bounded into GBR+0xC0 = `FFFF8F14` |
| `0x63792` | U16 read | Shifted and compared with ROM byte `0x87C3` and status/mode gates; feeds internal qualification state |
| `0x63AD8` | U16 read | Shift-right-six comparison against `U8[0x854B]`, with further `GBR+0x3E0` / `FFFF9153` gates; feeds internal status/counter state |
| `0x63F38` | U16 read | Query to table `0x0F8BE` / axis `0x0F9C2` through `sub_22F54` |
| `0x64430` | U16 read | Same-pass copyback source for `FFFF8E22` |

At the `0x63F3E` lookup:
- Query word: `U16[FFFF28D4]).
- The result is stored at PC `0x63F4C) to `U16[FFFF1054+0x11C]).
- Effective result address: `FFFF1170` (correct arithmetic: `0xFFFF1054 + 0x11C = 0xFFFF1170`).

A prior V16 statement incorrectly called this destination `FFFF1168`; V16 was corrected in place during this checkpoint.

The 8-point `0x0EEDE/0x0E04A` lookup and staging at `FFFF2150+0x798) remain the separate later transform documented in the V14 pathway review. The two lookup branches share the selected `+0x784) source, but their outputs are distinct and must not be merged.

## 7. DTC / sensor / actuator convergence

- No exact operand-level edge from `FFFF28D4), `FFFF8F2E), `FFFF8E28), `FFFF8E22), `FFFF8E8C) or `FFFF9234) to a 198-slot DTC status-array write was established in this pass.
- The V16 Z17 child flags `FFFF2684.bit3` and `FFFF2682.bit0` remain internal monitor/status fields; no direct consumer join to a known DTC slot writer or descriptor entry was established.
- No direct write from this Z13 state loop to a peripheral actuator register was established. Lookup outputs and derived state fields are intermediate software values, not actuator commands.
- Neighboring `FFFF84xx/85xx` fields used elsewhere in Z13 are not relabelled as the source of `FFFF28D4) by address proximity.

These are bounded findings from the cited instruction windows and existing endpoint evidence, not a global proof that no computed or copied route exists.

## 8. Corrections, confidence and next discriminator

- **HIGH:** exact selector polarity, both `FFFF28D4` source branches, U16 copyback to `FFFF8E22`, `FFFF9072 -> FFFF8E28` handoff, and the table-result store address `FFFF1170`.
- **MEDIUM:** `FFFF8F2E` is the calculated refresh candidate produced from `FFFF8E28` through arithmetic and helper calls; the internal feedback relationship is proven but helper semantic meaning is not.
- **OPEN:** physical quantity, engineering units, connector/sensor source, semantic identity of the status gates and any ultimate external/actuator consequence.
- Next useful step, if reopened, is to inspect the exact entry and contracts of `sub_22F80` and its helper inputs, then check whether `FFFF1170` or `FFFF8F14` has a proven first consumer in an already indexed output/DTC path. Do not broaden to unrelated Z13 lookups.

**Disposition:** RECORD_ONLY. No ROM, LST, calibration, XML/XDF, A2L, scalings, tooling, zone boundaries or work-order lifecycle changed.
