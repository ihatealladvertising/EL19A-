# WO90228 Residual Endpoint and Source-Domain Follow-Through V7

**Date:** 2026-12-07  
**Work order:** WO90228 — remains `IN_PROGRESS`  
**Target:** `VERSA f501.bin` / FID `8CMCKRN5` / SH7058 / big-endian / 1 MiB  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f9d5f9d64fd6a`  
**Pinned annotated listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## Scope and method

This additive checkpoint addresses the `FFFF8567/FFFF84D7` mirror/read question, the terminal path after `FFFF1302 → FFFF1C9C`, the source domains of `FFFF85A4`, `FFFF85A9`, and `FFFF85AC`, and the first consumers of roots `0x0F256`, `0x0F33E`, and `0x10A84`.

Prior closed target traces are reused. The new checks were made against the pinned annotated listing and published RAM xref/effective-address dictionaries. The xref is a static indexed reference product; it does not prove that arbitrary pointer, callback, or bulk-copy paths cannot exist. No ROM, XML, A2L, calibration, tool source, or other worker's work order was modified.

## 1. `0x0A272 → FFFF8567 → FFFF84D7`: mirror proven; no indexed read resolved to the mirrored byte

### Producer and snapshot

- In `sub_3723C`, the `0x0A272` UBYTE-map lookup returns at `0x37CEA`; the low byte is stored at `FFFF8534+0x33 = FFFF8567` at `0x37CF2`.
- `sub_20DCE` copies `0x60` bytes (96 bytes) from `FFFF8534` to `FFFF84D4` at `0x20EF0`; delay slot `0x20EF2` sets size `0x60`. Offset `+0x33) therefore mirrors `FFFF8567` to `FFFF84D7`.
- The copy happens before the routine's 122-entry callback loop, whose pointer table begins at ROM `0x2187C`.

### Computed-index and callback candidates resolved

Three `index_not_provable` entries relevant to this snapshot area were register-resolved:

| PC | Context | Effective address | Resolution |
|---|---|---:|---|
| `0x6ADAE` | callback table entry `0x218A4 → loc_6AD44`, in `sub_6ABAA` | `FFFF84D4+0x3E = FFFF8512` | `r13=FFFF84D4`; branch delay slot loads `r0=0x3E` |
| `0x985D8` | `sub_98442` | `FFFF84D4+0x56 = FFFF852A` | `r6=FFFF84D4`; branch delay slot loads `r0=0x56` |
| `0xA3582` | `sub_A333A` | `FFFF84D4+0x5D = FFFF8531` | `r3=FFFF84D4`; index is `0x5D` |

The callback table does include `loc_6AD44`; its indexed read at `0x6ADAE` is genuine callback-context evidence, but targets `FFFF8512), not `FFFF84D7`. The `0x0A272` producer `sub_3723C` was not found as an entry in this callback table.

The `WO65118` direct RAM xref has no read whose effective address is `FFFF84D7), and no read overlapping bytes `FFFF84D4..FFFF84D7`. `FFFF8567` itself also has no direct indexed read in that xref.

**Disposition:** the store and 96-byte snapshot mirror are proven. The three relevant unresolved indexed candidates resolve away from `+0x33`; no direct indexed reader is identified. This is not a global proof against arbitrary computed-pointer use in every callback. Keep the semantic consumer bounded/unresolved rather than classifying the mirrored value as dead.

## 2. `0x0AB22 → FFFF1302 → FFFF1C9C`: state and record path identified; no physical actuator endpoint

The V2/V3 target trace remains valid for the initial dataflow:

1. `0x0AB22` is queried in `sub_4E24C); its result or fallback is stored at `FFFF1302`.
2. The routine reads the result at `0x4F4BC) and `0x4F5CE`, applies scaling/comparisons, and conditionally updates `FFFF1DD2.bit4`.
3. The selected intermediate is forwarded through `FFFF1020` into the correction routine; the resulting UWORD is written to `FFFF1C9C` at `0x4F6C4`.

### Indexed reader census for `FFFF1C9C`

The pinned `WO65118_ram_byte_bit_xref.tsv` contains **one indexed write and 16 indexed reads** of UWORD `FFFF1C9C`. The read PCs/functions are:

`0x3220C sub_31DAA`; `0x44D84 sub_44CAE`; `0x4B98A sub_4B94E`; `0x4D54C sub_4D33C`; `0x4DB62 sub_4DAB0`; `0x4DFE4 sub_4DDEC`; `0x4E084 sub_4E076`; `0x4FD58 sub_4FBC2`; `0x504BA sub_504B0`; `0x544C0 sub_543CC`; `0x55570 sub_55518`; `0x55814 sub_55518`; `0x5C322 sub_5C2A4`; `0x7EAEE sub_7E8B2`; `0x7F44A sub_7F332`; and `0x7F528 sub_7F332`.

The consequential branches already followed are internal correction/state handling:

