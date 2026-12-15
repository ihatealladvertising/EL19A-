# EL19A WO90278 — Path B first-use boundary and post-handshake IPRF-clear reachability (V14)

**Status:** ADDITIVE RECORD_ONLY continuation; WO90278 remains **IN_PROGRESS**.
**Target:** `VERSA f501.bin` · SH705822N · FID `8CMCKRN5`
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**Pinned LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`
**Corrected RAM xref:** `WO65803_ram_byte_bit_xref_corrected.tsv` · 22,308 rows
**Execution:** RECORD_ONLY. No ROM/LST/A2L/XML/workbook/Findings/tool source changed.

## 1. ATU31 eligibility and first-use remain separate questions

V12 establishes Path B for the pinned target ROM. V13 corrects the IPR setup: `sub_259C4` writes IPRF=`0x6FFF`, giving ATU31/IMI3A priority 6 before the Path B wait loop lowers SR IMASK. ATU31 is therefore eligible in the initial Path B wait window under the configured priority.

V6 remains controlling for the counter:
- `INT_ATU31_IMI3A` reads UWORD `FFFFB62A`, increments it, and writes it back.
- Only when the incremented value equals `0x000A` does it set `FFFF8641.bit0` (and bit 4), then reset the counter to zero.
- The corrected 22,308-row xref contains exactly three `FFFFB62A` rows: ISR read at `0x20444`, increment write at `0x2044C`, and reset write at `0x20492`.
- No separate CPU-side pre-first-event initializer is present in that xref. The audited Path B startup chain also does not write it.

Do not assume the first-use counter value is zero. Priority eligibility is proven; the first counter value and the event on which the bit is set are not.

## 2. Exact Path B wait polarity

At `INT_TRAPA62`:
- `0x2508E–0x25094` restores SR with `0xFFFFFF0F), clearing the IMASK field.
- `0x25098–0x2509C` reads `U8[FFFF8634+0x0D] = U8[FFFF8641]`, executes `TST #1`, then `BT loc_25098`.
- For SH-2 `TST`, T=1 when the masked result is zero. Therefore this `BT` loops while bit 0 is **clear** and falls through once bit 0 becomes **set**.

This matches V6's wait polarity: ATU31's counter threshold sets the bit that releases the loop to the next service iteration. The following `sub_20DCE` call is therefore downstream of the first successful ATU31 handshake, not an initializer that can explain the counter's first-use value.

## 3. Post-handshake service dispatch inspected

After the wait falls through:
1. `INT_TRAPA62` calls `sub_20DCE` at `0x250A6`.
2. `sub_20DCE` executes the 122-entry callback table at ROM `0x2187C`.
3. `INT_TRAPA62` then dispatches through the separate four-longword block at ROM `0x13AD8`, using the index at `[GBR+0x38]` (GBR is `FFFFB638` in this handler). The first three longwords are `0x24BCC`, `0x24E50`, and `0x24BD0`; the fourth longword is data, not a fourth established code target.

The 122-entry callback table was parsed as 122 U32 pointers. It contains no direct pointer to `sub_31070`, `sub_30B2C`, `sub_2C574`, `sub_2C220`, or `sub_2C74E`. Relevant table entries include:
- zero-based slot 35, `0x21908 → loc_3C478`, which calls the known `sub_403D8` path among its other subcalls;
- zero-based slot 71, `0x21998 → loc_31864`, which branches to `loc_314E0`;
- zero-based slot 78, `0x219B4 → loc_2B31E`;
- zero-based slot 114, `0x21A44 → loc_30F48`.

The inspected bodies of `loc_3C478`, `loc_2B31E`, and `loc_30F48` do not directly call `sub_31070`. Slot 71's `loc_314E0` continuation is not yet fully traced. No claim is made that every possible indirect callback path has been excluded.

## 4. Later full-IPR clear: call path and boundary

`sub_31070` clears IPR words `FFFFED00..FFFFED16` and then sets IPRK=`0x0F00), IPRL=`0x00E0`; it therefore clears IPRF as well.

The direct callsites remain:
- `0x30BFA` in `sub_30B2C`, after the caller writes the state field at `GBR+0x33C` to 3 when its prior value is below 3.
- `0x30CCE` in the alternate branch at `loc_30C7E`, under the corresponding state-below-3 condition.

`sub_30B2C` is called by `sub_2C574` at `0x2C548`. The inspected direct dispatch paths into `sub_2C574` are from `sub_2C220` (when its command byte is `0x34`) and `sub_2C74E` (same command family). The 122-entry callback table has no direct entry to these routines or their direct caller `sub_2B4A4`.

The separate `0x13AD8` dispatch targets `0x24BCC` (RTS), `0x24E50`, or `0x24BD0`; none is a direct `sub_31070` target. Their deeper indirect call paths are not fully closed.

**Boundary:** the inspected evidence does not place `sub_31070` in the initial `INT_TRAPA62 → sub_24D98 → sub_246EC → sub_259C4` setup chain, nor in the direct 122-entry callback list. It remains a possible later command/state transition through an indirect path, but is not proven to clear IPRF during the initial ATU31 handshake.

## 5. Current result

**Resolved:**
- Path B is selected for the pinned ROM.
- IPRF=`0x6FFF`; ATU31 priority=6.
- The initial Path B wait loop is unmasked and loops while `FFFF8641.bit0` is clear.
- ATU31 sets the waited-on bit only when incremented UWORD `FFFFB62A` equals ten.
- The 122-entry callback table and the separate `0x13AD8` dispatch do not directly target `sub_31070` or its direct caller chain.

**Open:**
1. First-use value of `FFFFB62A` and any loader/retained-RAM/DMA initialization outside the audited target xref.
2. Full indirect reachability of `sub_31070` from the slot-71 callback continuation and the `0x13AD8` dispatch targets.
3. Whether a later IPRF clear can affect subsequent ATU31 handshakes after the first release.
4. First ATU02/ATU12 event order and Path B selector/F2 first-use values.

**Next bounded discriminator:** finish only the slot-71 `loc_31864 → loc_314E0` continuation and the three `0x13AD8` targets for calls into `sub_31070`/its direct caller chain. Keep `FFFFB62A` first-use explicitly unknown unless a matching loader/entry capture or non-CPU writer is found. No physical interpretation or calibration promotion.

WO90278 remains **IN_PROGRESS / RECORD_ONLY**.
