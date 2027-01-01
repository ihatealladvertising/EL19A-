# EL19A FFFF8566 cross-reader and TRAPA62 dispatch reconciliation

**Date:** 2026-12-31  
**Target:** Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Disposition:** Additive, read-only evidence reconciliation. No ROM, LST, A2L, XML/XDF, or calibration-value change.

## 1. FFFF8566 has an additional UWORD reader

The corrected RAM xref `EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv` contains three established byte reads from the `FFFF8534` bank:

| PC | Routine | Access |
|---|---|---|
| `0x4707A` | `calculate_state_dependent_correction_1992` | UBYTE read of `FFFF8566` |
| `0x4BC32` | `sub_4B94E` | UBYTE read of `FFFF8566` |
| `0x66240` | `sub_661D6` | UBYTE read of `FFFF8566` |

This is not the complete reader inventory for the address. The separately traced `sub_69B24` path reads **UWORD `FFFF8566`** as a cap for its derived UWORD `FFFF8570`. The producer/consumer report records that:

- `sub_69B24` is called from `loc_69C2A` at `0x69C2C`.
- With `FFFF8CD3.bit7` clear, it derives a candidate from `U32[FFFF2D18]` (arithmetic right shift by five), forms the scaled intermediate, and calls `sub_21AC0` with divisor `0x0AC8`.
- The result is capped by `U16[FFFF8566]` and stored as `U16[FFFF8570]`.
- `FFFF1E4D.bit7` selects either direct copy to `FFFF8572` or smoothing against the previous `FFFF8572` using ROM byte `0x8E22`.
- `loc_69DA4`, referenced by the 122-entry dispatch table at `0x218B8`, consumes `FFFF8572` in subsequent zero/fallback and scaled-division/bound paths.

The previous statement that `sub_69B24` does not read `GBR+0x32` remains correct as a statement about that specific GBR-relative access form. It must not be broadened into a claim that the routine never reads the absolute address `FFFF8566`. The new UWORD cap read is documented separately in `EVIDENCE/EL19A_UNM159_READER_QUERY_AND_BOUND_TRACE_V1.md`, `FINDINGS/records/FND-000062.md`, and `FINDINGS/reconciliations/REC-000063.md`.

**Interpretation limit:** this establishes a further read use, not a producer. The UWORD cap and the UBYTE selector input are distinct access contexts; do not assign physical units or a common semantic label from their shared address alone.

## 2. Callback placement and read ordering

The `sub_20DCE` dispatcher walks 122 four-byte function pointers beginning at ROM `0x2187C`. Its loop loads a pointer, calls it, advances the table pointer by four, decrements the count, and repeats.

| One-based slot | Pointer cell | Target | Relevance |
|---:|---:|---|---|
| 16 | `0x218B8` | `loc_69DA4` | Reads the `FFFF8572` query described above |
| 24 | `0x218D8` | `loc_660CC` | Calls `sub_661D6`; that path reads UBYTE `FFFF8566` at `0x66240` |

Both entries receive one invocation opportunity on each complete 122-entry dispatch pass. The 24th entry's internal threshold processing remains subject to its own branch/state conditions; table membership alone does not prove every internal branch executes on every pass.

### Live source versus snapshot alias

The `sub_20DCE` service sequence clears the release latch and performs the RAM snapshots before it reaches the 122-entry callback loop:

