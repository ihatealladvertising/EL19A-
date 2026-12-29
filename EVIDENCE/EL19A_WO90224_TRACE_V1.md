# WO90224 — Source-local reader traces for duplicate UWORD placements

**Disposition:** RECORD_ONLY — all three source placements are traced to actual target dereferences and first RAM result sinks. No physical units or subsystem semantics are promoted.  
**Date:** 2026-12-06  
**Target:** EL19A / MR18DE / SH7058 / FID `8CMCKRN5`; 1 MiB; big-endian  
**Target ROM:** `VERSA f501.bin`; repository blob `3c0b1a261a13801ecd703ba05f8f4e88d8bb4267`; 1,048,576 decoded bytes  
**Pinned ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned LST:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`; SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`; 27,045,080 bytes.

## Byte verification and result

The target ROM was fetched from its repository path and the following UWORD_BE windows were read directly; the values match the pinned listing:
- `0x095A6–0x095A7 = 0F A7` → `0x0FA7` (4007).
- `0x095B4–0x095B5 = 03 15` → `0x0315` (789).
- `0x0971A–0x0971B = 2D 42` → `0x2D42` (11586).

**18 actual UWORD dereferences** were confirmed: 8 at `0x095A6`, 4 at `0x095B4`, and 6 at `0x0971A`. Each PC below is the instruction that dereferences the UWORD, not a pointer-literal load or GBR-base setup.

## 1. 0x095A6 — 0x0FA7

| Read PC | Routine | Caller / path | First RAM store |
|---|---|---|---|
| `0x299F0` | `loc_28C5A` | `sub_24F42` trampoline; callsites `0x24E5C`, `0x2506E` | Four copies at `0x299F6/0x299F8/0x299FC/0x29A04`: `FFFF1D46`, `FFFF1CDC`, `FFFF9994`, `FFFF2958` |
| `0x6AB2C` | `sub_6AB16` | Called by `loc_6AD44` at `0x6AD66`; `U16[FFFF84D4+0x3E]==0` | `0x6AB60` → `FFFF144A` |
| `0x6AB50` | `sub_6AB16` | Alternate `+0x3E!=0); candidate from `FFFF84D4+0x30` via `sub_21AC0), clamped to both endpoints | `0x6AB60` → `FFFF144A` |
| `0x6ADE2` | `loc_6AD44` | Vector-table entry at `0x218A4`; normal `sub_21BE4` path | `0x6ADFA` → `FFFF2958`; follow-on `0x6AE18` → `FFFF146E` |
| `0x6AE1A` | `loc_6AD44` | Fallback branch after earlier `0x8BFD/0x8BFE` and range checks | `0x6AE26` → `FFFF2958`; `0x6AE2A` sets `FFFF146E` |
| `0x83234` | `sub_831DC` | Called by `loc_C1BBE` at `0xC1BD0` when byte `FFFF2F00+0x350` is not positive | `0x83238` → `FFFF9994` |
| `0x83350` | `sub_831DC` | Same caller; bound path selected by comparison at `0x83364` | `0x833BC` → `FFFF18FC` |
| `0x8337E` | `sub_831DC` | Paired-endpoint path; immediately followed by `0x095B4` read at `0x83384` | `0x833BC` → `FFFF18FC`; continuation at `0x833CC` copies `FFFF1860+0xB4` to `+0xB6` |

**Attribution corrections:** `off_29B10` is a pointer literal containing `0x095A6`, not a data-read PC. The actual dereference at `0x299F0` is in `loc_28C5A`, not `sub_28C36`; `sub_24F42` is only the jump trampoline. Likewise, `sub_6AB16` installs GBR=`0x095A6` at `0x6AB1A/0x6AB1C` and owns the reads at `0x6AB2C/0x6AB50`. Separately, `loc_6AD44` installs the same base at `0x6AD50/0x6AD52` and owns the reads at `0x6ADE2/0x6AE1A`; the vector-table slot `0x218A4` points to `loc_6AD44`. This is not a direct read by `sub_6ABAA`, which is called later at `0x6AD6E`.

The three `sub_831DC` reads use pointer literal `off_8341C` (data at `0x8341C)) but actual reads occur at `0x83234`, `0x83350), and `0x8337E`.

## 2. 0x095B4 — 0x0315

| Read PC | Routine | Caller / path | First RAM store |
|---|---|---|---|
| `0x6AB46` | `sub_6AB16` | Alternate `+0x3E) branch; GBR=0x095A6 so address is GBR+0x0E | `0x6AB60` → `FFFF144A` |
| `0x6ADEC` | `loc_6AD44` | Normal `sub_21BE4` path paired with upper cap at `0x6ADE2` | `0x6ADFA` → `FFFF2958`; follow-on `0x6AE18` → `FFFF146E` |
| `0x6AE58` | `loc_6AD44` | Fallback branch after `0x6AE1A`; applies the 789 lower floor after the 4007 upper cap | `0x6AE6A` → `FFFF1D46`; `0x6AE92` → `FFFF144A` |
| `0x83384` | `sub_831DC` | Paired endpoint path after lower-end read at `0x8337E` | `0x833BC` → `FFFF18FC`; continuation `0x833CC` → `FFFF1860+0xB6` |

**Attribution correction:** `off_8344C` at `0x8344C` is a pointer literal to `0x095B4), not the read PC. The literal is loaded at `0x83382`; actual `mov.w @r2,r6` occurs at `0x83384`. The upper-cap endpoint `0x095A6` is read at `0x8337E`; the pair feeds `sub_21BE4` at `0x833A0`.

