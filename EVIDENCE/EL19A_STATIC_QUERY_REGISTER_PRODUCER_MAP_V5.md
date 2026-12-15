# EL19A Static Query-Register Producer Map — V5 Addendum (`FFFF858A` / `FFFF8558`)

**Disposition:** RECORD_ONLY; additive static SH-2 source-producer resolution for two upstream fields used by the V4 query producer. No live logging, ROM, LST, A2L, XML, calibration, scanner, or tooling changes.  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058, big-endian, 1 MiB.  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.  
**Parent evidence:** `EL19A_STATIC_QUERY_REGISTER_PRODUCER_MAP_V3.md`, `EL19A_STATIC_QUERY_REGISTER_PRODUCER_MAP_V4.md`, and the pinned LST/A2L identified above.

## 1. Finding

Two V4 upstream source-bank fields now have bounded writer paths:

1. `U8[FFFF858A]` is written at PC `0x35A2C` by `sub_35A02`. Its value is the U8-saturated arithmetic result `min(U16[FFFF17BA] >> 2, 0xFF)`. The value is then copied to `U8[FFFF852A]` by the periodic 96-byte `FFFF8534 -> FFFF84D4` snapshot (`+0x56`).
2. `U16[FFFF8558]` is written at PC `0x396C0` by `sub_3968C`. Under `FFFF99E9.bit3 == 0`, it chooses either the existing `U16[FFFF85DA]` field or the `sub_21AC0` result formed from `U16[FFFF1C30]` and divisor `0xA2C2`, depending on `FFFF1E64.bit0`. When `FFFF99E9.bit3 == 1`, it writes zero. The value is then copied to `U16[FFFF84F8]` by the same 96-byte snapshot (`+0x24`).

These results resolve two additional upstream producer boundaries for the V4 query inputs. They do not resolve the writers of `FFFF85D8`, `FFFF85D9`, or `FFFF85DB`, do not prove runtime execution, and do not assign engineering units to `FFFF858A`, `FFFF8558`, or the downstream query bytes.

## 2. Writer of `U8[FFFF858A]` — `sub_35A02`

### Call and base setup

- The routine sequence at `loc_359F4` calls `sub_35A02` at `0x359F6`, then calls `sub_35A32` at `0x359FA`.
- `sub_35A02` saves GBR and establishes `GBR=FFFF1860` at `0x35A04`–`0x35A06`.
- It loads base `FFFF1798` at `0x35A08`, sets `R0=0x22`, and reads a UWORD at `0x35A0E`: effective address `FFFF1798 + 0x22 = FFFF17BA`.

### Arithmetic and store

- `0x35A16` zero-extends the loaded word into `R2`.
- `0x35A1A` shifts `R2` right by two.
- `0x35A20`/`0x35A22` compare against `0xFF`; values above `0xFF` are replaced with `0xFF` at `0x35A24`.
- `0x35A26` copies the final byte-domain value into `R6`.
- `0x35A28` loads `R2=FFFF8534`; `0x35A2A` sets offset `0x56`; `0x35A2C` writes `R6` as a byte to `[R2+0x56]`, i.e. `U8[FFFF858A]`.

Thus the exact target arithmetic is:

`U8[FFFF858A] = min(U16[FFFF17BA] >> 2, 0xFF)`.

The A2L lists `FFFF17BA` as `vSTBICN`, description “Stability rotation load compensation rate”, with UBYTE storage and conversion `COMP_0181`. The target routine reads a **UWORD** at that same start address, not a UBYTE. This A2L/code width discrepancy is material: do not apply the single-byte A2L conversion to the two-byte target operand, and do not assign a physical unit to `FFFF858A` from the name alone.

## 3. Writer of `U16[FFFF8558]` — `sub_3968C`

### Callsite and destination

- The callsite is `0x39B4A` inside `loc_39B48`; this routine calls `sub_3968C` before its subsequent `sub_396CC`, `sub_397EC`, `sub_3978C`, `sub_3975E`, `sub_3985E`, `sub_398AA`, `sub_3993C`, and `sub_39962` calls.
- `sub_3968C` establishes `GBR=FFFF8534` at `0x39690`–`0x39692`.
- The final store at `0x396C0` is `mov.w r0,@(0x24,gbr)`, effective address `FFFF8534 + 0x24 = FFFF8558`, width UWORD.

