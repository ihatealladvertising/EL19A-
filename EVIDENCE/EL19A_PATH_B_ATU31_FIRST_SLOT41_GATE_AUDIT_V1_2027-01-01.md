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
