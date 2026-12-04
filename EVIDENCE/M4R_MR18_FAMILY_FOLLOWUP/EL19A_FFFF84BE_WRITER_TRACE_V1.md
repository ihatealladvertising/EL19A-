# EL19A FFFF84BE Writer Trace — V1 (bounded progress)

**Status:** WRITER IDENTIFIED — GBR-relative store and callback-cycle source selection proven; source is an NTC-derived field with hold-last fallback.  
**Date:** 2026-12-04  
**Disposition:** RECORD_ONLY. No physical-unit or sensor-domain promotion.

## Pinned target

- ROM: `EVIDENCE/VERSA f501.bin`; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`; SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- Exact query field: byte `FFFF84BE = U8[FFFF84BB+3]`.

## Confirmed target lookup path

At `0x091110`, `sub_9106A` reads `U8[FFFF84BB+3]` into R0 and passes it to `sub_91510` in R4 (`0x091118`). Under the `R9 == 1` branch in `sub_91510`, PC `0x091542` zero-extends R4 into R6 and calls `sub_22F54` at `0x09154A` with:
- table/value characteristic address `0x110DA` in R4;
- axis address `0x0FC40` in R5;
- query byte `U8[FFFF84BE]`, zero-extended, in R6.

This pins the exact query role of the byte for `0x110DA`. It does not identify what physical quantity the byte represents or who writes it.

The same source byte has a second lookup path at `0x0911C6`: `sub_9106A` reads the byte and calls `sub_22F54` with table `0x10A74` and axis `0x0FB32`. Other consumers are listed below.

## Direct record writes found so far

The direct uses of the literal base `FFFF84BB` were inspected for stores using the still-live base register. The confirmed writes are to offsets other than +3:

| PC | Effective destination | Value/source | Finding |
|---|---|---|---|
| `0x028B40` | `FFFF84C1` (+6) | R0 returned from `sub_22E28`, after channel `0x1B` `sub_253C0` acquisition | Established AN27/NTC field path; not +3 |
| `0x028B80` (JSR delay slot) | `FFFF84BC` (+1) | R0 returned from `sub_357A4`, after channel `0x1F` processing | Direct sibling-field write; not +3 |
| `0x0655D2` | `FFFF84BD` (+2) | R0 after a bounded calculation/clamp in the routine ending at `0x0655D8` | Direct sibling-field write; not +3 |

Additional apparent stores near uses of the base register were rejected because the register was overwritten before the store. No direct store to `FFFF84BE` has been established in this pass. This is not a proof that computed-pointer or bulk-record writers do not exist.

## Bulk-copy direction is outward from the record

The implementation of `sub_2245C` copies bytes from R2 (source) to R1 (destination). The two relevant calls are:
- `0x020C7E`, with R2=`FFFF84BB`, R1=`FFFF84C2`, length 7 in the delay slot: `FFFF84BB..FFFF84C1 -> FFFF84C2..FFFF84C8`.
- `0x020ECC`, with R2=`FFFF84BB`, R1=`FFFF84B4`, length 7: `FFFF84BB..FFFF84C1 -> FFFF84B4..FFFF84BA`.

These are snapshots/mirrors out of the record. They do not populate `FFFF84BE`.

## Computed descriptor-table lead

ROM table `0x16CD0..` is copied by `sub_24EA8` from R5 to R6, longword-by-longword, using the bounds in the `0x13B20..0x13B28` descriptor block:
- source `0x16CD0`;
- destination `FFFFB61C`;
- end `FFFFBA64` (exclusive).

The ROM pointer table at `0x16CD0` is copied by `sub_24EA8` into the RAM block `FFFFB61C..FFFFBA63`. The copy loop at `0x024F16` reads longwords from the ROM source pointer R5 and writes them to the RAM destination pointer R6, incrementing each by four until the destination reaches the exclusive end `FFFFBA64`. The literal pointer `FFFF84BB` at ROM `0x16DA4` is `0xD4` bytes from the ROM table base, so its copied RAM slot is `FFFFB6F0`.

The annotated listing contains no direct code reference to `FFFFB6F0`; the only literal RAM-table-base code reference found is `0x020432`, which loads `FFFFB61C` into R11 and updates fields at offsets `+0x0E` and `+0x10`, not the `+0xD4` pointer slot. The three known `sub_24EA8` callsites are `0x024D86`, `0x024E58` and `0x025066`. This narrows the static evidence but does not exclude a dynamic/indexed consumer that derives its base elsewhere. No write-through from `FFFFB6F0` to `FFFF84BE` has been demonstrated.

Treat `FFFFB6F0` as an unresolved data-pointer alias only. It is not proof of a record writer or a producer for offset +3.

## Reader reconciliation

All nine known direct byte reads were checked at their call/use sites:

| Read PC | Immediate target-side use |
|---|---|
| `0x0290AC` | Copies byte to two local/runtime structure offsets `R8+0x62B` and `R8+0x62A`, then continues through helpers `sub_51E48`, `sub_4FBC2`, `sub_748B8` |
| `0x0295B6` | Copies byte to indexed destination `R3+0xA8F` |
| `0x038FBA` | Zero-extends and compares with a byte from `FFFFA34C+0x24`; subtract/clamp path follows |
| `0x07C1C4` | Compares against `U8[FFFF8EB9]`; affects a branch and status-bit handling |
| `0x090FC8` | Passes byte in R4 to `sub_91802`, alongside record +6 in R5 and another byte from `FFFF84D4` in R6 |
| `0x0910C6` | Passes byte in R4 to `sub_915A4` |
| `0x091110` | Passes byte in R4 to `sub_91510`; this is the `0x110DA / 0x0FC40` query path above |
| `0x0911C6` | Uses byte as query to `0x10A74 / 0x0FB32` through `sub_22F54` |
| `0x091350` | Snapshots byte to `FFFFB350+0x18`; the adjacent +6 byte is separately copied to +0x19 |

The earlier `FFFFA370` comparison and all these consumers establish use contexts, not a physical label for the source byte.

## Current conclusion and next bounded action

**The direct writer of `FFFF84BE` is now proven at PC `0x03544E` in `loc_353EC`.** The routine sets GBR to `FFFF84B8` at `0x0353F0`, then executes `mov.b r0,@(6,gbr)`; the effective destination is `FFFF84BE`. The descriptor-table alias `FFFFB6F0` remains a separate, unused-by-direct-reference lead; it is not needed to explain this writer.

Do not label the byte coolant temperature, voltage, load, or any other physical quantity. No EL19A XML or target semantics were changed.


### Static reference coverage note

A whole-listing text search finds the `FFFF84BB` record base at the known read/store sites and finds the ROM literal at `0x16DA4`. It does not find an explicit code reference to RAM alias `FFFFB6F0`. The descriptor-table copy is therefore a proven copy-initialization relationship, but its consumer cannot be inferred from the copy alone. Dynamic indexed consumers remain outside this static exact-address check.


## 2026-12-04 — definitive writer and callback-cycle source selection

### Direct store and callback identity

The writer is the callback body `loc_353EC`:

| PC | Instruction/effect | Proven address |
|---|---|---|
| `0x0353F0` | load `0x84B8` into GBR | GBR = `FFFF84B8` |
| `0x03544E` | `mov.b r0,@(6,gbr)` | **U8[`FFFF84BE`] = R0** |

This callback is registered at ROM pointer-table slot `0x217B8`, whose value is `0x000353EC`. The table base is `0x21760`; the slot is `0x58` bytes from the base, i.e. zero-based callback index 22. The dispatcher in `sub_20C38` walks 62 entries (`R12=0..61`) and calls each pointer through `R2` at `0x020C5E`. Therefore the writer is not an isolated code path: it runs as callback #22 in that callback pass.

### Source-selection dataflow

Immediately before the store, `sub_353EC` calls `sub_355B6` at `0x035432` and tests its return at `0x035436`:

- **Nonzero return:** execution falls through `0x03543A–0x035440`. It reads `U8[FFFF84C1]` into R6 and `U8[FFFF84BF]` into R2, then stores those bytes to `FFFF84BE` and `FFFF84C0` respectively.
- **Zero return:** branch at `0x035438` enters `loc_35444`. It reads `U8[FFFF84C5]` into R6 and `U8[FFFF84C7]` into R2, then stores them to `FFFF84BE` and `FFFF84C0`.

The byte pair is therefore updated from the current `84C1/84BF` source pair on the nonzero path, or restored from the previous callback-cycle snapshot on the zero path.

### Why C5/C7 are previous-cycle values, not a separate input

The callback loop completes before the snapshot operation. In `sub_20C38`:

1. Callback indices 0 through 61 execute at `0x020C58–0x020C64`.
2. After the loop, `0x020C76` loads destination `FFFF84C2` into R1.
3. `0x020C7A` loads source `FFFF84BB` into R2.
4. `0x020C7E` calls `sub_2245C` with length 7 in the delay slot at `0x020C80`.

The copy direction is source-to-destination, so after each completed callback pass:
`FFFF84BB..FFFF84C1 -> FFFF84C2..FFFF84C8`.

Consequently, the source bytes used by the zero-return path have an exact identity:
- `FFFF84C5` is the prior pass's `FFFF84BE` (offset +3);
- `FFFF84C7` is the prior pass's `FFFF84C0` (offset +5).

This is a previous-cycle hold/restore path. It is not an independent sensor signal and it is not evidence of a descriptor-table write-through. Callback #22 executes before the end-of-pass copy, so these snapshot bytes hold values from the prior completed callback pass.

### Current source pair: NTC-derived temperature and its normalized companion

The first source, `FFFF84C1`, is independently traced in `CONTROL/WO65056.md`:
- AN27 / channel `0x1B` raw ADC is read through `sub_253C0` and stored at `FFFF1798+0x1C`;
- the value is shifted right two into `FFFF8588`;
- the 32-point NTC conversion table `0xF406` is evaluated by `sub_22E28`, producing the temperature-derived byte in `FFFF8589`;
- `sub_3548A`, `sub_354C0` and `sub_354E6` provide conversion, slew/failsafe handling; callback #22 places the resulting byte in `FFFF84C1` at delay-slot PC `0x035430`.

There is also a caller-selection branch before the slew/failsafe block: if `U8[FFFF9BC0].bit0` is clear, the callback uses `U8[FFFF9B20]` as the value passed into the output stage; if set, it follows the ADC/NTC validity and slew/failsafe path. The upstream origin of that alternate `FFFF9B20` byte is not assigned here.

The companion `FFFF84BF` is derived from `FFFF84C1` by `sub_35570`: values below `0x0A` clamp to zero, values at/above `0xAA` clamp to `0xFF`, and in-range values are rescaled through `sub_21AC0`; the result is stored at offset +4 (`FFFF84BF`). WO65056 documents the same-channel normalization and its raw-minus-50°C scaling.

**Target-side interpretation:** `FFFF84BE` is a callback-maintained, temperature-derived byte sourced from the AN27/F406 NTC path (or the unresolved `FFFF9B20` alternate source), with a previous-cycle hold/restore branch. This proves its source lineage far more strongly than the earlier reader/copy census. The exact meaning of the `sub_355B6` state guard and the producer of its alternate `FFFF9B20` input remain open; no new unit or calibration conversion is assigned to `0x110DA` from this finding alone.

### Selection guard details

`sub_355B6` uses `U8[FFFF1E42]`, bit `0x40` of `U8[FFFF99F1]`, and `U8[FFFF858A]`:
- if `FFFF99F1.bit6` is clear and `FFFF858A < 0x64`, it clears bit `0x40` in `FFFF1E42` and returns 1;
- otherwise, if bit `0x40` in `FFFF1E42` is clear, it sets that bit and returns 1;
- otherwise it returns 0 without changing `FFFF1E42`.

Thus the zero return has a specific state meaning: the asserted condition is already represented in `FFFF1E42.bit6`, so the writer chooses the previous-cycle snapshot. Do not simplify every nonzero result to “a state transition”: in the clear-condition path the routine writes the cleared bit and returns nonzero even if it was already clear.

### Updated conclusion

The original writer blocker is resolved: the exact store is `0x03544E -> FFFF84BE`, and its two input paths are identified. The remaining work is bounded to the alternate input `FFFF9B20` and the interpretation of the `FFFF1E42/FFFF99F1/FFFF858A` guard if that distinction materially changes the query's domain. The descriptor alias `FFFFB6F0` has no demonstrated write-through role. No XML, target table, units or conversions were changed.


### Alternate-input bank boundary

A cross-callback check identifies the role of the alternate source:
- Callback #22 (`loc_353EC`) tests `U8[FFFF9BC0].bit0`. When clear, it loads `U8[FFFF9B20+0]` into R2 at `0x035406`, and this becomes the byte written to `FFFF84C1` before the current/hold selection.
- Adjacent callback #23 (`loc_3567C`, pointer-table slot `0x217BC`) tests bit `0x02` in `U8[FFFF9BC0+1]`. When that bit is clear, it loads `U8[FFFF9B20+9]` at `0x035692`; that value enters the AN31 processing path and is written to `FFFF84BC` at delay-slot PC `0x0356BE`.

The paired uses establish `FFFF9B20[0]` and `FFFF9B20[9]` as channel-specific alternate input bytes selected by corresponding `FFFF9BC0` flag bits. The upstream producer/source semantics of the bank bytes are not proven by this bounded trace. This is the terminal external-input boundary; do not infer their physical domain.

**WO90034 acceptance is met:** the exact `FFFF84BE` writer, current sensor-derived source path, hold-last snapshot path, scheduler ordering and alternate-input branch are all recorded. The remaining upstream producer of the alternate input bank is outside the bounded writer task.