## 3. 0x0971A — 0x2D42

| Read PC | Routine | Caller / path | First RAM store |
|---|---|---|---|
| `0x6A884` | `sub_6A85C` | `sub_6A9E8` calls at `0x6AA00); gates `U8[0x8CD3].bit7=1`, `U8[0x8B51].bit5=0` | `0x6A8B2` → `FFFF156C` |
| `0x6A89A` | `sub_6A85C` | Conditional repeat if first `sub_21AC0` result exceeds `0x7FFF` | Same `0x6A8B2` → `FFFF156C` |
| `0x6B076` | `sub_6B058` | `loc_6B918` calls at `0x6B936); same outer gates; internal `FFFF1624` and `FFFF1D46` must be nonzero | `0x6B0EA` (RTS delay slot) → `FFFF164E` |
| `0x6C02C` | `sub_6BFE4` | `sub_6C3FC` calls at `0x6C3FE); wrapper calls `sub_6C3FC` at `0x6C47A` | `0x6C04C` → `FFFF11C0` |
| `0xBF470` | `sub_BF34C` | `loc_BF104` calls at `0xBF10A` after `sub_830FE); mode gates use `FFFF8CBE`, `FFFF8CBF`, `0x8CD3`, `0x87C8` | `0xBF48E` → `FFFF26F8` |
| `0xBF4D6` | `sub_BF34C` | Second factor branch also requires `FFFF1624` and `FFFF1D46` nonzero | `0xBF58A` → `FFFF3492` |

**Attribution corrections:** `sub_6A9E8` is the caller; actual reads are in `sub_6A85C`. `loc_6B918` calls `sub_6B058` and then `sub_6B0EC); the ROM read is at `0x6B076` in `sub_6B058`, not in `sub_6B0EC`. The `sub_6BFE4` attribution is correct; actual read at `0x6C02C). Pointer literals `off_6AA94`, `off_6B14C`, `off_6C1E4), and `off_BF570` point to `0x0971A` but are not data-read PCs.

## 4. Reuse and semantic boundary

FND-000062 / REC-000063 trace the separate value-twin placement `0x11714–0x11717` through `loc_69DA4`; FND-000063 / REC-000064 trace the separate `0x11722` placement through two reader paths. These are reused only as duplicate-value context, not as a substitute for the source-local paths above.

Equal values at different ROM addresses are not proof of one engineering parameter or storage object. No physical function, unit, conversion, calibration-axis identity or practical-tuneability claim is made. The V9 scalar objects remain raw/provisional. No XML, ROM, LST, scanner/tool source or Findings record/index was changed.

## Machine-readable detail

`EVIDENCE/EL19A_WO90224_TRACE_V1.tsv` contains one row for each of the 18 actual dereferences, with routine, caller/dispatch, pointer/base setup, gate, read PC, first RAM store and notes.

**Confidence:** HIGH for target bytes, 18 actual dereference PCs, pointer/base resolution, containing routine attribution and first RAM stores; physical meaning/units remain unresolved.


## Endpoint polarity erratum — 0x095A6 is the upper cap; 0x095B4 is the lower floor (2026-12-29)

The endpoint roles in the earlier prose/table descriptions were reversed. The raw UWORD values were correct, and the reader-PC attribution remains valid; this additive correction supersedes only the floor/cap descriptions.

- `0x095A6 = 0x0FA7 = 4007` is the **upper cap**.
- `0x095B4 = 0x0315 = 789` is the **lower floor**.

Instruction order confirms the polarity:

- In `sub_6AB16`, the 789 word is read at `0x6AB46` and applied as a lower floor. The 4007 word is read at `0x6AB50` and applied as the upper cap. The resulting bounded value is stored at `FFFF144A`.
- In `loc_6AD44` normal interpolation, the 4007 word is read at `0x6ADE2` and used as the upper cap; the 789 word is read at `0x6ADEC` and used as the lower floor.
- In the `loc_6AD44` fallback calculation, the upper-cap value is established first and the 789 word is applied at `0x6AE58–0x6AE60` as the lower floor before the result is written at `0x6AE6A`.
- In `sub_831DC`, the paired reads at `0x8337E` and `0x83384` likewise consume the upper cap first and the lower floor second.

Therefore, wherever the earlier report calls `0x095A6` the lower endpoint or `0x095B4` the upper endpoint, read those descriptions in the opposite sense. The correct shared interval is:

`clamp(candidate, 789, 4007)`

No data values, actual dereference PCs, caller attributions, or physical-unit conclusions are changed by this erratum.