- `sub_4DDEC` combines `FFFF1C9C` with ROM/query terms and derives UWORD `FFFF12FA`.
- `sub_504B0/sub_504DE` test derived state and maintain marker byte `FFFF1E9C). The indexed xref shows `FFFF1E9C` read at `0x504F4`, with writes at `0x504F2`, `0x504FC`, and a separate writer at `0x51F06`. It is an internal marker, not an output-register proof.
- `sub_55518` consumes `FFFF12FA` and `FFFF1C9C` in a multi-input aggregation and publishes the `FFFF33CC/FFFF33CE` record descriptor/length.

### Furthest downstream transport evidence

`sub_20DCE` uses the record descriptor/length to gate a block copy. If the runtime copy length is at least `0x18`, it copies the UWORD field `FFFFA360` to `FFFFA338`. WO64835/WO64836 identify `FFFFA360) as `HCAN1_MB12[0][1]_W`, written from the HCAN1 mailbox word at `FFFFDA80`. The `FFFFA338` consumer uses its high byte in the OBD Mode 01 PID-0x32 lookup path (evaporative-system vapor pressure). The runtime copy-length condition is not assumed always true. This is CAN/diagnostic-data staging, not an actuator command.

**Disposition:** the furthest identified path is internal correction/status and record aggregation, with a conditional branch into CAN-mailbox/diagnostic staging. No direct path from this chain to injector, ignition, throttle, engine-cut, or other physical engine-control output is proven. Do not label `FFFF1C9C` a limiter actuator.

## 3. Source domains of `FFFF85A4`, `FFFF85A9`, and `FFFF85AC`

### `FFFF85A4` — fixed-query-255 candidate, not RPM

The eight query/axis rows in `EL19A_85A4_QUERY_CONSTANT_RECONCILIATION_V1.tsv` are raw/fixed-query candidates, superseding their earlier donor-derived RPM labels. The store at `0x34798` writes constant `0xFF` to UBYTE `FFFF85CC); the 40-byte snapshot copy from `FFFF85C4` to `FFFF859C` maps source offset `+8) (`FFFF85CC`) to destination offset `+8) (`FFFF85A4`). The candidate derived from `U16[FFFF85CE] >> 5` is overwritten by an unconditional branch delay-slot value before the store. This supports a constant-255 producer on that path, not universal runtime constancy. Alternate writers, callback execution, and snapshot freshness/order remain open. **Do not apply RPM ×50 or other engineering scaling to `FFFF85A4`.**

### `FFFF85A9` — shifted source word copied into query byte; physical units unresolved

WO65736's bounded direct-writer census finds no direct literal, GBR-relative, indexed, or verified base-register store to `FFFF85A9`. That is not a “no writer” result: the 40-byte `FFFF85C4 → FFFF859C` snapshot copy maps source byte `FFFF85D1` to destination byte `FFFF85A9`.

WO64832 proves the upstream byte formula at `sub_346E0):

`U8[FFFF85D1] = min(U16[FFFF85CE] >> 4, 0xFF)`

Thus `FFFF85A9` is an 8-bit, saturated, shifted query derived from `U16[FFFF85CE]`. The associated characteristic uses the byte as a 4.4-style query/index, but the physical quantity and units of `FFFF85CE` remain unresolved. No RPM, speed, temperature, or voltage conversion is justified.

### `FFFF85AC` — timer-derived snapshot query; physical conversion not established

The earlier four-writer attribution is corrected: three apparent writer sites actually write FFFF8570/FFFF8562. The confirmed FFFF85AC producer is the snapshot-copy path:

1. `sub_69B24` at `0x69B6E` writes FFFF8570, not FFFF85AC (GBR-relative C1 1E, effective +0x3C).
2. `sub_B3864` at `0xB389C/0xB389E` clears FFFF8570/FFFF8562; its event 0x4A60 route is blocked on pinned f501 by ROM[0x87C8].bit7=0.
3. `sub_B38B2` at `0xB38DA/0xB38DE` clears FFFF8562/FFFF8570; its second-phase event is 0x4A80, subject to FFFF3616+6.bit2=0.
4. `sub_20DCE` at 0x20F08 calls `sub_21FFC` with R2=FFFF85C4, R1=FFFF859C and length 0x28; source FFFF85D4 (+0x10) maps to destination FFFF85AC (+0x10). `sub_3470C` stores FFFF85D4 as `U16[FFFF8596] >> 5`.

Callback `loc_3964C` reads UWORD `FFFF85AC`, applies a minimum of `0x20`, and stores to `FFFF13D8`. The confirmed snapshot lineage is timer/counter-derived, but its physical timebase/event identity is unresolved; no RPM conversion is proven. Other dynamic/alternate writers to FFFF85AC are not globally excluded. The earlier provisional 3.125-RPM/count wording remains withdrawn.

**Disposition:** A4 has a path-specific constant-255 candidate; A9 has a proven shifted/saturated source word but unresolved physical units; AC is a timer-derived snapshot query with unresolved hardware timebase and physical units. None is suitable for RPM/VSS semantic promotion.

## 4. First consumers of `0x0F256`, `0x0F33E`, and `0x10A84`

### `0x0F256` — result `FFFF2AC0`, no indexed first reader found

