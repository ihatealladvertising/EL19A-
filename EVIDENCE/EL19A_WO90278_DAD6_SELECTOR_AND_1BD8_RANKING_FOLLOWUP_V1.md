# EL19A WO90278 — DAD6 selector and FFFF1BD8 ranking follow-up (V1)

**Status:** ADDITIVE RECORD_ONLY correction and continuation. WO90278 remains **IN_PROGRESS**.
**Target:** `VERSA f501.bin` · 1 MiB · SH705822N · FID `8CMCKRN5`
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**Repository ROM blob (Git SHA-1):** `3c0b1a261a13801ecd703ba05f8f4e88d8bb4267`
**Pinned LST:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`
**Pinned LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`
**Execution:** RECORD_ONLY. No ROM, LST, A2L, calibration XML, workbook, Findings record, or analysis tool changed.

## 1. Purpose and correction to the previous inventory

This follow-up addresses the remaining Gemini-led questions around `sub_4329A`, `sub_433B4`, `sub_434C4`, `sub_436F6`, and the DAD6 selector bank.

The earlier `EL19A_WO90278_CORRECTED_EA_INVENTORY_V1.md/.tsv` remains a valid record of its 45 listing-anchored rows and 43 unique PCs. It is **not a complete inventory of all computed-pointer accesses**. Its `FFFF1990+0x248` section listed three reads at `0x433E2`, `0x433F4`, and `0x43422`, and said no direct writer was found. The missing write is a computed-base/index operation at `0x43376`; it is not represented as a single fixed EA in the corrected-EA census.

### 1.1 Computed writer at 0x43376

The target listing gives this register construction in `sub_4329A`:

| PC | Operation | Derived state |
|---|---|---|
| `0x43362` | load word literal | `r2 = FFFF85C4` |
| `0x43366` | `mov.b @r2,r6` | `r6 = U8[FFFF85C4]` |
| `0x4336C` | `extu.b r6,r0` | `r0 = selector` |
| `0x43368–0x43370` | construct/add `0x248` | `r5 = FFFF1990 + 0x248 = FFFF1BD8` |
| `0x43372` | `shll2 r0` | `r0 = 4 × selector` |
| `0x43376` | `mov.l r4,@(r0,r5)` | **U32[FFFF1BD8 + 4×selector] := r4** |

The instruction bytes are `05 46` in the pinned LST and match the raw target ROM bytes at PC `0x43376`. This is a computed indexed 32-bit store, not a literal `FFFF1BD8` store. It corrects the old inventory's statement that no writer was found; the old TSV is retained unchanged as its bounded historical output.

## 2. Proven ranking input and aggregation

### 2.1 Eight candidate differences

In the zero-state branch of `sub_436F6`, the selected row pointer and the common source pointer are constructed separately. For selector `s = U8[FFFF85C4]` and element `j = 0..7`, the loop at `0x4379E–0x437AE` reads two UWORDs, zero-extends both, subtracts, and writes one U32 candidate:

```
D[j] = U16[FFFF1990 + 0x0DE + 2*j]
     - U16[FFFF1990 + 0x160 + 0x10*s + 2*j]

U32[FFFF1990 + 0x150 + 4*j] = D[j]
```

