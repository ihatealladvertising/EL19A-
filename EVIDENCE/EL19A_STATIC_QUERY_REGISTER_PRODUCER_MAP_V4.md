# EL19A Static Query-Register Producer Map — V4 Addendum (`FFFF11B8` / `FFFF11BC`)

**Disposition:** RECORD_ONLY; additive static SH-2 producer/query resolution for the V21 `0x0E700` and `0x0E708` reader paths. No live logging, ROM, LST, A2L, XML, calibration, scanner, or tooling changes.  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058, big-endian, 1 MiB.  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.  
**Parent evidence:** `EL19A_WO90258_V21_SWEEP_QUERY_REGISTER_RESOLUTION_V1.md`, `EL19A_STATIC_QUERY_REGISTER_PRODUCER_MAP_V1.md`–`V3.md`, `EL19A_WO90258_V20_DIRECT_READER_RECLASSIFICATION_V1.md`.

## 1. Finding

The query bytes for the V21 lookups at `0x0E700` and `0x0E708` are written in `sub_45160`; their complete immediate producer arithmetic is now resolved in the pinned EL19A listing.

```text
sub_467CE
  0x4686C: call sub_45160

sub_45160
  U8[FFFF99F0].bit6 selects one of two base-coordinate paths
    bit6 CLEAR: R4 := U8[FFFF85A4]
    bit6 SET:   R4 := min(U16[FFFF84F8] >> 2, 0xFF)
  R4 := min(R4, U8[FFFF85B0])
  U8[FFFF11B8] := max(R4, U8[FFFF85B1])   ; store PC 0x451FA

  U8[FFFF11BC] := max(U8[FFFF852A], U8[FFFF85B3]) ; store PC 0x4521A (BT/S delay slot)

  0x452DA: query U8[FFFF11B8] -> sub_22DF8, ROM table 0x0E700
  0x452EE: query U8[FFFF11BC] -> sub_22DF8, ROM table 0x0E708
```

This closes the previously unresolved immediate writer path for these two query registers. It does **not** assign engineering units to either query byte, prove runtime execution, or resolve every upstream source writer for the input fields.

## 2. Callsite and local control flow

`sub_467CE` calls `sub_45114` at `0x46866`, then calls `sub_45160` at `0x4686C` (the pointer is loaded from ROM literal `0x46904`, which contains `0x00045160`). The delay slot at `0x4686E` is `nop`. This is the callsite observed in the target listing for the query producer.

At `0x45170`–`0x45178`, `sub_45160` reads `U8[FFFF99F0]`, masks bit `0x40`, executes `tst r0,r0`, then `bt/s loc_451C2`:

- SH-2 `tst` sets T=1 when the AND result is zero.
- `bt/s` at `0x45178` therefore selects `loc_451C2` when `FFFF99F0.bit6` is **CLEAR**.
- When bit6 is **SET**, execution falls through into the computed `U16[FFFF84F8]` path.

This branch polarity is explicit here to avoid inverting the two coordinate paths.

## 3. Producer for `U8[FFFF11B8]`

### 3.1 Base-coordinate branch

**Bit6 CLEAR path (`loc_451C2`):**

- `0x451CA` loads base `FFFF859C`.
- `0x451D2` reads byte offset `+8`, effective address `FFFF85A4`.
- `0x451D6` copies this byte into `R4`.

Thus, for this branch:

`R4_base = U8[FFFF85A4]`.

**Bit6 SET path (fall-through from `0x45178`):**

- `0x45184` loads base `FFFF84D4`.
- `0x4518A` reads word offset `+0x24`, effective address `FFFF84F8`.
- `0x45190` zero-extends the UWORD.
- `0x45198` moves the UWORD to `R2` in the branch delay slot; because the source is zero-extended, `cmp/pz` at `0x45194` makes `bt/s 0x4519C` take the no-add path.
- `0x4519C` and `0x451A0` arithmetic-shift right twice, forming `U16[FFFF84F8] >> 2`.
- `0x4519E` sets `R4=0xFFFFFFFF`, and `0x451A2` zero-extends it to `0xFF`.
- `0x451A4` compares the shifted value to `0xFF`. If it is greater, `bt 0x451D8` retains `R4=0xFF`; otherwise the later `0x451AC` delay-slot move stages the source and the two `shar` instructions at `0x451B0`/`0x451B4` leave `R4=U16[FFFF84F8] >> 2`.

Thus, for this branch:

`R4_base = min(U16[FFFF84F8] >> 2, 0xFF)`.

The caller's incoming `R4` is not an input to this formula: this branch initializes and overwrites `R4` before its comparison/clamp use.

### 3.2 Shared upper/lower limiting and store

Both branches join at `0x451D8`:

- `0x451D8` reads `U8[FFFF85B0]` (base `FFFF85AD` plus `3`).
- `0x451DE`/`0x451E0` compare it with `R4`; the conditional move at `0x451E2` limits `R4` to the smaller byte value.
- `0x451E4` reads `U8[FFFF85B1]` (base plus `4`).
- `0x451EA`/`0x451EC` compare it against the limited `R4`; `0x451EE` selects the larger value.
- `0x451F0` loads `R11=FFFF1054`; `0x451F2` sets offset `0x59`, and `0x451F8` shifts it left two (`0x164`).
- `0x451FA` stores `R5` as UBYTE to `[R11+0x164]`, i.e. `U8[FFFF11B8]`.

Final formula:

`U8[FFFF11B8] = max(min(R4_base, U8[FFFF85B0]), U8[FFFF85B1])`

where:

