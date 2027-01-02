# EL19A Path-B ATU31 first slot-41 gate audit V1 — 2027-01-01

## Scope and disposition

Target: pinned stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N, 1 MiB, MD5 `46991697c502052752a2cabcb84c9e27`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f9d5f64fd6a`.

Source listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

This audit closes the *static ATU31 callback-group gate* for table slot 41 (`loc_2B380)) and reconciles it with the Path-B progression / PCDR_W sampling logic. It does not establish a live interrupt, a wall-clock time, or a real PCDR sample. The work order remains OPEN/P1.

## Result

The ATU31 handler increments two independent words in a RAM block copied at startup:

- `FFFFB61C+0x0E`: threshold `0x000A`; on the tenth increment, sets `FFFF8641.bit4` (and bit0) and resets this counter to zero.
- `FFFFB61C+0x10`: threshold `0x0004`; on the fourth increment, sets `FFFF8641.bit5` and resets this counter. Its even-value test also sets `FFFF8641.bit6`.

The exact correction to retain is that **the 10-count / bit4 counter is at +0x0E, not +0x10**. The +0x10 word is the separate four-count / bit5 counter.

On the selected f501 boot path, `sub_24EA8` copies ROM data at `0x16CD0` to RAM `[FFFFB61C, FFFFBA64)`. The first 36 source bytes at `0x16CD0` are zero, covering both counter words. Earlier in the same routine, it zero-fills `[FFFF8478, FFFF9840)`, which includes RAM status byte `FFFF8641`. The initialization therefore establishes both counters and the dispatcher flags at zero before the recurring scheduler / ATU31 service phase.

With those initialized values and no intervening write/reset, the earliest **static eligibility** for the 62-entry callback group occurs during the tenth `INT_ATU31_IMI3A` handler execution after initialization. The dispatcher processes pending groups in its fixed order; once earlier pending groups are drained, it walks the full 62-entry table. Entry index 41 is at ROM `0x21804` and contains pointer `0x0002B380` (`loc_2B380`). Thus slot 41 is reached during that same bit4-group pass. This is not evidence that the tenth interrupt actually occurred on a vehicle.

## Evidence chain

### 1. Selected-path initialization

- `off_13B00` = `FFFF8478`; `off_13B04` = `FFFF9840` (listing data at `0x13B00` / `0x13B04`).
- `sub_24EA8` at `0x24EA8` writes zero longwords through that RAM range (`0x24EB0–0x24EC4`).
- `off_13B20` = `FFFFB61C`; `off_13B24` = `FFFFBA64`; `off_13B28` = ROM `0x16CD0` (`0x13B20–0x13B28`).
- The copy loop at `0x24F08–0x24F22` copies longwords from ROM source to the RAM destination.
- ROM `0x16CD0` begins with 36 zero bytes (`dword_16CD0`, nine zero longwords). Both counter words, at offsets `+0x0E` and `+0x10`, fall inside that prefix.
- This is part of the selected `INT_TRAPA62` startup sequence, after `sub_24C70` and before the later priority installation / recurring scheduler loop. Do not confuse RAM `FFFF8641` with ROM address `0x8641`.

### 2. Counter-to-status behavior in `INT_ATU31_IMI3A`

- Vector-table slot at `0x201E4` points to `INT_ATU31_IMI3A` at `0x2040C`.
- Handler loads `FFFFB61C` at `0x20432`.
- At `0x20444–0x2044C`, it reads, increments and stores the word at base `+0x0E`.
- At `0x2044E–0x20456`, it independently reads, increments and stores base `+0x10`.
- At `0x2045A`, it sets status bit7 on every handler entry.
- The parity branch at `0x20460–0x2046A` sets bit6 when the +0x10 count is even.
- The `+0x10 == 4` branch at `0x20470–0x2047E` sets bit5 and resets that word to zero.
- The `+0x0E == 0x0A` branch at `0x20484–0x20492` ORs `0x11` into status (bits4 and0) and resets the +0x0E word to zero.
- The handler calls `sub_209A6` at `0x20854` during the same interrupt service.

A bounded listing review found the direct literal RAM-base use at `FFFFB61C` in this handler and the startup descriptor/copy above; it did not find a second direct literal reference to the counter addresses. This does not exclude aliasing, computed pointers, DMA, or external writers.

### 3. Dispatcher and slot index