### Gate and two source branches

- `0x39696` reads `U8[FFFF99E9]`; `0x3969A` tests bit `0x08`; `0x3969C` branches with `bf` to `loc_396BE` when the bit is **set**. SH-2 `tst`/`bf` polarity therefore makes the set-bit branch the zero-output path: `0x396BE` sets `R0=0`, then the common store writes `U16[FFFF8558]=0`.
- When `FFFF99E9.bit3` is **clear**, execution checks `U8[FFFF1E64+1].bit0` at `0x3969E`–`0x396A4`.
- If that bit is **set**, `bt loc_396AC` is not taken. The target reads `U16[FFFF85DA]` at `0x396A6` and branches to the common store. This is a full-word pass-through from the existing 85DA field.
- If that bit is **clear**, the path at `0x396AC` loads base `FFFF1990`, reads UWORD offset `0x2A0` at `0x396B2` (effective address `FFFF1C30`), loads divisor `0x0000A2C2` into `R1` at `0x396B0`, and calls `sub_21AC0` at `0x396B6`. The delay-slot instruction `0x396B8` zero-extends the UWORD numerator (`R2`) into `R0` before entering the helper. The returned helper result is placed in `R0` and goes to the common store.

The target-level formula, preserving the helper rather than assuming a physical conversion, is:

```text
if U8[FFFF99E9].bit3 == 1:
    U16[FFFF8558] = 0
else if U8[FFFF1E64+1].bit0 == 1:
    U16[FFFF8558] = U16[FFFF85DA]
else:
    U16[FFFF8558] = sub_21AC0(U16[FFFF1C30], 0xA2C2)
```

The A2L names `FFFF1C30` as `vAISCMX_S`, “ISC opening area upper limit value” (UWORD, `COMP_0042`). That name is retained as input metadata only; this static path does not prove a physical unit for the output `FFFF8558` or for the later `FFFF11B8` query coordinate. The 85DA input also remains a target-state field, not a physical quantity.

## 4. Downstream mirror relationships

The previously established 96-byte snapshot in `sub_20DCE` copies source base `FFFF8534` to destination base `FFFF84D4`:

- source `FFFF858A` (`+0x56`) -> destination `FFFF852A` (`+0x56`), consumed at `0x451FE` in the V4 producer for `FFFF11BC`;
- source `FFFF8558` (`+0x24`) -> destination `FFFF84F8` (`+0x24`), consumed at `0x4518A` in the SET branch of the V4 producer for `FFFF11B8`.

Therefore these V5 writers narrow two inputs of the V4 formulas, but the V4 formulas and all explicit residual source boundaries remain in force.

## 5. Disposition and limits

- **Resolved:** `U8[FFFF858A]` writer `0x35A2C` and bounded value formula from U16[FFFF17BA].
- **Resolved:** `U16[FFFF8558]` writer `0x396C0`, including both conditional source branches and the zero branch.
- **Resolved:** callsites within `loc_359F4` and `loc_39B48` reaching the relevant writers.
- **Retained:** source-bank field `FFFF85DA` comes from the `sub_3470C`/`sub_34680` path; it is not relabeled as an engineering quantity.
- **Unresolved:** writers and meaning of `FFFF85D8`, `FFFF85D9`, `FFFF85DB`; broader alternate-writer exclusion for `FFFF858A`/`FFFF8558`; execution cadence and runtime feasibility; physical units of the derived query values.
- **A2L/code width discrepancy:** `FFFF17BA` is an A2L UBYTE measurement `vSTBICN`, but the target reader at `0x35A0E` performs a UWORD read. The A2L scale is not promoted onto that UWORD operation.
- No live logging is required for these instruction-level facts. No ROM/LST/A2L/XML, calibration baseline, scanner, tools, Findings, or Population-B denominator was changed.