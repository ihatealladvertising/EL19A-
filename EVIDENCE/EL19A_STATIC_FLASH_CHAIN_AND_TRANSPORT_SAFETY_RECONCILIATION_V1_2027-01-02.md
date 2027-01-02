# EL19A Static Flash Chain and Transport Safety Reconciliation — V1 (2027-01-02)

**Disposition:** RECORD_ONLY — offline static reconciliation.  
**Target:** stock `VERSA f501.bin`, 1 MiB, FID `8CMCKRN5`, SH7058/SH705822N.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Annotated LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.  
**Controlling open work:** `CONTROL/WO90391.md`.  
**Related closed evidence:** WO90382 (bounded direct invocation search), WO90387 (flash protection static closure), WO65062 (descriptor callback and buffer path), WO65063 (VBR/vector context).

> No ECU connection, J2534 DLL load, request transmission, pin probing, RAM/SFR read, flash command, or hardware operation was performed for this report. The user's current instruction is static record work only. The historical G1 wording in M6 Addendum V2 is not treated as authorization to perform live checks in this task.

---

## 1. Executive result

The stock f501 target contains several **separate, conditional write/dispatch capabilities**, but the currently published static evidence still does not prove a complete end-to-end flash transaction.

The important separation is:

1. **Path-B SCI1 packet copy:** `sub_2C574 → sub_2BD74 → sub_2BDA6` can copy packet-supplied bytes to a packet-supplied RAM destination. The local copy helper has no destination-region whitelist. This is a generic RAM-copy capability, not a demonstrated flash operation.
2. **HCAN1 descriptor callback copy:** `sub_36A6 → sub_3458 → loc_1D64 → sub_1C5C` can copy a validated descriptor payload into `FFFF8500–FFFFBD00`, a range that includes `FFFF85FC`. Its best traced HCAN1 mailbox producer refreshes only seven bytes per accepted frame, enough for a one-byte payload record but not evidence of a complete four-byte vector or a flash-kernel image in one refresh.
3. **Flash primitive:** `0x4B34` configures the SH7058 flash controller and calls RAM-resident entries at `FFFF1820` (Init) and `FFFF1810` (Erase/Program). The entry code is not resident in the stock ROM image and its provider remains unresolved.
4. **Custom trap route:** the `loc_154E` path has separate state gates, switches VBR to `FFFF8504`, and executes `TRAPA #0x3E`, which uses vector slot `FFFF85FC`. A complete valid four-byte handler pointer at that slot and a dynamic handler-to-`0x4B34` call remain unproven.

These branches must not be joined as if one accepted transaction had been observed. Each is a static capability with its own state, data, authorization and execution requirements.

## 2. Protocol namespace correction

Hexadecimal command values are not globally meaningful. The source interface, parser and buffer must accompany every command label.

| Context | Byte/value | Established interpretation | Must not be confused with |
|---|---:|---|---|
| HCAN1 source-buffer selector | `0x27` | Maps through `0x165F0` to parser ID 8 | UDS SecurityAccess or boot-mode programming-unit inquiry |
| CAN UDS dispatcher | `0x27` | SecurityAccess handler path | HCAN1 parser ID 8 |
| SH7058 SCI boot protocol | `H'27` | Programming-unit inquiry | Either application-level `0x27` |
| Path-B SCI1 command buffer | `0x34` at `FFFF8003` | State-5 dispatch to generic `sub_2C574` copy helper | Standard UDS RequestDownload or the HCAN1 descriptor selector |
| HCAN1 descriptor buffer | `P[0]=0x34` | Translation table `0x4E2C` selects callback-table record 4 / `loc_1D64` | Path-B SCI1 command `0x34` |
| Internal loader registration | `0x74` | Registration/header associated with `loc_1D64` | A proven standard UDS service transaction |
| Internal custom-trap route | `0x71` | Separate state-gated `TRAPA #0x3E` service path | Standard UDS SID `0x71` without further protocol proof |
| SH7058 SCI boot protocol | `H'40` | Transition to programming/erasing state; destructive | A harmless identity or inquiry request |