The single target call is `sub_22E10` at `0xA8AC4), with query derived from `U8[FFFF84BA+6]	imes4). Its UBYTE result is stored at `FFFF2150+0x970 = FFFF2AC0` at `0xA8ACE`. A secondary status byte is stored at `FFFF2ABC` (zero unless `FFFF860B.bit7` selects ROM byte `0x8D6F`). The direct xref has no read of either `FFFF2AC0` or `FFFF2ABC`.

**Disposition:** first consumer remains unresolved. The WO90182 no-reader outcome is retained only as a bounded listing/xref negative; dynamic pointer/callback transport is not excluded. No RPM/VSS or actuator semantics are assigned.

### `0x0F33E` — two ECT-keyed calls; internal arithmetic/staging only

Both calls use UBYTE `FFFF84B8` as the query:

- Call `0x4F8C8): return is retained in R12 and used at `0x4FA32` as a multiplicative input to coupled fixed-point arithmetic. It does not produce a standalone downstream RAM scalar at this first consumer.
- Call `0x4FBE0): result is multiplied by UWORD `FFFF134E`, scaled by 100 and shifted right 14, capped to UWORD, and stored at `FFFF1D58` at `0x4FC08`. The same routine reads `FFFF1D58` at `0x4FC8A` and copies it to `FFFF1D5A` at `0x4FC8E); the indexed xref has no additional `FFFF1D5A` reader.

The query is ECT/NTC-derived, not RPM/VSS. `FFFF134E` remains a raw scale coefficient with physical meaning unassigned.

**Disposition:** both first-consumer paths are closed to internal calculation/staging; no physical limiter output is shown.

### `0x10A84` — first call has downstream readers; second call remains a bounded no-reader

The V6 register records two calls: `0x372A8` and `0x767C8`.

- The `0x372A8` call in `sub_3723C` produces the high byte `FFFF857A`. The prior WO90202 “no reader” result is superseded for this call: the current indexed xref identifies reads in the same routine at `0x37696`, `0x37B8E`, and `0x37F5C), plus a separate read in `sub_351C4` at `0x351FA`.
- At `0x37BF8`, `FFFF857A` is used as the raw X query for the selected `0x0A342/0x0A382` map pair (selection by `FFFF85FB.bit7)); it also participates in local difference/state arithmetic and another helper lookup. This is a software query/correction path, not a physical speed unit.
- The `0x767C8` call stores its result to `FFFF1406`. The current indexed RAM xref has no read of `FFFF1406); keep this second call's downstream consumer as a bounded unresolved/negative case.

**Disposition:** the first call's first-consumer path is identified and supersedes the old no-reader note; the second call has no indexed first reader in the current static xref. Neither proves RPM/VSS units or a rev-cut output.

## 5. Bounded conclusion

These residuals now have sharper boundaries, but WO90228 is **not closed**:

- `FFFF84D7`: no indexed reader or resolved computed-index candidate found; arbitrary computed-pointer/callback use remains a limitation.
- `FFFF1302 → FFFF1C9C`: internal correction/status and record/diagnostic transport is traced; no physical engine-control output is proven.
- `FFFF85A4/A9/AC`: producer paths are clarified, but runtime alternate writers/freshness or physical units remain open.
- `0x0F256`: first reader unresolved; `0x0F33E`: internal first consumers only; `0x10A84`: one caller's consumer path found and the other remains bounded no-reader.
- The 43-root data-vector cohort and target-verified VSS/VSL endpoint are still incomplete. No whole-cohort negative or global no-limiter conclusion is supported.

No XML, ROM, calibration, A2L, tool source, or other worker's assigned files/status changed.

## Source pins

- `EVIDENCE/WO65118_ram_byte_bit_xref.tsv` — blob `2665ee62669ddcc141c1f659c0a1d4ac2cdaf423`.
- `EVIDENCE/WO65117_effective_address_dictionary_unresolved.tsv` — blob `6e8a565468845c4f135b2a7e7a41fdb7f0acf051`.
- `EVIDENCE/EL19A_85A4_QUERY_CONSTANT_RECONCILIATION_V1.tsv` — blob `7f9925abd07c54e631310a3510456765b9cae80f`.
- `EVIDENCE/EL19A_QUERY_RAM_PRODUCER_TRACE_V3.md` — blob `9b209a0924e1fa08fecfe28eb915131a75a349f7`.
- `EVIDENCE/EL19A_WO90228_RESIDUAL_TRACE_V2.md` — blob `67f16f9d07d3eb4b0158bf4b4d1f41cd60988800`.
- `EVIDENCE/EL19A_WO90228_MAP_CONSUMER_FOLLOWTHROUGH_V3.md` — blob `5be3ac4f376235fd71d5469b57215b3104ea91d8`.
- `EVIDENCE/EL19A_WO90228_VECTOR_TRACE_V6_43_ROOT_REGISTER.tsv` — blob `36ebae1d811a03b255f8b411599a8c97aeb70f2d`.
- Additional closed source work: WO64832, WO64835/64836, WO65000, WO65044, WO65103, WO65184, WO65638, WO65736, WO90089/90090, WO90182, WO90202.