- The `0x60)-byte copy from `FFFF8534` to `FFFF84D4` is the copy call at `0x20EF0`.
- Thus source byte `FFFF8566` (bank offset `+0x32`) is mirrored to `FFFF8506` (snapshot offset `+0x32`).
- The 122-entry callback loop begins at `0x21210`; slot 24's `sub_661D6` read at `0x66240` is a read from the live `FFFF8534` bank, not from the snapshot alias `FFFF8506`.

This separates the callback's selector input from consumers that read the snapshot alias. The existence of the earlier copy does not make the slot-24 read a snapshot read, nor prove that the source byte was freshly written in that pass.

## 3. TRAPA62 readiness latch and repeated dispatch

The selected Path B startup chain is established by the existing WO90278 corrections:

1. The pinned Path B sequence enters `INT_TRAPA62`.
2. `sub_24EA8` copies the descriptor block from ROM `0x16CD0` to RAM beginning at `FFFFB61C`. Since `FFFFB62A = FFFFB61C + 0x0E` and `ROM[0x16CDE..0x16CDF] = 00 00`, the startup seed is `U16[FFFFB62A] = 0`.
3. `sub_259C4` writes IPRF=`0x6FFF`; ATU31/IMI3A priority is 6 before the TRAPA wait is unmasked.
4. `INT_ATU31_IMI3A` increments `U16[FFFFB62A]`. On the increment that reaches `0x000A`, it sets `FFFF8641.bit0` (and bit 4), then resets the counter to zero.
5. `INT_TRAPA62` polls `FFFF8641.bit0`; when set, it calls `sub_20DCE`, then returns to the wait loop.
6. Within `sub_20DCE`, interrupts are masked and `FFFF8641.bit0` is cleared at PC `0x20E0E`. The service then continues through its snapshot/callback work.

Therefore the **first** 122-entry dispatch pass after the Path B startup wait is released by the tenth eligible ATU31 handler invocation. Because the latch is cleared in the service pass and the counter resets at its threshold, the path is not a permanent one-shot readiness latch: later releases can start further dispatch passes when the counter again reaches ten.

This does **not** establish a fixed time interval. ATU31 invocation timing is not converted to milliseconds here, and ATU31 events may accrue while a prior service pass is still executing after interrupts are re-enabled. The safe statement is: each pass is event-gated by the readiness bit; the first release follows the tenth eligible ATU31 invocation, and later pass spacing depends on the event timing relative to the prior service pass.

### Superseded note

`EVIDENCE/EL19A_TRAPA62_SNAPSHOT_FRESHNESS_AND_IAT_RETARD_V1.md` described the bit as a readiness latch for which the reviewed references did not show a clear. The later, more specific PC-level trace in `EVIDENCE/EL19A_WO90232_FFFF85A4_RPM_DOMAIN_RECONCILIATION_V1.md` identifies the clear at `0x20E0E`; that later instruction-level result controls.

## 4. FFFF8566 producer disposition

The additional `sub_69B24` read does not change the writer conclusion:

- The corrected fixed/base-address write xref still contains no write overlapping `FFFF8566`.
- The bounded callback-group and copy-helper audits found no ordinary writer to `FFFF8566`.
- The conditional `0x74` service/loader route can write within the permitted RAM window that includes this address, but no actual descriptor/transaction targeting `FFFF8566` has been observed.
- No ordinary engine-runtime producer, startup seed, engineering unit, knock-event count, knock-strength scale, or ignition-retard unit is established.

Keep `FFFF8566` raw and producer-unresolved. No XML/XDF promotion is justified by this reconciliation.

## 5. Reused evidence

- `EVIDENCE/EL19A_UNM159_READER_QUERY_AND_BOUND_TRACE_V1.md`
- `FINDINGS/records/FND-000062.md`
- `FINDINGS/reconciliations/REC-000063.md`
- `EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv`
- `EVIDENCE/EL19A_FFFF8566_CONDITIONAL_SERVICE_LOADER_WRITE_PATH_2026-12-27.md`
- `EVIDENCE/EL19A_WO90232_FFFF85A4_RPM_DOMAIN_RECONCILIATION_V1.md`
- `EVIDENCE/EL19A_WO90278_FFFFB62A_DESCRIPTOR_COPY_FIRST_USE_CORRECTION_V18.md`
- `EVIDENCE/EL19A_WO90278_PATH_B_ATU31_IPRF_PRIORITY_CORRECTION_V13.md`
- `CONTROL/WO65019.md`, `CONTROL/WO65092.md`, `CONTROL/WO65094.md`, and `CONTROL/WO90278.md`

**Repository impact:** this additive evidence file only. No existing work order status changed; no ROM, LST, XML/XDF, A2L, calibration value, or tool source changed.


## 6. Additional writer capability — Path-B SCI1 command 0x34

A second packet-directed write mechanism must now be included alongside the registered 0x74 service/loader parser. The target-side route is documented in `EVIDENCE/EL19A_PATH_B_SERIAL_INGRESS_AND_COMMAND34_STAGING_TRACE_V2_2026-12-31.md`, `EVIDENCE/EL19A_COMMAND34_STATE5_DISPATCH_AND_CHECKSUM_BOUNDARY_V1_2026-12-31.md`, and `CONTROL/WO90391.md`.

### 6.1 State and receive path

- Path B selects `VBR=0x20004`; SCI1 ERI1/RXI1 vector slots at `0x20334/0x20338` point to `INT_SCI1_RXI1` at `0x2B82C`. Vector presence alone is not receive enable.
- The first explicit SCI1 `RE/RIE` enable is the temporary SCR1 write at `0x2C7A2`, reached through the distinct state-6 `0x80/0x08` path when `FFFF860D.bit5` is clear. The same service routine later clears `RE/RIE` at `0x2C81C`.
- The RXI/ERI handler calls `sub_2B9A4` only when `U32[FFFF8220] != 2`, `U8[FFFF8212] != 6`, and `FFFF82E3.bit3` and `.bit0` are both clear.
- `sub_2B9A4` can stage one accepted byte stream through state 0/1/2/3 buffers. For the `0x34) framing route, state 1 stages the two-byte header at `FFFF8003+`index and state 2 stages the destination/count/payload body at `FFFF8005+`index.