This identifies the inputs as a common eight-word block at `+0x0DE` and one selector-indexed eight-word row at `+0x160+0x10*s). For selectors 1–4 the latter rows begin at `+0x170`, `+0x180`, `+0x190`, and `+0x1A0`. These are structural array relationships only.

### 2.2 Why all eight candidates enter the ranking pass in this image

At `0x432B8–0x432CA`, `sub_4329A` loads ROM byte `0x86D1` and tests a bit mask returned by `sub_220C0`. The pinned target has:

- `ROM[0x86D1] = 0x00`
- `ROM[0x8960] = 0x03`

With `r8 = 0x00`, `tst r0,r8` at `0x432CA` is zero for every returned mask, so the branch to `loc_4338C` is taken for each of the eight candidates. That path loads the corresponding U32 from `FFFF1990+0x150+4*j` into the temporary candidate array. The alternative sentinel-insertion path at `0x432CC–0x432D4` is not taken for this pinned ROM.

### 2.3 Signed ordering and top-three aggregate

The comparison/swap loop at `0x432EE–0x43338` uses SH-2 signed `cmp/ge` operations and conditional swaps. When the current candidate is less than the compared candidate, the larger candidate is moved into the earlier slot. The resulting temporary ordering is descending under signed 32-bit comparison.

The ROM byte at `0x8960` is read at `0x4333C–0x43342`; its value `0x03` sets the number of entries accumulated. The loop at `0x43352–0x43360` sums the first three ordered values, with an explicit skip for the sentinel `0x80000000`. Here each `D[j]` is a difference of two zero-extended UWORDs, so its possible range is `-65535..+65535`; none can equal the sentinel.

Therefore the stored value is:

```
R[s] = sum of the three greatest signed values among D[0..7]
U32[FFFF1BD8 + 4*s] = R[s]
```

No divide-by-three or physical unit conversion occurs in this aggregation loop. This is a target-derived ranking aggregate, not a sensor, RPM, torque, pressure, or actuator quantity.

## 3. Downstream consumers of the ranked value

`sub_433B4` uses the same selector to load `U32[FFFF1BD8+4*s]` at the three branch-specific sites:

- `0x433E2`
- `0x433F4`
- `0x43422`

It also reads coefficient bytes from ROM locations `0x8764` and `0x874F`, then follows multiply/shift, sign handling and clamp branches. Its selector-indexed output staging includes a U32 at `FFFF1990+0x1CC+4*s` and the final U32 store at `0x43456` to `FFFF1990+0x1AC+4*s`.

On return, `sub_436F6` reads that final U32 at `0x437D0` and compares it with:

```
0x80000000 + U16[FFFF1990 + 0x13E + 2*s]
```

The comparison at `0x437E8` controls bit 0 of byte `FFFF1E58` (the byte at `FFFF1E54+4`): set at `0x437F0–0x437F6`, or clear on the alternate path at `0x4391E–0x43926`. A set result also invokes `sub_220C0(s-1)` and ORs its returned mask into `FFFF1990+0x148 = FFFF1AD8` at `0x43806–0x43820`. These are control/state effects; no semantic name is assigned to the result or flag.

## 4. sub_436F6 selector/state branch equations

The relevant control split is now explicit:

1. **Selector zero:** `U8[FFFF85C4]` is tested at `0x43710–0x4371A`. If zero, the routine exits through its common restore/return path. This is a zero guard only; no upper-bound comparison is present here.
2. **State zero:** byte `U8[FFFF1990+0x14C] = U8[FFFF1ADC]` is loaded at `0x43724`, widened and scaled by five left-shift bits. If it is zero, execution enters the sentinel preparation and eight-difference/ranking path at `0x43738–0x437B8).
3. **State nonzero:** execution branches to `0x4386A`. There, `U8[FFFF8971]` separates two interpolation/update variants. Both use UWORD `FFFF1ADA` as a progress/query operand and call `sub_21BE4`; the resulting UWORDs are written into the common `+0x0DE` region and the selector-relative row. They then converge back at `0x43776` and enter the same difference/ranking sequence.
4. **Result gate:** after `sub_4329A → sub_433B4 → sub_434C4`, the selector-indexed result comparison described in §3 updates `FFFF1E58.bit0` and, on the set path, the `FFFF1AD8` selector mask.

This is the branch/dataflow equation; it does not prove what the byte-state represents physically. `FFFF1ADA` remains a DMA-progress-derived operand, not a time unit.

## 5. DAD6 lookup formula and observed ROM rows

At `0x434EC–0x434FA`, `sub_434C4` performs the pointer arithmetic:

```
row_ptr = 0x0DAD6 - 0x20 + (U8[FFFF85C4] × 0x20)
        = 0x0DAB6 + (selector × 0x20)
```

The row stride is 32 bytes and the helper consumes 16 big-endian UWORD entries. `U16[FFFF85DA]` is the lookup query; it is conditioned by the lower-bound path before the helper call. There is no selector upper-bound guard in this routine.

Raw target bytes decode as follows (16 UWORDs per row):

| Selector | ROM row | First / last UWORD | Observed contents |
|---:|---:|---|---|
| 0 | `0x0DAB6` | `7DB6 / 8512` | Ascending non-FFFF values with repeated `8512` tail; **HOLD_STRUCTURAL_CONFLICT_BANK0** |
| 1 | `0x0DAD6` | `FFFF / 3C00` | Structured nonconstant row |
| 2 | `0x0DAF6` | `FFFF / 51E6` | Structured nonconstant row |
| 3 | `0x0DB16` | `FFFF / 549A` | Structured nonconstant row |
| 4 | `0x0DB36` | `FFFF / 39E6` | Structured nonconstant row |
| 5–8 | `0x0DB56–0x0DBB6` | `FFFF / FFFF` | Four consecutive all-`FFFF` rows |
| 9–11 | `0x0DBD6–0x0DC16` | `0000 / 0000` | Observed zero-filled rows |

The computed formula can address any byte selector value without leaving the 1 MiB ROM: the arithmetic start range is `0x0DAB6` through `0x0FA96` (selector 255), with a 32-byte row ending before `0x0FAB6`. This is only the mathematical address range of the byte selector. It is **not** proof that 256 rows form a valid bank.

