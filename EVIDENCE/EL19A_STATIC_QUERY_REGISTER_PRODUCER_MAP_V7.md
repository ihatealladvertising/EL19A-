# EL19A Static Query-Register Producer Map — V7 Addendum (alternate U16[FFFF85D8] writer)

**Disposition:** RECORD_ONLY; additive static SH-2 control-flow and writer-path resolution. No live logging, ROM/LST/A2L/XML, calibration, scanner, tooling, or Findings changes.  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058, big-endian, 1 MiB.  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.  
**Parent evidence:** `EL19A_STATIC_QUERY_REGISTER_PRODUCER_MAP_V1.md`–`V6.md`, especially V3 (FFFF85D1/FFFF85A9), V4 (FFFF11B8/FFFF11BC), V5 (FFFF858A/FFFF8558), and V6 (UWORD FFFF85D8 / FFFF85DA).

## 1. Result

The apparent residual `U16[FFFF85D8]` writer is now split into its actual two-store control-flow:

1. **Initial conditional write at PC `0x3BD12`:** when `FFFF99F1.bit6` is set, the target writes `min(U8[FFFF1C71] << 6, 0xFFFF)` to `U16[FFFF85D8]`. When the bit is clear, this first write is skipped.
2. **Later conditional overwrite at PC `0x3BFA6`:** a separate state/ROM-gated path can overwrite the same UWORD with a lookup-derived fixed-point result. A special branch writes zero because target `ROM[0x899D]=0). Other state combinations bypass the second store, preserving whatever value was already in the field.

For the EL19A target, `ROM[0x8CD3]=0x80`; the `bt` at `0x3BD66` is therefore **not taken**, selecting the set-bit lookup-derived branch beginning at `0x3BD68`. The alternative `loc_3BE10` path is selected only when ROM bit7 is clear and is not the path chosen by this target image.

The second store's complete arithmetic is intentionally left as a staged lookup/calculation chain. The inputs and lookup objects are enumerated below; no common physical unit or single sensor interpretation is assigned.

## 2. Common entry and preservation of the prior word

`sub_3BC68` is entered by the direct call at `0x3C468` in the parent sequence at `loc_3C45E`:

- `0x3BC76` / `0x3BC78`: establish `GBR=FFFF1C6C`.
- `0x3BC7C`: load `R11=FFFF85C4`.
- `0x3BC7E`: load `R12=FFFF1990`.
- `0x3BC80`: read the existing `U16[FFFF85D8]` from `R11+0x14`; the value is retained in working registers and staged at `FFFF1B98` (`R12+0x208`) at `0x3BC8A`.

The existing word is therefore part of the routine's working state before either of the new D8 writes. A control path that bypasses both stores does not establish a new value for the field in this invocation.

## 3. First D8 write — `0x3BD12`

The first gate is:

- `0x3BCEE`: read `U8[FFFF99F1]`.
- `0x3BCF2`: `tst #0x40,r0`.
- `0x3BCF4`: `bt loc_3BD16`.

On SH-2, `tst #imm,r0` sets T when the masked bits are clear and `bt` branches when T=1. Thus **bit6 clear skips the calculation; bit6 set falls through to the store path**.

The calculation reads `U8[FFFF1C71]` via `GBR+5`, zero-extends it, shifts left six, performs the UWORD bounds check, and writes at `0x3BD12`:

```text
U16[FFFF85D8] = min(U8[FFFF1C71] * 64, 0xFFFF)
```

Since the source is a UBYTE, this branch's raw product is at most 16,320; the explicit cap is retained as part of the target instruction sequence. It is not an engineering-unit conversion.

## 4. Later D8 overwrite / bypass logic

### 4.1 Special zero overwrite

At `0x3BD16`–`0x3BD1E`, the code reads `U8[FFFF861E]` and tests bit5:

- `bt loc_3BD3E` branches when bit5 is clear.
- When bit5 is set, execution falls through to the special branch using `ROM[0x899D]` and `U8[FFFF1C71]`.
- The ROM byte is `0x00` in this target. The selected bounded minimum is therefore zero, and the branch reaches the common UWORD store at `0x3BFA6`.

This path can overwrite a value written at `0x3BD12` with zero.

### 4.2 State-gated lookup overwrite

When `FFFF861E.bit5` is clear, the code reaches `loc_3BD3E` and checks two further state bits:

- `FFFF8626.bit2` set branches to `loc_3BD5C`.
- Otherwise, `FFFF1E59.bit4` set also branches to `loc_3BD5C`.
- When both are clear, control branches to `loc_3BFA8` and **skips the second D8 store**.

At `loc_3BD5C`, the ROM gate is:

```text
ROM[0x8CD3] = 0x80
0x3BD62: tst #0x80,r0
0x3BD66: bt loc_3BE10
```

Because bit7 is set in EL19A, `bt` is not taken. The target follows the active `0x3BD68` branch family. This family uses conditional inputs including:

- `U8[FFFF1236]` (loaded as `FFFF1054 + 0x1E2`);
- `U8[FFFF1E58]` and the related `FFFF1E54` state bytes;
- `U8[FFFF1C71]`;
- `U16[FFFF859A]` (loaded from `FFFF8598 + 2`);
- `U8[ROM 0x83FE]` (target byte `0xC9`);
- `U8[FFFF8399].bit3`;
- `U16[FFFF856A]` or `U8[FFFF8490]`, selected by the `FFFF8399.bit3` branch;
- lookup objects `0xED8C`, `0xEE08`, and `0xEE28`, using `sub_22E10`;
- `sub_21BE4` and `sub_21AC0` fixed-point helper paths.