### 6.2 State-5 dispatch and exact destination field

The state-5 route is separate from the state-6 receive-setup branch:

1. `loc_2B380` calls `sub_2B4A4` at `0x2B3F0` unless `U32[FFFF8220] == 2` (that alternative calls `sub_3188C`).
2. `sub_2B4A4` reads state `U32[FFFF821C]`. When state is 3 and `U32[FFFF8220]` is nonzero, it selects local state 5 and calls `sub_2C220`.
3. `sub_2C220` compares `U8[FFFF8003]`; value `0x34` routes to `sub_2C574`. This branch does not require a second-byte `0x83` comparison.
4. `sub_2C574` calls `sub_2BD74` with delay-slot `MOV #0,R4` at `0x2C57E). Therefore the four-byte big-endian destination pointer is read exactly from `FFFF8005..FFFF8008`; the earlier V24 claim that this offset remains caller-inherited is superseded.
5. Count is `U8[FFFF8009]`; payload begins at `FFFF800A). `sub_2BDA6` copies bytes to the supplied destination and `sub_2BDEA` reads them back for comparison. The source-index guard prevents 8-bit wrap of `5+count`, giving a maximum non-wrapping count of 250 bytes.

### 6.3 Implication for FFFF8566

The local `sub_2BDA6` copy helper contains **no destination-region/range check**. Consequently, if the state/receive/session path accepts a command-0x34 buffer whose destination is `0xFFFF8566), a count of at least one can write the selector byte; a count of at least two can populate the UWORD read by `sub_69B24` (bytes `FFFF8566..FFFF8567`). The helper itself does not reject that address.

This establishes a second **conditional generic write capability**, in addition to the registered `0x74` parser. It does not establish an actual write to `FFFF8566`:

- No accepted command-0x34 transaction with destination `FFFF8566` was observed.
- No live ECU receive/session trace or RAM snapshot establishes the command's execution.
- The segmented additive checksum in `sub_2BD18` is framing/integrity validation, not a cryptographic MAC or proof of authorization. Its exact association with a specific destination-bearing command-0x34 transaction remains unproven.
- The state/receive gates and global authorization/session boundary remain unresolved. A missing local destination check is not evidence of unrestricted memory access or a claim about what external requests the ECU accepts.

### 6.4 Updated writer disposition

| Mechanism | Destination coverage | What is proven | What remains unproven |
|---|---|---|---|
| Ordinary fixed/base/indexed CPU stores and audited callback/copy routes | Exact target cell | Bounded store census found no ordinary writer to `FFFF8566` | Unreviewed computed/inherited-pointer paths are not globally excluded |
| Registered service command `0x74` / `sub_1C5C` | `FFFF8500–FFFFBCFF`, includes `FFFF8566` | CRC/range/length-validated packet copy capability; state `0x40` and permission-bit gates | No descriptor/transaction to `FFFF8566` observed |
| Path-B SCI1 state-5 command `0x34` / `sub_2C574 → sub_2BDA6` | Packet-supplied destination pointer; no local range check | Conditional byte-copy capability; destination field, count, payload and state-5 route resolved | No accepted packet, target-specific write, or global authorization proof |

**Revised conclusion:** the producer gap is no longer accurately described as “only the 0x74 route can write this RAM cell.” There are at least two statically proven, conditional packet-directed write capabilities. Neither proves an actual historical write or a normal combustion-control producer. Keep `FFFF8566` and its UWORD cap use raw and producer-unresolved; do not promote a knock, sensor, event-count, or retard-unit label.



## 7. Third conditional writer — command 0x80/0x08 broad RAM zero-fill

The distinct state-6 `0x80/0x08` setup path at `loc_2C634` contains an ordinary CPU longword-fill loop that also writes the `FFFF8566` byte. This is separate from both packet-directed writers.

### 7.1 Branch and gate polarity

- The state-6 command dispatcher checks selector `U8[FFFF8003] == 0x80`, then subcommand `U8[FFFF8004] == 0x08`, and branches to `loc_2C634`.
- `loc_2C634` reads `U8[FFFF860D]` at `0x2C640), tests bit `0x20` at `0x2C642), then executes `BT loc_2C652` at `0x2C644`.
- SH-2 `TST #0x20` sets T when the masked bit is zero; therefore the full setup/zero-fill branch at `loc_2C652` is taken when **`FFFF860D.bit5 is clear`**. When bit 5 is set, execution follows the short response path through `sub_2C6DA` and returns without either broad zero-fill.