- `sub_209A6` begins at `0x209A6` and is called from `INT_ATU31_IMI3A`.
- It first checks the re-entry/busy bit1 in `FFFF8641`; when clear, it sets bit1 and enters the dispatcher loop.
- The loop drains pending groups in order: bit7 → 8 callbacks (`off_216EC)); bit6 → 14 (`off_2170C)); bit5 → 7 (`off_21744)); bit3 → 6 (`off_21858)); bit4 → 62 (`off_21760)); bit2 → 3 (`off_21870)).
- The bit4 group loop starts at `0x20C58`: index is initialized to zero, each callback pointer is loaded from `off_21760`, called, and the index advanced until the 62-entry count is exhausted (`0x20C4C–0x20C64`).
- Table cell `0x21804` is index 41 (the 42nd entry) and holds `0x0002B380`, the pointer for `loc_2B380`.
- After this 62-callback pass, code at `0x20CE6` clears bit4. The dispatcher then rechecks pending bits and loops until the queued groups are drained.

The 122-entry callback table used by `sub_20DCE` is a different table and must not be conflated with this ATU31 62-entry table.

### 4. Slot 41 and PCDR_W / progression

- `loc_2B380` enters at `0x2B380`, sets SR.IMASK to 7 at `0x2B394–0x2B39C`, and calls `sub_2BEAC` immediately at `0x2B39E`.
- `sub_2BEAC` reads progression from `U32[FFFF8224]` (`0x2BEB4`).
- If progression is zero, it reads PCDR_W at `FFFFF73E` (`PCIOR_W` base `FFFFF73A` plus four) at `0x2BEBE`, then tests bit1 at `0x2BEC2`. Bit1 set follows the arm path, updates SCI_SMR1_B, and writes progression 1 at `0x2BFDA–0x2BFDE`; bit1 clear returns without advancing progression.
- If progression is one, the path at `0x2BEDA–0x2BEEA` tests `FFFF82E0.bit6`. If clear, it returns while remaining at progression 1. If set, it clears bit6 and advances progression to 2 (`0x2BEEA–0x2BFDE`). **This progression-one branch does not read PCDR_W.**
- The progression-two branch later does sample PCDR_W again (`0x2BF04–0x2BF0A`); that is a separate state path and should not be attributed to progression one.

The SCI1 receive/error helper `sub_2B88A` sets `FFFF82E0.bit6` at `0x2B8B8` when SSR1.FER is set and its own PCDR_W.bit1 sample is clear. Thus the expected static sequence is two distinct samples: a bit1-set sample to arm progression 0→1; then, during a later SCI1 framing-error path, a bit1-clear sample to set E0.bit6; then a subsequent progression-one consumer call checks/clears that latch and advances to 2. No such sample or event is observed in this static audit.

### 5. Priority and timing boundary

The selected startup priority setup installs ATU31 at priority 6 (IPRF) and SCI1 at priority 9 (IPRK); `loc_2B380` uses IMASK7, so a pending SCI1 priority-9 interrupt is eligible to pre-empt while this callback runs. This preserves the prior priority/VBR V2 finding.

The handler's vector and priority installation are established statically. This audit does **not** close the exact first enable of the ATU31 IMI3A hardware source or its period/timebase. Consequently the result is **ten handler entries after the counter initialization**, not ten milliseconds, a specific crank/cam event count, or any other elapsed-time claim.

A separate caller path also invokes `sub_2BEAC` from `sub_31070` at `0x31274`, under its own internal gates/timer. That path is not the ATU31 62-entry callback table. Accordingly this audit identifies the earliest ATU31 slot-41 eligibility; it does not prove that slot 41 is the first call to `sub_2BEAC` overall.

## Conclusion / remaining discriminator

Static path: selected startup zeroes the status/counters; the tenth `INT_ATU31_IMI3A` entry is the earliest bit4 trigger; the bit4 dispatcher pass visits entry 41 at `0x21804` → `loc_2B380`; that callback's first `sub_2BEAC` progression-zero path samples PCDR_W.bit1. Once progression is one, the consumer checks E0.bit6 instead of PCDR_W.