The known row content is insufficient to set the bank's logical extent. Rows 1–4 are structured, rows 5–8 are full `FFFF`, and row 9 onward in the inspected area is zero-filled; the code does not guard the selector above zero or four, and other code paths can write `FFFF85C4`. There is no proven target-side maximum selector and no explicit row-count descriptor. Keep the outer dimension **UNKNOWN** and selector-0 row `0x0DAB6` on its existing hold. The earlier `WO64931` limitation remains correct.

## 6. Bounded selector-writer evidence and correction

Three exact-base selector writes are identified in this pass:

| PC | Store | Value source |
|---|---|---|
| `0x268CA` | `mov.b r2,@r7`, `r7=FFFF85C4` | ROM lookup at `0x13C23 + U8[GBR+0xF2]` |
| `0x26D00` | `mov.b r4,@r7`, `r7=FFFF85C4` | ROM lookup at `0x13C14 + U8[GBR+0xF2]` |
| `0x27562` | `mov.b r2,@r5`, `r5=FFFF85C4` | If `U8[GBR+0xAD] >= 5`, the branch delay slot sets value 0; only values 0–4 reach the ROM lookup at `0x13C1E + index` |

At the `0x27562` writer, the only values allowed through the table lookup are indexes 0–4; the first five bytes at `0x13C1E` are `00 03 01 04 02`. Although the inspected higher-index portion of the ROM data contains `0x08` bytes (indexes 18 and 26 relative to `0x13C1E`), this branch bypasses those entries because indexes >=5 take the zero-valued delay slot. Thus this writer's output is structurally limited to 0–4. The runtime domains feeding the other two exact-base writer paths are not yet globally closed, so no overall selector maximum is asserted.

**Branch-polarity correction:** the `0x27546–0x27562` comparison selects the ROM table only for indexes below 5; indexes >=5 write selector zero. Do not use the later `0x08` bytes in that table as evidence for a reachable selector 8 from this path.

**Correction to the prior interim note:** `0x21102` is **not** a write to selector byte `FFFF85C4`. `r0` is `0x1A` at that instruction, so `mov.b r2,@(r0,r6)` with `r6=FFFF85C4` writes `FFFF85DE`. Do not count it as a selector writer. This report does not claim the global selector-writer census is complete; alias, indexed and pointer-mediated writers still require closure.

## 7. Disposition / remaining work

**Resolved in this additive checkpoint:**
- Computed U32 writer at `0x43376`: `FFFF1BD8 + 4*selector`.
- Candidate source equation and the eight-entry difference array at `FFFF1990+0x150`.
- Pinned-ROM mask behavior (`ROM[0x86D1]=0)), signed descending ranking, and top-three aggregation (`ROM[0x8960]=3`).
- The three downstream reads of the ranked value, coefficient-dependent transform path, final selector-indexed result cell, and status-bit/selector-mask effects.
- `sub_436F6` selector-zero / state-zero / state-nonzero branch split.
- DAD6 row formula, observed row contents for selectors 0–11, and a falsifiable reason to retain unknown outer extent.
- Correction that `0x21102` targets `FFFF85DE`, not `FFFF85C4`.

**Still open under WO90278:**
- Full alias- and pointer-aware global writer/reader census for `FFFF85C4`, `FFFF1BD8+4*s`, row-bank contents and all relevant `FFFF1990` structures.
- Runtime proof of the maximum valid selector and logical DAD6 row extent. Selector 0 remains `HOLD_STRUCTURAL_CONFLICT_BANK0`.
- Initialization/copy/clear coverage for the selector-indexed state beyond the previously published bounded inventory.
- Physical meaning, units, sensor/actuator mapping or calibration identity of the eight output words and ranked/scaled values.

No physical semantics, unit scales, calibration axes, cylinder assignments, sensor identities or actuator roles are promoted. The `0x42838` buffer-conversion entry remains separate from `loc_42994`'s paired `0x9C2E/0x9DAE` lookups. WO90278 remains **IN_PROGRESS / RECORD_ONLY**.

## 8. Reproduction anchors

- Pinned LST: PCs `0x4329A–0x4339A`, `0x433B4–0x43518`, `0x43678–0x436F0`, and `0x436F6–0x43960`.
- Pinned target ROM: raw bytes at `0x43376`; data rows `0x0DAB6–0x0DC35`; constants `0x86D1`, `0x8960`, `0x13C14`, `0x13C1E`, `0x8764`, `0x874F`.
- Prior evidence retained: `CONTROL/WO64931.md`, `EVIDENCE/STAGE2_RELEASE2_15TABLE_TRIAGE.md`, `EVIDENCE/EL19A_WO90278_CORRECTED_EA_INVENTORY_V1.md`, and `EVIDENCE/EL19A_GEMINI_FFFF1990_DMA_CAPTURE_AND_INDEXED_STATE_TRACE_V1.md`.

*Generated as an additive WO90278 RECORD_ONLY follow-up.*