`R4_base = U8[FFFF85A4]` when `FFFF99F0.bit6` is clear; otherwise `R4_base = min(U16[FFFF84F8] >> 2, 0xFF)`.

This describes the exact operations even if the lower-bound byte exceeds the upper-bound byte; it does not silently assume a normalized calibration interval.

## 4. Producer for `U8[FFFF11BC]`

The second query byte is calculated immediately after the `0x11B8` store:

- `0x451FC` loads base `FFFF84D4`.
- `0x451FE` reads byte offset `0x56`, effective address `FFFF852A`.
- `0x45200` reads byte offset `+6` from `FFFF85AD`, effective address `FFFF85B3`.
- `0x45206` performs `cmp/ge r6,r7`; `0x45208` branches when the first read is already greater-or-equal. Otherwise `0x4520A`/`0x4520C` replaces it with `U8[FFFF85B3]`.
- `0x4520E` sets offset `0x5A`; `0x45216` scales it to `0x168`.
- `0x45218` is `bt/s loc_45298` and `0x4521A` is its delay-slot store. The byte store therefore executes on either branch outcome.

Final formula:

`U8[FFFF11BC] = max(U8[FFFF852A], U8[FFFF85B3])`.

The exact store PC is `0x4521A`, with effective destination `FFFF1054 + 0x168 = FFFF11BC`.

## 5. Query consumers: `0x0E700` and `0x0E708`

The query bytes are consumed later in the same `sub_45160` invocation:

- `0x452D2` sets `R0=0x59`; `0x452D4` shifts left two; `0x452D8` reads `[R11+0x164]` into `R5` (`U8[FFFF11B8]`). The following `jsr @R6` at `0x452DA` calls `sub_22DF8` with table base `ROM[0x0E700]` loaded at `0x452CE`.
- `0x452E6` sets `R0=0x5A`; `0x452E8` shifts left two; `0x452EC` reads `[R11+0x168]` into `R2` (`U8[FFFF11BC]`). The `jsr @R6` at `0x452EE` calls `sub_22DF8` with table base `ROM[0x0E708]` loaded at `0x452E2`; the delay slot `0x452F0` zero-extends the query byte into `R5` before entering the helper.

Both remain raw query coordinates for their respective eight-point ROM lookup objects. No physical unit or sensor name is inferred from the query arithmetic.

## 6. Upstream RAM provenance and explicit boundaries

The immediate consumers read snapshot/copy destinations. The following address relationships are proven by the target copy setup and bank offsets:

| Query input | Read by producer | Snapshot/source relation | Upstream source disposition |
|---|---|---|---|
| `FFFF85A4` | `0x451D2` | `sub_20DCE` 40-byte copy `FFFF85C4 -> FFFF859C`, offset `+8`: `FFFF85CC -> FFFF85A4` | Source `FFFF85CC` producer is separately recorded in WO90260; no unit is imported here. |
| `FFFF85B0` | `0x451D8` | Same 40-byte copy, offset `+0x14`: `FFFF85D8 -> FFFF85B0` | Producer of source field `FFFF85D8` is not resolved by this addendum. |
| `FFFF85B1` | `0x451E4` | Same 40-byte copy, offset `+0x15`: `FFFF85D9 -> FFFF85B1` | Producer of source field `FFFF85D9` is not resolved by this addendum. |
| `FFFF85B3` | `0x45200` | Same 40-byte copy, offset `+0x17`: `FFFF85DB -> FFFF85B3` | Producer of source field `FFFF85DB` is not resolved by this addendum. |
| `FFFF84F8` | `0x4518A` | `sub_20DCE` 96-byte copy `FFFF8534 -> FFFF84D4`, offset `+0x24`: `FFFF8558 -> FFFF84F8` | Producer of source field `FFFF8558` is not resolved by this addendum. |
| `FFFF852A` | `0x451FE` | Same 96-byte copy, offset `+0x56`: `FFFF858A -> FFFF852A` | Producer of source field `FFFF858A` is not resolved by this addendum. |
| `FFFF99F0.bit6` | `0x45170`–`0x45178` | Direct RAM state bit | State semantics and upstream writer are not established here. |

The A2L name context for the shared `FFFF1054` area remains limited to its named feedback-control permission/flag base. The writes at `+0x164` and `+0x168` are two effective byte destinations; this does not make the whole `FFFF1054` region a homogeneous byte array or establish a physical meaning for either query.

## 7. Disposition and limits

- **Resolved:** Immediate producer formula and store PC for `U8[FFFF11B8]` (`0x451FA`).
- **Resolved:** Immediate producer formula and store PC for `U8[FFFF11BC]` (`0x4521A`, `bt/s` delay slot).
- **Resolved:** Correct `FFFF99F0.bit6` polarity: clear selects `U8[FFFF85A4]`; set selects the capped `U16[FFFF84F8] >> 2` path.
- **Resolved:** Both query cells are read by `sub_22DF8` at `0x452DA` / `0x452EE` for ROM tables `0x0E700` / `0x0E708` within the same function.
- **Unresolved:** Upstream writers and meanings for source RAM fields `FFFF85D8`, `FFFF85D9`, `FFFF85DB`, `FFFF8558`, `FFFF858A`, and the upstream state semantics/writer for `FFFF99F0.bit6`.
- **Not claimed:** Runtime execution/frequency, sensor identity, engineering units, global alternate-writer exclusion, or global Population-A sink completeness.
- No live logging is required for this static instruction-level producer derivation. No ROM/LST/A2L/XML, calibration baseline, scanner, tool, Findings, or Population-B denominator is changed.