Still unproven: first hardware-source enable and first real ATU31 event; actual invocation count/order on the ECU; live PCDR_W samples; SCI1 FER/E0 latch event; progression transitions; phase/packet/flash handoff. The next runtime discriminator, if a trace is ever authorized/available, is a timestamped correlated trace of ATU31 entries and the reads/writes of `FFFFB61C+0x0E`, `FFFF8641`, `FFFFF73E`, `FFFF82E0`, and `FFFF8224`.

RECORD_ONLY. WO90391 remains OPEN/P1. No ROM, calibration, XML/XDF, A2L, LST, workbook, scanner/tooling, live ECU, or hardware changes.


## 2027-01-01 follow-on — selected startup timer-source enable boundary

A scoped follow-on check examined the selected startup call into `loc_28C5A` (from the `sub_24F42` branch) because it contains several word stores using offsets that superficially resemble ATU timer SFR offsets.

This is **not** a write to `ATUII_TIER3_W` at `FFFFF482`. In `loc_28C5A`, the base register is loaded from `off_28E48 = FFFF1054`; stores at offsets `0x488, 0x480, 0x48A, 0x482, 0x484, 0x486` therefore target RAM `FFFF14DC, FFFF14D4, FFFF14DE, FFFF14D6, FFFF14D8, FFFF14DA`. The word supplied is read from ROM `0x90CC` (initial word `0x7FFF`). The offset-`0x482` store is RAM `FFFF14D6`, not peripheral address `FFFFF482`.

The annotated listing names `FFFFF482` as `ATUII_TIER3_W` in its SFR table, but this scoped selected-startup trace does not locate an explicit write that enables that source. Do not infer source enable from `loc_28C5A`, from the vector-table entry, or from the IPRF priority installation. The actual ATU31 IMI3A source-enable path and first event time remain open; computed/indirect register programming or another runtime path has not been globally excluded.

This follow-on strengthens the timing boundary stated above: the tenth handler entry is the earliest counter-derived callback eligibility **conditional on the ATU31 source actually being enabled and firing**. It is not proof the source fires on the selected boot.

RECORD_ONLY.


## 2027-01-01 controlling correction V2 — selected ATU31 IMI3A enable/start and sub_31070 call-graph root

This section supersedes the previous follow-on above that said the selected startup source-enable path was unlocated, and supersedes the earlier conclusion that `sub_31070` was an independent possible pre-slot-41 caller of `sub_2BEAC`. The earlier `loc_28C5A` RAM-relative offset analysis remains correct but is not the only selected-startup setup path.

### 1. Selected startup really enables and starts channel 3

Selected startup reaches `sub_246EC` through `sub_24D98 → sub_246EC`. `sub_246EC` calls `sub_243AE` at `0x246F2` and later calls `sub_246B4` at `0x24718`.

In `sub_243AE`:

- The pointer loaded from `word_2459C` is `FFFFF480` (`ATUII_TSR3_W` base).
- At `0x24494`, the routine clears TSR3.
- At `0x2448A`, it loads `0x000B`; at `0x24496`, it writes that word at base+`2` = `FFFFF482` (`ATUII_TIER3_W`).
- On SH7058 TIER3 bit definitions, `0x000B` sets IME3A (bit0), IME3B (bit1) and IME3D (bit3). Thus IMI3A is explicitly enabled by the selected startup path. The same routine writes TMDR3=0 at `FFFFF484`, clears TCNT3 at `FFFFF4A0`, clears GR3A at `FFFFF4A2`, and configures TIOR3A/TIOR3B and TCR3. TCR3 is written `0x05` at `0x244BC`.
- TIOR3A is written `0x12` at `0x244B2`; the corresponding channel-A mode is output compare. The compare-clear bit for channel 3A is left clear, so the counter is not configured to clear on this compare event.

In `sub_246B4`:

- The four prescaler registers are written `1`; PSCR1 at `FFFFF404` is therefore set to `0x01`.
- At `0x246C8`, `0x73` is written to `TSTR1` at `FFFFF401`. Bit4 is STR3, which starts channel-3 TCNT3.
- The return delay slot at `0x246D0` writes `1` to `TSTR3` at `FFFFF402`; that is the independent channel-11 start, not the channel-3 start.

Consequently the selected boot path both **enables IMI3A through TIER3.bit0** and **starts channel 3 through TSTR1.bit4**. The prior statement that the actual source-enable path was still unlocated is withdrawn. The earlier `loc_28C5A` result remains valid: its `FFFF1054 + 0x482` store is RAM `FFFF14D6`, not TIER3.