The standard CAN UDS path, Path-B SCI1 message parser, HCAN1 mailbox/descriptor callback system, internal loader registration table, and SH7058 on-chip boot protocol are separate namespaces. A shared byte value does not establish shared framing or shared semantics.

## 3. Path-B SCI1 generic RAM-copy capability

The latest controlling Path-B trace establishes the command-buffer fields used by the state-5 `0x34` arm:

| RAM | Meaning |
|---|---|
| `FFFF8003` | Command selector; `0x34` selects `sub_2C574` |
| `FFFF8004` | Second header byte; this call path does not compare it with `0x83` |
| `FFFF8005..FFFF8008` | Big-endian packet-supplied destination pointer |
| `FFFF8009` | Copy count |
| `FFFF800A..` | Copy payload |

The call delay slot at `0x2C57E` sets the pointer-helper offset to zero. `sub_2BD74` therefore assembles the pointer from `FFFF8005..FFFF8008`. `sub_2BDA6` copies from `FFFF800A` to that supplied destination and performs a readback comparison. Its source-index guard rejects wraparound; the maximum non-wrapping count is 250 bytes. The helper itself does not impose a destination-region whitelist.

This is a **conditional packet-directed RAM-copy capability**. It means that destinations such as `FFFF1810`, `FFFF1820`, or `FFFF83D3` are address candidates for a qualifying packet; it does not establish that such a packet was received, authorized, or accepted, that those writes occurred, or that the resulting bytes were valid executable code.

The later WO90391 corrections establish a phase-zero State-4 → State-3 → State-5 route and identify the SCI1 framing-error ISR as the first static setter of `FFFF82E0.bit6`. Those corrections supersede earlier V2 interpretations. They still do not provide a live packet or a flash handoff.

**Critical separation:** the `sub_2BDA6` helper does not configure FTDAR, invoke `0x4B34`, or prove a flash-controller operation. No dynamic call edge from this copy handler to `0x4B34` is established.

## 4. HCAN1 descriptor callback and bounded loader-copy path

### 4.1 Static dispatch and packet layout

The descriptor callback path uses a different buffer and table:

- `sub_36A6` calls `sub_3458` with selector 1 (buffer pointer `FFFF8234`) and selector 0 (buffer pointer `FFFF801C`).
- The first byte `P[0]` is translated through ROM table `0x4E2C`. Within the audited `0x00..0x3F` domain, `P[0]=0x34` maps to callback index 4.
- Record index 4 has the callback pointer at ROM `0x4DF0`, resolving to `loc_1D64`.
- Before the indirect call, the dispatcher increments the pointer by one. The callback receives `R4=P+1`, not `P`.
- The parser marker therefore requires original `P[1]=0x80`.

The original-buffer layout on the `sub_1C5C` copy path is:

| Original buffer offset | Role |
|---:|---|
| `P+0` | `0x34` callback selector |
| `P+1` | `0x80` parser marker |
| `P+2..P+4` | Three destination bytes; the high address byte is fixed to `0xFF` |
| `P+5` | Payload length |
| `P+6..` | Payload bytes |

The parser checks the marker, validates its request checksum/CRC (including the documented `0xF0B8` residue), requires a nonzero length no greater than `0x30`, and validates the destination start and end within `FFFF8500–FFFFBD00`. It then performs the byte copy. This destination window includes `FFFF85FC`.

### 4.2 What the traced HCAN1 producer actually supplies

The bounded HCAN1 receive trace identifies `loc_4304` as reading an eight-byte mailbox frame to a stack buffer. On its qualified path, `sub_3DDE` skips the first frame byte and copies exactly seven bytes, `SP+1..SP+7`, to `FFFF8234..FFFF823A`.

That is a concrete static producer for seven fresh bytes at `FFFF8234`, conditional on the receive/status gates. It is **not** a 48-byte payload source.

