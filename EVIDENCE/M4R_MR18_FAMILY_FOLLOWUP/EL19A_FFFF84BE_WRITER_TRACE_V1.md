# EL19A FFFF84BE Writer Trace — V1 (bounded progress)

**Status:** WRITER UNRESOLVED — direct record stores and bulk-copy paths partially reconciled; descriptor-table alias remains an indirect lead.  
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

**The writer of `FFFF84BE` remains unresolved.** This pass rules out the two known `sub_2245C` mirror copies as incoming writers, confirms sibling updates at +1/+2/+6, and recovers the `FFFFB6F0` descriptor alias. The next bounded action is to resolve the descriptor-table consumer/call paths for the +0xD4 slot and determine whether it can write through the pointer or merely references it as data. Continue following only proven effective addresses; stop at an explicit unknown predecessor or generic helper boundary.

Do not label the byte coolant temperature, voltage, load, or any other physical quantity. No EL19A XML or target semantics were changed.


### Static reference coverage note

A whole-listing text search finds the `FFFF84BB` record base at the known read/store sites and finds the ROM literal at `0x16DA4`. It does not find an explicit code reference to RAM alias `FFFFB6F0`. The descriptor-table copy is therefore a proven copy-initialization relationship, but its consumer cannot be inferred from the copy alone. Dynamic indexed consumers remain outside this static exact-address check.
