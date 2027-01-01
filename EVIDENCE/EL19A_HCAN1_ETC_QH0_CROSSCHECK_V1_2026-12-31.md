# EL19A HCAN1 ↔ ETC/QH0 Cross-Check V1 — 2026-12-31

**Disposition:** RECORD_ONLY / bounded static cross-check.  
**Target:** stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Pinned annotated LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Executive result

The reviewed HCAN1 transmit and receive paths do **not establish a command path from the traced ETC/QH0/TVO state into an external throttle controller**. Nor does the reviewed receive/parser path establish a CAN-originated write to the identified ETC/QH0 state.

This is a bounded result, not a global statement that CAN is unrelated to ETC. The transmit-service dispatcher, non-null receive parsers beyond the few decoded IDs, computed-pointer aliases, and any external controller/peer semantics are not all resolved. No live CAN traffic or physical interface was tested.

## 2. ETC/QH0 state used as search anchors

The cross-check reused the already reconciled target-side state path rather than rediscovering it:

- QH0 inverse-model branch: `FFFF1640/FFFF164C/FFFF1D72/FFFF1614/FFFF161A`.
- F3D6/F3DE TVO-limit calculations: staged results `FFFF33EA` and `FFFF2C92`, derived from the paired 8-point curves and their separate clamps.
- Airflow/throttle-conditioning branch: `FFFF1840 → FFFF1810`; `FFFF1820` is the prior filtered sample used by the MAF lead-lag/derivative calculation, not a proven throttle-position feedback word.
- The existing target-side ETC report stops at internal state/monitor consumers. It does not identify a motor PWM, H-bridge register, unique external command frame, output pin, driver input, blade angle, or actuator polarity.

These are software state anchors only; no new physical units or actuator identities are assigned here.

## 3. Transmit-side checks

### 3.1 MB28 fixed transmit helper

The bounded mailbox evidence identifies MB28 as the active transmit mailbox in the inspected mailbox subset. The helper `sub_B5580`:

- sets the MB28 identifier/control word to `0x7E80` (standard-ID candidate `0x7E8`) and DLC 8;
- copies eight bytes from `FFFF3DD0–FFFF3DD7` to MB28 data `FFFFDC88–FFFFDC8F`;
- requests transmission through TXPR1 bit `0x1000` under its state/argument gates.

The byte-producer audit for `FFFF3DD0–FFFF3DD7` attributes the observed payload construction to protocol/header bytes, local CAN protocol state (including `FFFF3B8E`), constants, and zero-fill/template operations. It found no exact or fully explained transformed relationship from those eight bytes to the named OBD/Consult diagnostic source fields or to the QH0/TVO anchors above. It is therefore a transport/protocol staging buffer in this evidence, not a demonstrated stream of engine torque/throttle signals.

A separate interrupt-side response path writes the response-shaped bytes `03 71 81 01 00 00 00 00` after matching `03 31 81 01`. Keep this response builder distinct from the `FFFF3DD0` producer family even though the transmit helper/reporting context uses MB28. This is evidence of a diagnostic/service-shaped response path, not a proven ETC command.

### 3.2 Service-record transmit dispatcher

`sub_AFE5A` walks 30 records rooted at `FFFF9A66` and writes HCAN1 TX priority/request registers `FFFFD820/FFFFD822`. This proves controller transmit-request mechanics. The record-to-message mapping, message ID, payload, peer, and any relation to the ETC/QH0 state remain unresolved. It must not be conflated with the MB28 `sub_B5580` buffer-copy path or treated as proof that every service record is an engine-control command.

### 3.3 Address-pair cross-check

The bounded repository/code-evidence search for direct pairings between the listed ETC/QH0 state anchors and the known HCAN1 request/payload locations found no concrete instruction-level join. In particular, no established route was found from those anchors to:

- TX request registers `FFFFD820/FFFFD822`;
- MB28 source buffer `FFFF3DD0–FFFF3DD7`;
- MB28 hardware payload `FFFFDC88–FFFFDC8F`.

This search is a cross-check against the current indexed evidence and direct address-pair references. It is **not** a proof that no computed-pointer, shared-structure, callback, or off-chip route exists.

## 4. Receive-side checks

The known HCAN1 receive ISR `INT_HCAN1_RM1` services mailboxes 30, 29, and 27.