This is the same corrected polarity recorded in WO90391 V2's ingress-gate ledger. Do not use the superseded opposite-polarity description from older notes.

### 7.2 Exact first zero-fill interval

In the full branch, the target establishes:
- Start pointer from ROM literal `off_13B00` = `FFFF8478` (loaded at `0x2C684`).
- End-exclusive pointer from ROM literal `off_13B1C` = `FFFFB614` (loaded at `0x2C688`).
- Zero value in R6 at `0x2C68E`.
- Loop at `0x2C690–0x2C698`: `mov.l r6,@r2`, increment R2 by four, compare against the end pointer, and repeat while below end.

The effective write interval is therefore **`[FFFF8478, FFFFB614)`**, with U32 zero stores at four-byte increments. The last longword written starts at `FFFFB610` and covers `FFFFB610..FFFFB613`.

Since:
`FFFF8478 <= FFFF8566 < FFFFB614`,
the longword beginning at `FFFF8564` is included and writes zero to byte `FFFF8566` (and its adjacent bytes) when this branch executes.

The same routine performs a second, separate zero-fill over `[FFFF1000, FFFF3B86)`; that second interval does not reach `FFFF8566` and is not the basis for this finding.

### 7.3 Meaning and reachability limit

This is a target-code writer with an exact destination span and zero value. Its execution is conditional on the state-6 `0x80/0x08` command route and `FFFF860D.bit5 == 0`. It is not evidence that the ECU takes that route during ordinary engine operation, and no live ECU trace of the branch was observed.

This broad clear changes the producer disposition materially: a runtime initialization/reinitialization path can set `FFFF8566=0` without a packet supplying the address. It does **not** identify a normal continuously updating engine-control producer or establish the byte's physical semantics.

## 8. Revised writer inventory

There are now three distinct conditional mutator routes in the static target evidence:

| Mechanism | Effective destination behavior | Target-specific result |
|---|---|---|
| State-6 command `0x80/0x08`, full setup, `FFFF860D.bit5 == 0` | Longword zero-fill of `[FFFF8478, FFFFB614)`; includes the longword `FFFF8564..FFFF8567` and therefore `FFFF8566` | Direct conditional zero writer; no live execution observed |
| State-5 command `0x34` | Packet-supplied destination from `FFFF8005..FFFF8008`, count at `FFFF8009`, payload at `FFFF800A`; no local destination range check | Conditional packet-directed byte writer; no accepted target-specific packet observed |
| Registered service command `0x74` | CRC-validated descriptor copy within `[FFFF8500, FFFFBD00)` | Conditional packet-directed byte writer; no descriptor to `FFFF8566` observed |