For a descriptor record with `P[0..6]`, those seven bytes include the six-byte selector/marker/destination/length header plus **one** fresh payload byte at `P[6]`. The parser's maximum length of `0x30` is a parser limit, not proof that this one mailbox refresh supplies 48 fresh payload bytes. For a multi-byte payload, later source bytes are not established by this particular seven-byte copy. They may be supplied by another producer, another message, or retained buffer contents; none is promoted here.

A one-byte copy is within the demonstrated seven-byte record capacity. Repeated one-byte updates could in principle alter multiple target bytes over multiple accepted records, but no such sequence, timing, descriptor stream or completed four-byte vector installation is observed. The direct producer for the alternate `FFFF801C` buffer and any complete multi-record assembly remain unresolved.

### 4.3 Transient state gate

`loc_1D64` reaches `sub_1C5C` only when `sub_33FE` returns `0x40`. The return is `floor(UWORD[FFFF8230]/128)`, so the required word range is `0x2000..0x207F`.

The static state writer is also known:

- `loc_3F44` reads the command/state byte at `FFFF821C`.
- Value `0xFA` reaches `loc_4004`.
- If the current quotient is 4 (word range `0x0200..0x027F`), `sub_3E54(R4=0x40)` replaces the upper state field and sets the quotient to `0x40`.
- On timer expiry, `sub_3E90` resets the quotient to 1 before the subsequent selector-buffer callbacks in that service invocation.

Thus the gate is transient and has a verified static setter/reset path. The source of a live `0xFA` status byte, the actual sequence that leaves q at `0x40` during the callback, and any associated record remain unobserved.

### 4.4 Vector interrupt caveat

The ROM vector-table entry at offset `0x398` points to `loc_4304`, but the application can move VBR to `FFFF8504`. Under that VBR the corresponding RAM vector slot is `FFFF889C`. The post-relocation contents and runtime use of that slot are not established by the ROM vector entry alone. Do not treat the HCAN1 mailbox-to-buffer path as a demonstrated live interrupt route in every service/VBR context.

## 5. Custom TRAPA vector and flash primitive are separate

The `loc_154E` service path has its own prerequisites:

- `UWORD[FFFF8230]` quotient equals `0x40` (same word range `0x2000..0x207F`);
- `U8[FFFF83D3] == 2`;
- the routine loads VBR from `FFFF8504` and executes `TRAPA #0x3E`.

With that VBR, the trap uses vector slot `FFFF85FC`. The complete four-byte pointer at that slot is not statically established. The `sub_1C5C` descriptor copy has a permitted RAM range that includes `FFFF85FC`, but permitted range is not proof of a descriptor to that address or a completed pointer write.

The normal identified software writers for `FFFF83D3` produce 0 or 1; the value 2 remains unexplained by ordinary target writers. The separate Path-B generic `sub_2BDA6` copy is a conditional external/service writer candidate because it accepts a packet-supplied destination, but no accepted packet writing value 2 to `FFFF83D3` is observed.

The flash primitive at ROM `0x4B34` configures the SH7058 flash controller (FTDAR base `FFFFE800`) and calls RAM entrypoints:

- `FFFF1820`: Init;
- `FFFF1810`: Erase/Program.

The range `FFFF1800..FFFF1848` is undefined/reserved RAM in the pinned application listing; the code bytes are not contained in stock f501. A bounded search found no `movca.l`, no ordinary fixed copy/fill provider for those entries, and no direct application call to `0x4B34`. Path-B's generic packet-copy helper could conditionally target those RAM addresses, but no accepted payload, valid kernel contents, dynamic execution, or call to `0x4B34` is established.

**Current chain status:** generic RAM-copy capability — proven statically; valid kernel provisioning — unresolved; complete `FFFF85FC` pointer — unresolved; custom handler execution — unresolved; dynamic handler-to-`0x4B34` call — unresolved; actual flash operation — not established.

## 6. Renesas SH7058 boot-mode recovery applicability