- MB30/MB27 route through `sub_B5392`, which validates the frame and stages seven bytes at `FFFF3DBC–FFFF3DC2`, with adjacent parser state at `FFFF3DB2/FFFF3DAC`.
- MB29 routes through `sub_B437E`; simple frames are copied to `FFFF3BA4–FFFF3BAA`, while segmented data is reassembled in the CAN-local `FFFF3Bxx` area.
- The first byte of the selected application buffer is mapped through ROM table `0x165F0`. Separate parser and final-callback pointer arrays exist at `0x163BC) and `0x163C0) with 24-byte stride.
- In the final-callback array, only IDs 0 and 8 have non-null pointers: ID 0 to `0xB54B8`, and ID 8 to `sub_B86C0`. The detailed trace additionally resolves parser ID 0, ID 8 and the ID 0x0E state-preparation path. These lead to event/status handling or watchdog/timer/exception-control behavior, not to a proven ETC command sink.

The seven-byte receive staging area has not been exhaustively joined to every later consumer for all parser IDs. The current receive trace also does not establish that the reviewed frames carry a QH0/TVO quantity or write any of the identified ETC/QH0 anchors. No accepted live CAN frame, actual callback execution, or external peer identity is established.

## 5. Separate service-selector path — remaining interface lead

`sub_B0A5C` is a separate selector/payload decoder. It reads `FFFF2F5C` (selector) and `FFFF2F5D` (byte payload), then writes selected byte fields in the `FFFF9916` source-state block. Recorded selectors include `0x20/0x21/0x30/0x31/0x32/0x40/0x41/0x42`, which address offsets `+0x09` through `+0x10`.

The upstream producer/transport for `FFFF2F5C/FFFF2F5D` and its relationship to HCAN1 are unresolved. This path should remain separate from the ADC/task-derived `FFFF992E → FFFF9878 → pedal-progression/blend → FFFF1000` normal-control bridge. In particular, the existence of selector writes into `FFFF9916` does not demonstrate an HCAN1-to-APS/QH0 path.

**One-hop caller resolution (added 2026-12-31):** the two direct callers stage both bytes before calling `sub_B0A5C`:

- `sub_B0C1A` at `0xB0E34`: derives GBR=`FFFF2F00`; reads selector from `FFFF2FCB+6 = FFFF2FD1`, writes it to `FFFF2F5C`; reads payload from `FFFF2FCB+7 = FFFF2FD2`; calls `sub_B0A5C`; the `0xB0E36` delay-slot store writes that payload to `FFFF2F5D` before entering the callee.
- `sub_B1D56` at `0xB1D7E`: reads selector from `FFFF2FCB+1 = FFFF2FCC`, writes it to `FFFF2F5C`; reads payload from `FFFF2FCB+2 = FFFF2FCD`; calls `sub_B0A5C`; the `0xB1D80` delay-slot store writes that payload to `FFFF2F5D` before entering the callee.

Both are direct children of the `call_sub_B0850` service-record dispatcher in the direct-call summary. This establishes the local selector/payload staging chain, but **does not** establish who populated `FFFF2FCB–FFFF2FD2`, whether those bytes originated from HCAN1 or SCI, or whether their selector values describe engine control. The upstream source-buffer writer/ingress remains the next boundary. Do not infer CAN ownership from the Z20 code region alone.

## 6. Disposition

| Question | Result |
|---|---|
| Does the known MB28 transmit payload carry identified QH0/TVO state? | **Not demonstrated; bounded payload provenance instead supports protocol/header/state data.** |
| Does the 30-record TX request loop map an ETC command frame? | **Unresolved.** Request registers are proven; record/message semantics are not. |
| Does the decoded HCAN1 receive/callback path write identified ETC/QH0 state? | **Not demonstrated in the decoded routes.** |
| Is HCAN1 globally excluded as an external throttle-controller interface? | **No.** The message/peer mapping and remaining ingress/indirect paths are incomplete. |
| Is a physical ETC actuator endpoint established elsewhere in the ROM? | **No.** Existing target-side boundary remains internal software state/monitor logic. |


## 7. Addendum — selector/payload caller staging resolved

The common dispatcher context is now resolved one level further. `call_sub_B0850` reads a 30-entry, four-byte-stride record list rooted at `FFFF9A66`. For each active record it forms a 16-bit handler key from record bytes +2/+3 and dispatches:
- key `0x4A20` → `sub_B0C1A` (branch/call at `0xB0484`); this handler later stages `FFFF2FD1/D2` for `sub_B0A5C`;
- key `0xAC00` → `sub_B1D56` (branch/call at `0xB036E`); this handler stages `FFFF2FCC/CD` for `sub_B0A5C`.