### 2. Bounded TIER3 alias/writer review

Reviewed code references to the `FFFFF480` register-block base and their base+`2` TIER3 accesses:

- `sub_243AE` is the selected-startup writer that sets bit0 (IME3A), via `TIER3=0x000B`.
- The `sub_27F80` / `sub_27FF2` service path ORs upper bit10/bit11 masks into TIER3 (IME5A/IME5B).
- `INT_ATU51_IMI5A` clears bit10; the corresponding IMI5B-side routine clears bit11.
- The `sub_5F7A0` path clears bit1 (IME3B).
- Other reviewed base users read/write TSR3 status or timer channel registers; they do not clear TIER3.bit0.

Within this bounded static xref review, no later TIER3 write was found that clears IME3A.bit0. This is not a universal exclusion of every computed-pointer, DMA, or external write possibility; it is a bounded code-reference result. The startup enable itself, however, is directly established.

### 3. Timer mode and first-event timing limit

The selected setup writes `TMDR3=0`, `TCNT3=0`, `GR3A=0`, `TIOR3A=0x12`, `TCR3=0x05`, and `PSCR1=0x01`, then starts channel 3 through `TSTR1=0x73`. The SH7058 manual identifies PSCR1 as the first-stage prescaler for channel 3 and TCR3's `0x05` clock selection as the second-stage `φ'/32` input. Thus this is an internal-clock timer compare source, not a crank/cam edge-count input. The direct programmed values and manual clock-selection semantics are established; an absolute CPU/peripheral clock in Hz and a first-compare phase are not established here.

With channel A in output-compare mode, the compare condition is `TCNT3 == GR3A`. Since the counter and compare register both start at zero and compare does not clear the counter, the steady-state recurring comparison is associated with the 16-bit counter returning to zero, assuming no later GR3A/TCNT3 reprogramming. The listing alone does not establish whether the initial equality is recognized immediately when the channel starts or whether the first IMI3A compare occurs only after the counter's first wrap. Therefore do not assign a wall-clock delay or claim an exact first interrupt phase. The existing counter gate remains: the earliest bit4 callback-group eligibility is on the tenth actual `INT_ATU31_IMI3A` handler entry after RAM initialization.

### 4. Corrected direct-call root for sub_2BEAC

A bounded direct-xref review finds two direct call sites to `sub_2BEAC`:

- `0x2B39E` in `loc_2B380` (ATU31 callback slot index41).
- `0x31274` inside `sub_31070`.

The latter is not an independent root. The known call chain is:

`loc_2B380 → sub_2B4A4 → sub_2C220 → loc_2C4F8 → sub_30B2C → sub_31070 → sub_2BEAC`

`sub_31070` also calls `sub_2B4A4` at `0x31280`, forming a downstream loop back into the state-routing logic. The direct references to `sub_2B4A4` are from `loc_2B380` and `sub_31070`; the parser/command route to `sub_31070` is itself only entered downstream of the `loc_2B380` call through `sub_2B4A4`. Thus the known direct-call graph roots this service cycle at slot 41. The first known direct call to `sub_2BEAC` remains slot 41's call at `0x2B39E`; the later `sub_31070` call is re-entrant/downstream service.

This is a direct-call graph finding. It does not prove absence of unknown computed function pointers or external control transfers into these routines.

### Controlling disposition

- Selected f501 startup statically enables TIER3.IMI3A and starts ATU-II channel 3.
- Earliest slot-41 callback-group eligibility remains the tenth actual IMI3A handler entry after the initialized counter; exact first interrupt phase/elapsed time remains unresolved.
- The known direct-call graph places `sub_31070` downstream of slot 41; no known independent pre-slot-41 `sub_2BEAC` root remains.
- PCDR_W.bit1 set at progression0 arms progression1. A later SCI1 FER event with PCDR_W.bit1 clear sets E0.bit6; the next progression1 consumer checks E0.bit6 (without PCDR_W read) and advances to progression2.
- No live interrupt, GPIO sample, FER event, latch transition, progression transition, phase/packet, or flash handoff is observed.

RECORD_ONLY. WO90391 remains OPEN/P1. No ROM, calibration, XML/XDF, A2L, LST, workbook, scanner/tooling, live ECU, or hardware changes.


## 2027-01-01 addendum V3 — PCDR_W.bit1 pin identity and full PCDR_W writer set (M1c)

This addendum records the pin-level identity of `PCDR_W.bit1` and the remaining `PCDR_W` write sites. It is static evidence only. The SH7058 hardware manual (REJ09B0046, Port C PFC and I/O-port sections) is the register-semantics source.

### Key result

`PCDR_W` at `FFFFF73E` bit1 is `PC1DR`, the `PC1/RxD1` pin. `PCCR_W` at `FFFFF73C` bit2 is `PC1MD`: value 1 selects `RxD1` input. The selected startup writes `PCCR_W=0x0055`, which sets PC0MD=1 (TxD1), PC1MD=1 (RxD1), PC2MD=01 (TxD2) and PC3MD=01 (RxD2). Therefore `PCDR_W.bit1` samples the SCI1 receive pin `PC1/RxD1`. It is not a separate general-purpose switch.

### Selected startup port C writes

The selected `INT_TRAPA62` startup writes the port C configuration in two places:

- `sub_258A4`, called by `sub_246EC`: `PCDR_W=0x0015` at `0x258E2`, `PCIOR_W=0x0015` at `0x258E4`, `PCCR_W=0x0055` at `0x258E8`. The base is `PAIOR_W + 0x10 = FFFFF730`.
- `loc_25966`, reached from `sub_24DA2`, called at `0x2505E`: `PCDR_W=0x0015` at `0x25984`, `PCIOR_W=0x0015` at `0x25986`, `PCCR_W=0x0055` in the `rts` delay slot at `0x2598C`. The base is `PBIOR_W = FFFFF730`; the same routine also sets PBDR/PBIOR/PBCRH/PBIR bit15 (`0x8000`).

`PCIOR_W=0x0015` sets bits 0, 2 and 4 (PC0, PC2, PC4) to output and leaves bits 1 and 3 input. PC1/RxD1 uses the SCI1 receive function.

`PCDR_W=0x0015` writes bit1 = 0 to the data latch. Per the SH7058 manual, when a port C pin is not a general output, a `PCDR` read returns the pin state, not the register latch value. Thus the startup latch write does **not** force later `PCDR_W.bit1` reads to zero. The runtime level of `PC1/RxD1` is external and unobserved.

### Other PCDR_W access sites

- `loc_3B740` (inside `sub_3B2B0`; entry index 7 of the 62-entry ATU31 bit4 table at `0x2177C`, before index 41) uses `r14 = PAIOR_W` and writes `PCDR_W` at `0x3B796` and `0x3B8D8`. Both sites read `@(0x1E,r14/r4)` and write the unchanged value back. They do not change the register value. The listing label near this routine is `loc_3B740`; `0x3B73E` is data.
- `0x3B830` writes `@(0x1E,r7)` where `r7 = PAIOR_W + 0x20 = FFFFF740`, so it is not `PCDR_W`.
- The previously listed SCI-cluster sites clear bit4 (`AND 0xEF`) and later set bit4 (`OR 0x10`), preserving the other bits from the read value.

### Consequence for the progression gates

The progression-0 arm requires `PCDR_W.bit1` SET, and the `sub_2B88A` `FFFF82E0.bit6` setter requires `PCDR_W.bit1` CLEAR with `SSR1.FER` set. Since bit1 reads the `PC1/RxD1` pin, the opposite-sample condition is a receive-line level condition. This is a pin-level static relation only. No live level, frame, event, or timing is observed.

RECORD_ONLY. WO90391 remains OPEN/P1. No ROM, calibration, XML/XDF, A2L, LST, workbook, scanner/tooling, live ECU, or hardware changes.


## 2027-01-02 addendum V4 — ATU31 static lane M1–M6 checkpoint

The M1–M6 lane results are recorded in `EVIDENCE/EL19A_PATH_B_ATU31_STATIC_LANE_M1_M6_V1_2027-01-02.md`. They add no change to the V2/V3 slot-41 gate conclusions. Key limits: the first IMI3A compare at first wrap is manual-derived and unmeasured; board EXTAL is not located; static idx=8 seeding into `FFFF3DA9`/`FFFF3DAD` is possible and not excluded; `0x10F4` dispatches to `0x264C` under the inherited VBR=0 path; `FFFF3E28/2A` writer ordering has no static same-context race. The M6 package gives the watch list and G1 pass/fail/stop checklist. G1 authorization is not granted. RECORD_ONLY.


## 2027-01-02 addendum V5 — user bench go decision and Openport J2534 interface

The user stated that blockers 2–6 are done and that the work goes forward without them. Blockers 2–6 (EXTAL, first interrupt time, `PCDR_W` pin samples, SCI1 FER event, E0.bit6 / `FFFFDCAA`) are recorded as CLOSED by user statement, with no bench data stored in the repo. The user instruction is recorded as the G1 go decision, user-stated only.

Bench interface: Tactrix Openport J2534. It gives bus frames (CAN ISO 15765-2, K-line ISO 9141 / KWP2000) only. It does not read internal SFR/RAM or probe pins. The bus-visible run plan for blockers 7–9 is in `EVIDENCE/EL19A_PATH_B_ATU31_STATIC_LANE_M1_M6_V1_2027-01-02.md` Addendum V2. No static result changes. RECORD_ONLY.


## 2027-01-02 controlling correction V3 — GR3A compare stepping and first accepted IMI3A

This section supersedes the prior V2 wording that the first compare phase remained unresolved and did not account for the ISR's update to GR3A. The prior address-space correction for `loc_28C5A`, TIER3 enable, channel-3 start, TIOR3A mode, and downstream `sub_31070` call graph remain valid.

### 1. The IMI3A ISR advances GR3A by 0x0140 on every entry

In `INT_ATU31_IMI3A` at `0x2040C`:

- `word_20564` at `0x20564` supplies base `FFFFF480` (TSR3/TIER3 register block).
- `r0=0x22` at `0x2042E`, so base+`0x22` is `FFFFF4A2` = `GR3A`.
- `r5=0x50` at `0x20430`; `shll2 r5` at `0x20436` makes `r5=0x0140` (320 decimal).
- The handler reads `GR3A` at `0x2043E`, adds `r5` at `0x20440`, and writes the result back at `0x20442`.
- Before that update it reads TSR3 and writes `0x7FFE` at `0x2043C`, clearing the IMI3A match flag (bit0) while leaving other flag positions written as one.
- It then increments the two RAM counters; the `FFFFB61C+0x0E` word still sets the bit4 callback-group request on count ten and resets to zero.

This is a compare-schedule update, not a fixed GR3A value and not a counter clear. A bounded address-reference review found the GR3A register-block reference `word_20564` used at this single ISR site; selected startup's `sub_243AE` is the initializer that writes GR3A=0. No other direct GR3A writer was identified in the annotated listing. This is not a universal exclusion of computed pointers or external writers.

### 2. TIOR3A=0x12 means free-running compare, no automatic counter clear

The selected `sub_243AE` programming remains:

- `TMDR3=0`
- `TCNT3=0`
- `GR3A=0`
- `TIOR3A=0x12`
- `TCR3=0x05`
- `PSCR1=0x01`

The TIOR3A byte `0x12` is `0001 0010b`:

- Bit3 (`CCI3A`) is zero, so TCNT clearing on GR3A compare-match is disabled.
- Bits2..0 (`IO3A2..IO3A0`) are `010`, selecting one-output-on-GR3A-compare in output-compare mode.
- `TMDR3=0` leaves the channel in normal non-PWM mode.

Thus TCNT3 free-runs through its 16-bit range; GR3A is advanced by firmware by 320 counts at each accepted IMI3A. This is a rolling compare scheduler. It is not a 320-count cyclic timer that hardware resets to zero on every match.

### 3. First match and interrupt acceptance across startup masking

The selected startup order is:

1. `sub_243AE` clears TSR3 and writes `TIER3=0x000B`, enabling IMI3A (bit0).
2. It initializes `TCNT3=0` and `GR3A=0`.
3. `sub_246B4` writes `TSTR1=0x73` at `0x246C8`; bit4 (`STR3`) starts channel 3.
4. The CPU is still at `SR.IMASK=15`: `INT_TRAPA62` sets that mask at `0x2503A`. The post-start path through `sub_246D8`, the `sub_246EC` epilogue, `loc_24C20`, `loc_24B08`, and the return to the selected startup loop has no wait/poll loop. `loc_24B08` temporarily sets IMASK15 and restores the saved mask, which is still 15.
5. At `0x25094`, `ldc r2,sr` applies `SR & 0xFF0F`, clearing I3..I0 to zero. The priority-6 ATU31 request is then eligible for acceptance.

Renesas Figure 11.38 states that the compare-match signal is generated in the last state of the match, when the matched TCNT value is updated. With `TCNT3=GR3A=0`, the initial compare is therefore generated on the first channel-3 counter-clock edge (the 0→1 update), not at an elapsed-time value derived from a guessed oscillator rate. TIER3.IMI3A is already enabled. The compare status/request can be raised while SR masks acceptance; the ISR clears the match flag with the `0x7FFE` TSR3 write when it is accepted after the mask is lowered.

The straight-line selected startup tail between the TSTR1 channel-3 start and the IMASK clear contains only the short timer/peripheral cleanup and mask-restore path, with no polling loop. It is far shorter than the 320 counter-clock intervals to the next compare target. The first accepted IMI3A ISR therefore advances GR3A from 0 to `0x0140` before the next target is due in the selected static path. This is a control-flow/timing bound from the configured divider and straight-line code, not a live execution trace.

### 4. Compare period and first slot-41 timing in timer counts

The channel-3 count clock is:

- `PSCR1=1` → first stage `Pφ/2`.
- `TCR3=0x05` → second stage `φ'/32`.
- Combined channel-3 count frequency: `Pφ/64`.