**Updated conclusion:** the address is no longer accurately described as having only packet-directed write capabilities, nor as having no ordinary in-ROM initialization writer. The pinned firmware contains a conditional broad zero-fill that covers it, plus two separate destination-addressed copy mechanisms that can write it under their own gates. What remains unresolved is which path, if any, actually writes the byte on a given ECU/drive cycle, whether either packet route ever targets it, and whether any separate normal runtime producer updates it during engine operation.

Keep `FFFF8566` raw. The new writer evidence does not prove knock strength, an event counter, sensor amplitude, retard degrees, or any other physical engineering unit.



## 9. Related message path is pointer-as-source, not a fourth writer

The other call-graph reference to `sub_2BD74` / message-copy helpers must be kept separate from the state-5 command-`0x34` destination writer.

In the `sub_2CCF6` path:
- At `0x2CD58–0x2CD60`, the code uses `R4=1` and reads a type/width byte from `U8[FFFF8005]`.
- It calls `sub_2BD74` at `0x2CD64`; this builds a pointer from the four-byte field beginning at `FFFF8005+1 = FFFF8006`.
- For recognized widths `1`, `2`, or `4`, the path calls `sub_2CD94` at `0x2CD88`, passing the parsed pointer in R4 and width in R5.
- `sub_2CD94` saves that pointer in R13, sets GBR to `FFFF810A`, and calls `message_buffer_copy` at `0x2CDBE` with R4=R13 (source pointer), R5=3 (destination offset into the message buffer), and R6=R14 (width).
- The copy helper's actual loop reads from `@R4+` and stores to `FFFF810A + index`. It therefore copies **from** the pointer-supplied address **into** the internal outgoing message buffer; it does not store to the supplied pointer.

This is a separate conditional pointer-read/reporting path, not another arbitrary RAM write. It may be relevant to how the ECU can return selected memory bytes, but the transaction/session conditions and actual use to read `FFFF8566` have not been observed. Do not count this source-pointer use as a fourth writer or conflate it with `sub_2C574 → sub_2BDA6`, where the packet-supplied pointer is the destination.


## 10. 2026-12-31 writer-reachability and SCI1 gate correction

The subsequent cross-gate review corrects the earlier unresolved/negative statements about the state-6 gate and E3 parser flags. The detailed instruction-level reconciliation is in [FFFF8566 writer reachability and SCI1 ingress gate reconciliation V1](EL19A_FFFF8566_WRITER_REACHABILITY_AND_SCI1_INGRESS_GATES_V1_2026-12-31.md).

Key corrections:
- `FFFF860D.bit5` has an ordinary producer: `update_state_2F14_and_status_bits` is callback slot 3 (one-based) in the `sub_20DCE` table. It sets bit5 for selected state classes 2/3/4 and clears it for the other selected classes. The state-6 `0x80/0x08` full fill is entered when bit5 is clear.
- The full fill spans `[FFFF8478, FFFFB614)`, so it resets `FFFF8212`, `FFFF821C`, `FFFF8220`, `FFFF82E3`, and `FFFF860D`, among other RAM. It is a parser/communication reinitialization path, not evidence of a normal continuous `FFFF8566` engine producer.
- SCI1 RXI1 calls `sub_2B9A4` only when `U32[FFFF8220] != 2`, `U8[FFFF8212] != 6`, and **E3.bit3 and E3.bit0 are both clear**. The prior work-order interpretation that both bits must be set was inverted by the TST/BF instruction semantics and is superseded.
- `sub_2B792` and `sub_2DE1C` do set E3.bit3 in conditional control/service paths, but bit3=1 inhibits/skips the parser; R4=0 in `sub_2B792` clears it. `sub_2B88A` has qualified E3.bit0 clear paths. No ordinary direct bit0 0-to-1 writer was identified, but the broad setup fill initializes E3 to zero, the permissive value.
- The state-5 command-`0x34` destination-copy route is structurally reachable after this parser reset, but no accepted frame or actual destination `FFFF8566` is observed.

This supersedes the earlier E3 gate polarity and "no bit3 setter" notes in the WO90391 history. Keep the three conditional writer mechanisms, keep `FFFF8566` raw, and retain the live-execution/transaction boundary as unresolved.