The dispatcher first calls `sub_B0850`. Its inspected body uses the same `FFFF2F00` workspace base but updates a different set of state fields (including several `FFFF9916` offsets and workspace offsets such as `+0xA0/+0xA4/+0xAA–+0xAD); it does not populate either of the two selector/payload source pairs in the inspected body. Therefore, the new evidence confirms a **service-record-key → local service-handler → selector/payload application** chain. It still does not show where `FFFF2FCC/CD` or `FFFF2FD1/D2` are filled before the handlers run, and it does not identify the service peer or transport. Do not label either key as a CAN service, diagnostic command, or throttle control without that missing producer/protocol evidence.

The annotated listing readback confirms both call paths and the SH-2 delay-slot order described above. The calls are therefore not using stale values already resident in `FFFF2F5C/FFFF2F5D`: each path copies a source selector and payload from its own two-byte window in the local `FFFF2F00` workspace immediately before calling `sub_B0A5C`.

The source bytes are:
- first path: selector `FFFF2FD1`, payload `FFFF2FD2`;
- second path: selector `FFFF2FCC`, payload `FFFF2FCD`.

The source of those bytes is not closed by this hop. In particular, the HCAN1 receive path previously traced into `FFFF3Bxx/FFFF3Dxx` has not been joined to these `FFFF2Fxx` source windows. This tightens the remaining question from “who supplies `FFFF2F5C/5D`?” to “who populates `FFFF2FCC/D` and `FFFF2FD1/D2`, and under what service-dispatch context?” It does not change the report's main disposition: no QH0/TVO-to-HCAN transmit path or HCAN-to-QH0 write is demonstrated.


## 8. Addendum — targeted source-window writer audit (2027-01-01)

**Scope:** exact source bytes consumed by the two service-selector handlers. This is a bounded static writer audit against the pinned stock listing, not a whole-program proof for unmodeled DMA or arbitrary runtime pointers.

### 8.1 Target bytes

| Handler | Role | Source address | Workspace offset |
|---|---|---:|---:|
| `sub_B1D56` / key `0xAC00` | selector | `FFFF2FCC` | `0x0CC` |
| `sub_B1D56` / key `0xAC00` | payload | `FFFF2FCD` | `0x0CD` |
| `sub_B0C1A` / key `0x4A20` | selector | `FFFF2FD1` | `0x0D1` |
| `sub_B0C1A` / key `0x4A20` | payload | `FFFF2FD2` | `0x0D2` |

### 8.2 Corrected direct effective-address census

The opcode-validated global RAM cross-reference `WO65803_ram_byte_bit_xref_corrected.tsv` contains 22,308 preserved rows. Filtering the corrected effective address and access width for any read/write span covering the four addresses above returned **zero rows**. This result applies to accesses whose effective address was reconstructed by that index; it does not include the manually resolved base-plus-index loads in `sub_B0C1A`/`sub_B1D56` or prove that all pointer-indirect operations are resolvable.

### 8.3 All 397 indexed stores through the `FFFF2F00` workspace base

The unresolved WO65118 RAM xref contains 397 indexed MOV store sites annotated with base `FFFF2F00`. Every site's effective index was recovered from the pinned listing for this check:

- 383 sites had a directly recoverable immediate/literal-derived index.
- The remaining 14 were resolved from byte-extension, shift, or delay-slot/local def-use context.
- Across the 397 stores, recovered indices range from `0x02A` to `0x46C`.
- Each store's width was included in the overlap test. **No effective write span intersects offsets `0x0CC–0x0D2`.**

This closes that particular indexed-store population. It does not close arbitrary pointer-indirect writes whose base is not statically identified as `FFFF2F00`.

### 8.4 Block-copy and generic-copy routes

The pinned callsite review of generic byte-copy helper `sub_2245C` covers all **91 direct calls across 10 caller functions**. Their reconstructed destinations are stack scratch, or other explicit RAM regions (including `FFFF35xx`, `FFFF84xx–FFFF86xx`, `FFFF98xx/FFFF99xx`, `FFFFAxxx`, and service/monitor buffers); no call has a destination span covering the four source bytes.

The remaining known copy routes were cross-checked against their callsite evidence:

- `message_buffer_copy` writes into its separate `FFFF810A + index` output buffer; the reviewed callers supply byte-sized or small output indices. It is not a writer into the `FFFF2Fxx` source window.
- The prior `WO90271` audit checked all direct callsites of `memory_copy_bytes`, `sub_21FFC`, `copy_longwords_by_size`, and the data-driven `sub_22008`. Their reviewed destination intervals do not overlap `FFFF2FCC–FFFF2FD2`.
- `sub_A7D60` contains a superficially similar `+0xCB` indexed store, but its base is `R14=FFFF371E`; the destination is `FFFF37E9`, not this workspace.
- The `0x3CC` access in `sub_B804E` uses base `FFFF2F00`, giving `FFFF32CC`, not `FFFF2FCC`. The apparent string/offset match is not the target byte.
- The `0xCB` argument passed to `sub_224EC` in the reviewed call family is a status-record selector argument, not a 203-byte memory-copy length.

### 8.5 Result and remaining boundary

**No writer for `FFFF2FCC`, `FFFF2FCD`, `FFFF2FD1`, or `FFFF2FD2` was identified** in the corrected fixed-effective-address rows, the 397 resolved `FFFF2F00`-based indexed stores, or the reviewed generic/block-copy callsites.

The only proven uses in the service-selector chain remain the reads in `sub_B1D56` and `sub_B0C1A`, immediately before staging those values into `FFFF2F5C/5D` for `sub_B0A5C`. The four bytes' producer, initialization/retention behavior, and transport origin remain unresolved. A dynamically computed pointer whose base is not represented in the checked populations, a DMA/peripheral write, or an unrecognized copy/restore path is not excluded.

**Disposition:** no evidence presently supports assigning these bytes to HCAN1, SCI, ETC, QH0, or an engine-control command. Treat the interface as a local service-selector path with an unproven upstream source.

## 9. Non-changes and reuse

Reused without repeating the underlying work:

- `EVIDENCE/EL19A_ETC_QH0_SELECTOR_AND_OUTPUT_BOUNDARY_V1_2026-12-31.md`
- `EVIDENCE/EL19A_HCAN1_CALLBACK_TABLE_INDEX_AND_HANDLER_TRACE_V1_2026-12-31.md`
- `EVIDENCE/ROM_CARTOGRAPHY_2026-12-29/EL19A_Z20_SERVICE_RECORD_TO_HCAN1_DRILLDOWN_2026-12-29.md`
- `EVIDENCE/ROM_CARTOGRAPHY_2026-12-29/EL19A_Z21_PAYLOAD_STAGING_TO_CONSUMER_DRILLDOWN_2026-12-29.md`
- `CONTROL/ARCHIVE/2026-12-13/WO65108.md` and `WO65260.md`
- `EVIDENCE/EL19A_ROM_CARTOGRAPHY_V12_FFFF9916_SOURCE_BLOCK_TRACE_2026-12-26.md)