The IMI3A match sequence is therefore:

- Match/handler 1: initial `GR3A=0`, first counter-clock edge after TSTR1 start; ISR updates GR3A to 320.
- Match/handler 2: at the next `GR3A=320` match, 320 channel-3 count clocks later; ISR updates GR3A to 640.
- Each subsequent accepted handler advances GR3A by another 320, modulo the 16-bit counter range.
- Handler 10 is the first one that takes the `+0x0E == 0x000A` branch and queues the 62-callback bit4 group. That group pass calls slot index41 at `0x21804` → `loc_2B380`.

Consequently, assuming no missed compare/late ISR and no unreviewed GR3A writer:

- Inter-handler compare interval: `320` channel-3 count clocks.
- First slot-41 group: `1 + 9×320 = 2881` channel-3 count clocks after TSTR1 starts.
- Later bit4 group passes recur every `10×320 = 3200` count clocks, provided the counter state and callback gate continue normally.

If `Pφ` is expressed in hertz:

`T_between_IMI3A = 20,480 / Pφ seconds`

`T_first_slot41 = 184,384 / Pφ seconds`

No absolute millisecond value is assigned because the absolute Pφ clock frequency is not established in this pass. The event count and divider relationship are the static result.

### 5. PCDR sample boundary remains unchanged