The branch sequence stages intermediate values in the `FFFF1990`-based local workspace, including `FFFF1B9A` and `FFFF1B9C`. At `0x3BF90`–`0x3BFA6`, the code combines the selected UBYTE `U8[FFFF1C71]` shifted left eight with the computed UWORD intermediate, shifts the combined value right two, applies the UWORD cap, and stores the result to `U16[FFFF85D8]`.

The alternate ROM-bit-clear path begins at `loc_3BE10`; it is not selected by `ROM[0x8CD3]=0x80` in EL19A. Its existence is preserved as a cross-variant branch, not imported as target behavior.

## 5. Relationship to the other 85xx words and V4 query bytes

These are distinct transformations from the shared source/state area; they must not be conflated:

| Field | Target-side producer | Snapshot/copy alias | What is established |
|---|---|---|---|
| `U16[FFFF8596]` | `sub_34476`; `FFFF99E9.bit3` set writes zero, clear invokes `sub_21BE4(U32[FFFF85E4],0x02DC6C00)` and caps to U16 | source is consumed by separate shift paths | Raw computed word; no time/RPM unit assigned |
| `U8[FFFF85D1]` | `sub_346E0` / callback path: `min(U16[FFFF85CE] >> 4,0xFF)`; `FFFF85CE = U16[FFFF8596] >> 3` | 40-byte copy `FFFF85C4 -> FFFF859C`, offset +0x0D, yields `U8[FFFF85A9]` | Separate shift-seven byte path |
| `U16[FFFF85D6]` | `sub_344A4` RTS delay-slot writer: `U16[FFFF8596] >> 6` | 40-byte copy offset +0x12 yields `U16[FFFF85AE]` | Separate shift-six word path |
| `U16[FFFF85DA]` | `loc_3470C`, BSR delay-slot store at `0x3477A`: `U16[FFFF8596] >> 3` | 40-byte copy offset +0x16 yields `U16[FFFF85B2]` | Shift-three word path |
| `U16[FFFF85D8]` | `sub_3BC68`, two conditional stores at `0x3BD12` and `0x3BFA6` | 40-byte copy offset +0x14 yields `U16[FFFF85B0]` | Independent lookup/state-derived word path |

The 40-byte copy places `U16[FFFF85D8]` at `U16[FFFF85B0]` and `U16[FFFF85DA]` at `U16[FFFF85B2]`. Therefore V4's `U8[FFFF85B0]` and `U8[FFFF85B1]` are the high and low bytes of the D8 word, while `U8[FFFF85B3]` is the low byte of the DA word. These are byte views of UWORD fields, not evidence for separate byte writers.

## 6. Bounded writer search and ROM/RAM address distinction

A bounded scan of the pinned listing for explicit literal establishment of the `FFFF8594`, `FFFF85C4`, and `FFFF8534` bases and fixed-displacement SH-2 stores to the D8/DA neighborhood found these three relevant stores:

- `0x3477A` — UWORD store to `FFFF85DA`;
- `0x3BD12` — UWORD store to `FFFF85D8`;
- `0x3BFA6` — UWORD store to `FFFF85D8`.

No separate fixed-displacement byte store to RAM `FFFF85D9` or `FFFF85DB` was found in that bounded pattern scan. This is **not** global exclusion of computed-pointer aliases, indirect stores, DMA/block-copy writers, or unresolved dispatch paths.

Also keep address spaces distinct: listing labels such as ROM `byte_85D8` / `byte_85DB` refer to low-ROM calibration bytes. They are not the SH RAM cells `FFFF85D8` / `FFFF85DB`.

## 7. A2L context retained without semantic promotion

The inspected `64811000p2_m.a2l` describes:

- `FFFF14E0`: `vKMRCNT4`, “A low rotation stage counter”, UWORD;
- `FFFF1860`: `vTE2INV_1`, description “tmp”, ULONG, even though specific target consumers access a UWORD at that address;
- `FFFF1054`: `vVTFBONEf`, “F/B control permission judgement flag”; the same base is also described through bit/flag measurements.

These names are retained as source metadata only. In particular, the `FFFF1054` base is a heterogeneous shared data region, not a uniformly typed array; access to `FFFF1054+0x1E2` does not inherit the base's engineering label. No physical unit, RPM, time, or sensor identity is assigned to `FFFF8596`, `FFFF85D8`, `FFFF85DA`, or the downstream query bytes.

## 8. Disposition and residuals

- **Resolved:** both distinct UWORD writer PCs for `FFFF85D8`, their primary/alternate branch structure, the target-specific `ROM[0x8CD3]` gate direction, and the `ROM[0x899D]` zero overwrite.
- **Resolved:** `U16[FFFF85DA]` is a BSR delay-slot store from the shift-three value of `U16[FFFF8596]`.
- **Resolved:** the V4 query-byte views are high/low byte members of these copied UWORD fields.
- **Bounded negative only:** no extra D8/DA/D9/DB fixed-displacement stores found in the explicit literal-base sweep; no complete indirect-alias, DMA, or computed-pointer writer exclusion.
- **Still open:** full writer exclusion for D8/DA; semantic interpretation of the state bits and all lookup-derived intermediate values; physical units and runtime cadence; remaining Population-A sink/input completeness.
- **No calibration promotion:** no XML or reader-source JSON change is made. WO90258 remains IN_PROGRESS because Population A remains partial.