No ROM bytes, live ECU contents, calibration cells, V23/V24 XML, XDF, axes, scalings, patcher, or live descriptor manifest were changed. No live bus capture, vehicle test, or physical hardware manipulation was performed. This is documentation/evidence only.


## 10. Dynamic packet-copy writer and service-source-window reachability (2027-01-01)

The Section 8 negative remains valid only for its enumerated fixed-effective-address, FFFF2F00-indexed-store, and reviewed explicit-destination copy populations. A separate packet-directed writer is now identified: `sub_2BDA6`, called by Path-B State-5 handlers `sub_2C574` (selector `0x34`) and `loc_2CE04` (selector `0x80` / subcommand `0x19`). Its destination pointer is reconstructed from receive-buffer bytes and is not locally range-checked; both callers set source offset R5=5, which means its first payload byte is `FFFF800A` (base `FFFF8005` plus index 5).

The latest controlling `CONTROL/WO90391.md` corrections establish a conditional phase-zero State-4 → State-3 → State-5 route. The RXI1 parser can stage a new frame while outer state is 4; phase-zero selector `0x34` uses a one-byte header and can reach `sub_2C574`, while selector `0x80` has a phase-independent two-byte header and subcommand `0x19` reaches `loc_2CE04`. Accordingly, a `0x34` packet with destination `FFFF2FCC` and count 7 can populate `FFFF2FCC..FFFF2FD2` in one contiguous copy; two `0x80/0x19` operations of length 2 can target the pairs at `FFFF2FCC/CD` and `FFFF2FD1/D2` without writing the intervening bytes.

This closes the static computed-destination writer capability for the four source bytes. It does **not** prove an accepted SCI1 frame, runtime copy, or that the record handlers subsequently consume the packet-populated values. The source-byte transport/origin and any HCAN1/ETC/QH0 semantics remain unassigned. Full trace and exact packet layouts: [service-selector source-byte packet-copy reachability V1](EL19A_SERVICE_SELECTOR_SOURCE_BYTES_PACKET_COPY_REACHABILITY_V1_2027-01-01.md). The phase-zero E0.bit6 packet example is separately reconciled in [Path-B first-seed V4](EL19A_PATH_B_FIRST_SEED_PHASE_ZERO_0X80_0X19_COPY_CANDIDATE_V4_2027-01-01.md). RECORD_ONLY; no ROM/calibration/XML/XDF/live changes.