On the first slot-41 pass (the tenth IMI3A handler), `loc_2B380` calls `sub_2BEAC` first. If `U32[FFFF8224]` is still progression0, that call samples PCDR_W.bit1:

- Bit1 set → progression 1.
- Bit1 clear → remains progression0.

This is the first slot-41 sample point; its actual input level is unknown. Once progression is one, the same helper's progression-one branch checks `FFFF82E0.bit6`, not PCDR_W. A later SCI1 FER path with PCDR_W.bit1 clear can set that latch; the progression-one consumer clears it and advances to progression2.

The later `sub_31070` call to `sub_2BEAC` remains downstream of slot41 in the bounded direct-call graph; this V3 timer result does not make it an independent root. Direct callsites retained: `0x2B39E` (`loc_2B380`) and `0x31274` (`sub_31070`).

### Controlling disposition

- Selected boot enables IMI3A, starts channel3, and configures its first match at TCNT3=GR3A=0.
- First compare match is generated on the first channel-3 count-clock edge; CPU acceptance is deferred by IMASK15 until `0x25094`.
- Each accepted IMI3A handler advances GR3A by 320; the tenth handler is the first bit4-group dispatch and reaches `loc_2B380`.
- First slot-41 eligibility is 2881 channel-3 count clocks after TSTR1 start; subsequent bit4-group passes are separated by 3200 count clocks under the stated conditions.
- Absolute elapsed time, actual PCDR_W input, SCI1 FER occurrence, E0.bit6 set/consume, progression transition, and phase/packet/flash behavior remain unobserved.

RECORD_ONLY. WO90391 remains OPEN/P1. No ROM, calibration, XML/XDF, A2L, LST, workbook, scanner/tooling, live ECU, or hardware changes.