The official Renesas SH7058 hardware manual identifies boot mode as a hardware-selected MCU operating mode based on `FWE` and `MD2..MD0`, with a required `PVCC1` voltage range for each permitted mode. For example, Mode 4 is boot mode with `FWE=1, MD2=1, MD1=0, MD0=0` and `PVCC1=3.3 V ±0.3 V`; Mode 5 is also boot mode with `MD0=1` and `PVCC1=5.0 V ±0.5 V`. Renesas says only the listed combinations should be used and mode pins must not be changed during operation. See [SH7058 hardware manual, §4.1, Table 4.1](https://www.renesas.com/en/document/mah/sh-2e-sh7058-f-ztat-tm-hardware-manual?r=1054746#page=114).

The SH7058F on-board programming application note describes boot mode as using the on-chip SCI. Its boot protocol first has a bit-rate inquiry state, then inquiry/selection, then programming/erasing. It documents the transition command `H'40` as erasing both the user MAT and user boot MAT and entering programming/erasing state. This is a destructive transition, not a harmless “boot-mode presence” test. See [SH7058F on-board programming note, §§4.2 and 5.1](https://www.renesas.com/en/document/apn/sh7058f-group-018-m-process-f-ztat-microcomputer-board-programming).

**Manual discrepancy:** in §5.1.2, the prose calls `H'20` “device selection”, but Table 5.1 labels `H'20` “support device inquiry” and `H'10` “device selection”. This discrepancy should be resolved against the exact applicable Renesas document/MCU marking before the tuner prepares any command sequence. This report does not provide or authorize a boot command script.

The wiki's PCB examples are useful board-level reference only. The exact MCU top marking, ECU PCB revision, continuity to the relevant MCU pins, supervisor/watchdog circuit and SCI1 transceiver sharing must be independently verified by the tuner on the actual hardware. Do not transfer 6Z68A testpoint assumptions directly to the Versa ECU. Preserve the wiki's nRES caution and watchdog-supervisor requirements. No physical testpoint/pin work is part of this static investigation.

## 7. OpenPort J2534 capture caveat and M6 Addendum V2 correction

The OpenPort 2.0 firmware identified for this project is `1.17.4877`. The third-party reverse-engineered protocol study, measured on that firmware and compared with Tactrix's DLL, reports that the J2534 `SNIFF_MODE` flag is accepted but ignored: the controller still acknowledges CAN frames, and the documented test shows a frame being placed on the bus from a channel opened with the flag. See [OpenPort 2.0 wire-protocol study, §8 and §10](https://github.com/bisak/openport-j2534/blob/main/docs/PROTOCOL.md).

Therefore, an M6 “passive capture” setting or `SNIFF_MODE` flag must **not** be assumed to mean electrically listen-only capture. At minimum, the CAN adapter may act as a second acknowledging node. The K-line path must be assessed separately; this CAN finding is not proof of K-line electrical behaviour. The adapter's bus-only scope also means it cannot establish internal RAM/SFR state, pin level, interrupt-vector contents, or whether a write reached flash.

### M6 item dispositions from the static review

| M6 item | Static disposition |
|---|---|
| Pre-check / “passive capture” | Keep device/driver/version identification as a record item. Reclassify the capture as *receive-oriented, not proven listen-only* until electrical behaviour is independently validated. Do not claim that the adapter is invisible to the CAN bus. |
| Check A — source byte `0x27` | Hold as an active probe in this static phase. The map to parser ID 8 is correct, but the ID-8 parser/callback family includes conditional watchdog/timer/exception-control reinitialization through `sub_B86C0`. “Answer with no bus error” is not a non-destructive pass criterion. |
| Check B — response timeout | No static ECU timeout is known. A timeout can only be reported as measured after a separately approved, read-only interaction; it is not a static constant. |
| Check C — progression | Static progression gates are documented in WO90391. Do not intentionally provoke a framing error. Bus-visible responses cannot prove PC1, FER, E0.bit6 or the internal progression word. |
| Check D — programming-session request | A programming-session request is still an active state transition. Static review does not authorize transmitting it. No erase/write/program command is covered by this report. |

This addendum is a static safety correction to the M6 bus-side plan. It does not perform or authorize any live pre-check or request.

## 8. Bounded unresolved items and next static discriminators

1. **Descriptor-buffer provenance:** reconcile all writes/copies into `FFFF801C` and `FFFF8234`; establish whether any source supplies the bytes after `P[6]`, whether multiple records are assembled, and whether the callback is invoked with a fresh complete descriptor.
2. **HCAN1 vector activation:** resolve the active `FFFF889C` RAM vector slot in the applicable VBR epoch and the writer/permission path that could make `loc_4304` execute.
3. **Custom vector installation:** identify the exact source record and successful full four-byte write to `FFFF85FC`, not merely that the destination lies inside the `sub_1C5C` permitted range.
4. **Service authorization:** close the producer and lifetime of `FFFF821C=0xFA`, q=0x40, `FFFF83D3=2`, and the service-state/countdown gates without conflating them.
5. **Flash-kernel source:** identify the exact source and copy extent for code at `FFFF1810` and `FFFF1820`; separate the Path-B generic copy capability from an actual loader/kernel image.
6. **Dynamic call:** resolve the custom handler at `FFFF85FC` and prove or reject its control-flow edge to `0x4B34`, including indirect-call target provenance.
7. **Hardware boot fallback:** confirm the exact SH7058F device variant and Nissan PCB applicability from primary documentation/board evidence; no command script or destructive mode transition is part of the static work.

Do not repeat the completed fixed-copy census, resolved direct callback table, or closed bounded direct-`0x4B34` invocation search unless new target evidence identifies a specific missing edge.

## 9. Final disposition

**NO-GO for treating the flash route as fully understood.** The static evidence establishes multiple conditional RAM-write capabilities and a flash primitive, but does not establish a complete authorized path from a received request to a valid RAM kernel, a valid custom vector, execution of that vector, and the call to `0x4B34`.

Continue with static record work only. No ECU request, passive-capture session, driver load, pin probe, RAM/SFR read, ROM operation, calibration change, or programming action was performed or authorized by this report.

**Sources reused:** `CONTROL/WO90391.md`, `CONTROL/WO65062.md`, `CONTROL/WO90266.md`, `EVIDENCE/EL19A_FLASH_PROTECTION_STATIC_CLOSURE_V1.md`, `EVIDENCE/EL19A_PATH_B_POLLER_AND_FLASH_HANDOFF_RECONCILIATION_V1_2026-12-31.md`, `EVIDENCE/EL19A_HCAN1_CALLBACK_TABLE_INDEX_AND_HANDLER_TRACE_V1_2026-12-31.md`, `EVIDENCE/EL19A_PATH_B_ATU31_STATIC_LANE_M1_M6_V1_2027-01-02.md`.


## 2027-01-02 correction — additional RAM entrypoints and count guard

The initial inventory above named the `FFFF1820` and `FFFF1810` flash-mode entrypoints but omitted two more RAM call targets in the same ROM flash routine/wrapper region. The exact stock binary confirms `FFFF1020` at callsite `0x4C28` and `FFFF1010` at `0x4CBC`, `0x4CD4`, and `0x4CFC). Their pointer literals are `0x4D5C` and `0x4D6C`; the other two literals remain `0x4D54` and `0x4D64`. Therefore do not treat the `FFFF1800..FFFF1848` overlay as the complete RAM-code dependency of the flash path.

The exact stock f501 binary has SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`; the two stored stock copies are byte-identical. The tuned `f501_MOD.bin` differs in 658 bytes overall and has no changes in `0x4B34..0x4D7F`.

A separate caller audit of both `sub_2C574` dispatch sites (State-5 and poller) found no immediate descriptor-count versus received-segment-length comparison. The shared handler passes `FFFF8009` directly to `sub_2BDA6`; the additive segmented checksum uses `FFFF8105..FFFF8107` but does not cross-check that descriptor count. See `EVIDENCE/EL19A_PATH_B_COUNT_GUARD_AND_FOUR_FLASH_RAM_ENTRYPOINTS_V1_2027-01-02.md` for the source-pinned details.

This correction does not establish the code bytes or exact extents at any of the four RAM entrypoints, a successful transfer, a complete custom vector, dynamic execution, or a flash operation. The full-chain NO-GO is unchanged.
