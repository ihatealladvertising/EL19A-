# EL19A Path-B / ATU31 static lane M1–M6 and bench-readiness package V1

**Date:** 2027-01-02  
**Disposition:** additive static evidence; RECORD_ONLY; no live ECU or bench work  
**Target:** VERSA f501.bin, FID 8CMCKRN5, SH7058/SH705822N, big-endian, 1 MiB  
**ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d64fd6a  
**Pinned annotated LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
**Manual source:** Renesas SH-2E SH7058 F-ZTAT Hardware Manual (REJ09B0046, Rev. 3.0) for CPG, ATU-II and exception-vector semantics.

This file closes the M1, M1a, M1b, M2, M3, M4, M5 static checks, records the M1c addendum by reference, and gives the M6 bench-readiness package. It does not authorize a live bench run.

## M1 — INT_ATU31_IMI3A entry and trigger proof

- Vector-table slot `0x201E4` contains `0x0002040C` (`INT_ATU31_IMI3A`). The checksum-region pointer at `0x13B3C` also contains `0x0002040C`; it is a code-range bound, not a second vector.
- Handler entry `0x2040C` sets GBR=`FFFF8634` at `0x20426–0x20428`. It loads the `FFFFF480` base at `0x2042C–0x20432`.
- At `0x20434` it reads `ATUII_TSR3_W` (`FFFFF480`) into r2. At `0x2043C` it writes `0x7FFE` to TSR3. This writes 0 to bit0 and so clears the IMI3A flag; it writes 1 to the other flag bits.
- At `0x2043E–0x20442` it reads `ATUII_TGR3A_W` (`FFFFF4A2`), adds `0x140` (320) and writes the result back. r5 is built as `0x50 << 2` at `0x20430` and `0x20436`.
- At `0x20444–0x2044C` it increments the UWORD at `FFFFB61C+0x0E` = `FFFFB62A`. At `0x2044E–0x20456` it increments the UWORD at `FFFFB61C+0x10` = `FFFFB62C`.
- At `0x2045A` it sets `FFFF8641.bit7` every time. Using the incremented `FFFFB62C`, it sets bit6 when the value is odd (`0x20460–0x2046A`), sets bit5 and resets that counter when it equals 4 (`0x20470–0x2047E`). Using `FFFFB62A`, it sets bits4 and 0 and resets that counter when it equals 10 (`0x20484–0x20492`).
- There is one direct `bsr sub_209A6` in the handler, at `0x20854`. All handler paths reach it. The only branches near the end are `0x2058E` (`bra loc_20854`), `0x20634` (`bra loc_20850`) and `0x2072A` (`bra loc_2084C`). `loc_2084C` and `loc_20850` fall through to `0x20854`. The only `rte` is at `0x20874`. No earlier return exists. Therefore each serviced IMI3A call invokes `sub_209A6` one time.

## M1a — Clock tree and absolute clock

- SH7058 manual: Pφ = 2 × EXTAL, and the CK pin outputs Pφ. The internal clock φ = 4 × EXTAL or 8 × EXTAL. SYSCR2 bit7 (CKSEL) selects the φ multiplier. No other clock-programming register is present.
- SYSCR2 is written as a word at `FFFFF70A`; it is read as a byte at `FFFFF70B`. `Poweron_Reset` writes word `0x3C0D` at `0x265A` and later word `0x3C85` at `0x266E`. The read byte is the low byte: `0x0D`, then `0x85`. The bit7 change selects the other φ multiplier.
- Other SYSCR2 writes exist in other paths: `0x3C0F` at `0x3B6` in `sub_3A0`, and `0x3C8F` at `0x25020` in `INT_TRAPA62`. All of these touch CKSEL only; Pφ remains 2 × EXTAL.
- ATU channel 3 divider: `PSCR1` (`FFFFF404`) = `0x01` (Pφ/2) from `sub_246B4`. `TCR3` (`FFFFF4AC`) = `0x05` selects φ'/32. Channel-3 tick = Pφ/(2 × 32) = Pφ/64 = EXTAL/32. This matches the channel-8 result.
- EXTAL frequency of the board is not in the audited target evidence. The manual allows 5–10 MHz. Conditional tick values:

| EXTAL | Channel-3 tick | First wrap (65536 ticks) | Steady 320-tick interval |
|---:|---:|---:|---:|
| 5 MHz | 6.4 µs | 419.43 ms | 2.048 ms |
| 8 MHz | 4.0 µs | 262.144 ms | 1.280 ms |
| 10 MHz | 3.2 µs | 209.715 ms | 1.024 ms |

- Steady-state arithmetic: the handler adds `0x140` (320) to GR3A on each interrupt. TCNT3 is free-running and does not clear on compare. Compare therefore moves by 320 ticks each time. Period = 320 × 64 = 20480 Pφ cycles = 10240/EXTAL seconds. These values are conditional on EXTAL and are static arithmetic only.

## M1b — First compare phase

- `sub_243AE` writes `TMDR3=0`, `TCNT3=0`, `GR3A=0`, `TIOR3A=0x12`, `TCR3=0x05`, clears TSR3 and writes `TIER3=0x000B` (IME3A bit0, IME3B bit1, IME3D bit3) at `0x24496`. `sub_246B4` writes `TSTR1=0x73` at `0x246C8`; bit4 (STR3) starts TCNT3.
- Manual rule: the compare-match signal and the IMF/CMF flag are generated in the last state of the match, when the matched TCNT count value is updated.
- With TCNT3=0 and GR3A=0 at start, and no count update to 0x0000 before the first wrap, the first compare match is expected at the first TCNT3 wrap to 0x0000. It is not expected at channel start. This is a manual-derived expectation; no live measurement exists.
- The first-wrap delay is 65536 ticks (see table). After the first handler, GR3A becomes `0x0140`; the next match is 320 ticks later.

## M1c — PCDR_W.bit1

Closed in the controlling audit addendum V3 (2027-01-01). `PCDR_W` (`FFFFF73E`) bit1 is the `PC1/RxD1` pin state, not a general-purpose switch. `PCCR_W=0x0055` selects RxD1. Writer set: `sub_258A4` and `loc_25966`, plus the read-back writes in `loc_3B740`. No new claim is made here.

## M2 — FFFF3DA4..FFFF3DB8 block and idx=8 seed

- `sub_B49D0` sets GBR=`FFFF3DA4`. It maps the source byte through `0x165F0` (low-bit map) or `0x16630` (high-bit map) and stores the mapped ID at `FFFF3DA5` (`0xB4A3A`).
- At `0xB4AEC–0xB4AF6` it stores the same ID into `FFFF3DA9 + 4 × channel`; channel 0 writes `FFFF3DA9`, channel 1 writes `FFFF3DAD`. The store is `mov.b r0,@(1,r6)` with `r6 = FFFF3DA8 + 4 × channel`.
- ROM map byte `0x165F0[0x27] = 0x08`. Therefore static idx=8 seeding into `FFFF3DA9`/`FFFF3DAD` is possible and is not excluded. It requires an accepted source byte `0x27` and the `sub_B49D0` parse path for the matching channel.
- `sub_B4B86` resets both bytes to the `0xFF` sentinel: `FFFF3DA9` at `0xB4BCE` and `FFFF3DAD` at `0xB4BFA` (r13=`0xFFFFFFFF`, byte store `0xFF`).
- No other store to `FFFF3DA9` or `FFFF3DAD` appears in the pinned listing. Other block writes are the surrounding event/status fields in `sub_B49D0`, `sub_B4B86`, `sub_B512A`, `sub_B5356`, `sub_B5486` and `sub_B4E30` families:
  - `FFFF3DA4`: `0xB5466` (store on the `sub_B5486` path).
  - `FFFF3DA5`: `0xB4A3A`.
  - `FFFF3DA8`: bit updates at `0xB4AB8`, `0xB4BAC–0xB4BCA`, `0xB50AC`, `0xB536E`, `0xB5378`, `0xB5388`.
  - `FFFF3DAC`: bit updates at `0xB4AB8`, `0xB4BD8–0xB4BF6`, `0xB53C6`, `0xB53F8`, `0xB53FE`.
  - `FFFF3DB0`/`FFFF3DB2`: word stores at `0xB4BD2`/`0xB4BFE`, `0xB5372`, `0xB53D0`.
  - `FFFF3DB4`/`FFFF3DB5`: `0xB49C8`/`0xB4C00`/`0xB4C02`.
  - `FFFF3DB8`: word operations at `0xB4B9A–0xB4BA2` and byte writes from the `0xB4E92`, `0xB4FB8`, `0xB50D6`, `0xB50DA` paths.
- ID 8 consumer: the parse path at `0xB4B56` reads the ID from `FFFF3DA5`, computes `24 × ID`, loads the parser pointer at `0x163BC + 24 × ID`, and calls it at `0xB4B70`. For ID 8 that address is `0x1647C` and the pointer is `0xB7AA6`.

## M3 — sub_B7A68 reachability and the 0x163BC column

- The 24-entry table at `0x163B8` has 24-byte stride. Columns: `0x163B8` optional pointer (all null); `0x163BC` parser entry; `0x163C0` later `loc_B4C44` callback entry.
- ROM check: ID 0 parser = `0xB5428`, callback = `0xB54B8`. ID 8 parser at `0x1647C` = `0xB7AA6`; ID 8 callback at `0x16480` = `0xB86C0`. All other non-null parser entries map to their own handlers; only IDs 0 and 8 have non-null callback entries.
- Column consumer: `0xB4B56` reads the ID from `FFFF3DA5`, computes `24 × ID`, and loads `0x163BC + 24 × ID` into r6. It calls r6 at `0xB4B70`. The separate optional column `0x163B8` is read at `0xB4B32–0xB4B3C`; all entries are zero.
- `sub_B7A68` has one direct caller: `sub_B7AA6` at `0xB7ABE`, gated by the return value of `sub_B4976` at `0xB7AB4` (`extu.w r0, r0; cmp/eq #0x40`).
- `sub_B4976` reads UWORD `FFFF3DB8`, shifts left by 1, then right by 8, and returns that 9-bit value. The `0x40` branch condition therefore means the high bits `[15:7]` of `FFFF3DB8` equal `0x40`.
- No vector or table entry points to `sub_B7A68`. It is reached only through ID 8 parser `0xB7AA6`, and only on the `0x40` branch. This is static reachability only; no accepted frame or live call is observed.

## M4 — 0x24F48 block and FFFF3E28/2A write timing

- `INT_TRAPA62` recurring loop at `0x250B8` loads a 32-bit index from `[r12+0x38]` (r12 block base `FFFF1990`) and dispatches through table `0x13AD8`. Index 0 → `0x24BCC`, index 1 → `0x24E50`, index 2 → `0x24BD0`.
- `0x24E50` calls `sub_86118`, `sub_24EA8`, then `sub_24F42`, and branches to `loc_24F48` at `0x24E60`.
- `loc_24F48` (`0x24F48–0x24F82`): calls `sub_258A4`; uses the `FFFFF5C0` ATU timer block (`FFFFF5CA` written `0x0102`); writes `0x00FF` to `APC_POPCRE_B` (`FFFFF700`); polls bit0 of `FFFFF5CA` at `0x24F6C–0x24F74`; clears `FFFFF700`; calls `sub_24DB2`.
- `sub_24DB2` (`0x24DB2–0x24E40`) clears bit0 in reviewed ATU/DMA registers and does not write `FFFF3E28/2A`.
- `FFFF3E28`/`FFFF3E2A` have two identified writer sites:
  - `sub_24C70` path `0x24D84`/`0x24D88`. The routine is called once by `INT_TRAPA62` at `0x25062`, before the recurring loop starts at `0x2508E`.
  - `sub_B86C0` at `0xB8750`/`0xB8754`.
- No call edge connects `sub_24C70` to `sub_B86C0`. In the selected boot the startup write completes before the scheduler loop and before any known HCAN callback dispatch. A static same-context race is therefore not present in the audited call graph.
- Limit: this does not exclude hardware interrupt preemption during startup or an unobserved runtime caller. No live ordering was observed.

## M5 — TRAPA #0x3E at 0x10F4, inherited VBR, and byte[0xFFFFDCAA]

- `trapa #0x3E` at `0x10F4` is inside `sub_1082`. `sub_1082` is called only from `sub_F66` at `0x106E`. `sub_F66` is called only from `timer1a_interrupt_handler` at `0xE70`.
- `timer1a_interrupt_handler` (`0xE08`) is the target of vector entry at ROM `0x180`. Under VBR=0, offset `0x180` = `0xE08`. Under VBR=`0x20004`, the same offset `0x20184` holds `0x28568` (`INT_ATU11_IMI1AA`). Therefore entry to `0xE08` requires VBR=0 at interrupt acceptance.
- `timer1a_interrupt_handler`, `sub_F66` and `sub_1082` do not write VBR. The trap at `0x10F4` inherits VBR=0.
- TRAPA #0x3E vector offset = `0x100 + 4 × 0x3E` = `0x1F8`. With VBR=0 the effective address is ROM `0x1F8`. ROM `0x1F8` contains `0x0000264C` (`Poweron_Reset`).
- Contrast, for a VBR=`0x20004` context: effective address `0x201FC` contains `0x00021A9C` (`alt_Poweron_Reset`). ROM `0x201F8` and `0x201FC` both contain `alt_Poweron_Reset`.
- Other VBR writers in the image: `0x26BA` sets `0x20004`, `0x26C4` sets 0, `0x21AAE` sets `0x20004`, `0x157C` sets `0xFFFF8504`, and `0xB8764` in `sub_B86C0` sets 0 (r1=0 at `0xB86EE`). The save/restore pairs at `0x97A/0x982`, `0xC42/0xC4A`, `0x4B76/0x4B78`, and `0x4C3E` do not change the context permanently.
- `FFFF3DCAA` residual: at `0x270E` the word `0xDCAA` is loaded from ROM `0x2714` into r6. `MOV.W` sign-extends it to `FFFFDCAA`. At `0x271A` the byte at `FFFFDCAA` is read and compared with `0x81`. If equal, r4=`0x40`; if not equal, r4=`0x04` (`0x271E–0x2726`). The routine then calls `sub_3E54`.
- `FFFFDCAA` is mapped RAM in the listing but is outside the `sub_24C70` zero range `[FFFF8000, FFFF8474)` and the `sub_275C` range. No literal writer was found. Its initial value is unconstrained. The static bound is only the two `r4` outcomes above. This path is the `loc_2704` path after `sub_2AA4`; the selected f501 boot uses `0x26B8` → VBR=`0x20004` → TRAPA #0x3E → `0x21A9C` → `INT_TRAPA62`.

## M6 — Bench-readiness package for G1 authorization (static only)

This package is a checklist. It does not authorize G1. G1 authorization remains with the user.

### Watch list and expected static values

| Item | Address / source | Expected static value or relation |
|---|---|---|
| ATU31 enable | `TIER3` `FFFFF482` | `0x000B` from `sub_243AE` at `0x24496` (IME3A bit0 set) |
| ATU31 start | `TSTR1` `FFFFF401` | `0x73` from `sub_246B4` at `0x246C8` (STR3 bit4 set) |
| Channel-3 divider | `PSCR1` `FFFFF404`, `TCR3` `FFFFF4AC` | `0x01`, `0x05` → tick = Pφ/64 = EXTAL/32 |
| Counter / compare | `TCNT3` `FFFFF4A0`, `GR3A` `FFFFF4A2` | both 0 at start; GR3A increments by `0x140` per IMI3A |
| Compare mode | `TIOR3A` `FFFFF4AB`, `TMDR3` `FFFFF484` | `0x12`, `0x00`; no clear on compare |
| Status clear | `TSR3` `FFFFF480` | ISR writes `0x7FFE` after read at `0x2043C` |
| Status flags | `FFFF8641` | bit7 set each ISR at `0x2045A`; bit6 from odd `FFFFB62C`; bit5 on `FFFFB62C==4` then reset; bits4/0 on `FFFFB62A==10` then reset |
| ISR dispatch | `sub_209A6` call | `0x20854` in every serviced IMI3A path |
| Callback gate | `FFFF8641.bit1`, `0x209C0–0x209C2`, `0x209F0` | worker runs only when bit1 is clear; bit1 set during the loop |
| Slot 41 | `0x21804` | `0x0002B380` (`loc_2B380`) in the 62-entry table at `0x21760` |
| PC1 pin | `PCDR_W` `FFFFF73E` bit1 | `PC1/RxD1` pin state; `PCCR_W` `FFFFF73C` = `0x0055` |
| HCAN selector ID 8 | `FFFF3DA9` (ch0), `FFFF3DAD` (ch1) | `0xFF` reset sentinel; mapped ID possible, including 8 from source byte `0x27` |
| Parser ID 8 | `0x1647C` | `0x000B7AA6` |
| Callback ID 8 | `0x16480` | `0x000B86C0` |
| Parser table dispatch | `0xB4B56` | ID from `FFFF3DA5`; `24 × ID` stride; call `0x163BC + 24 × ID` |
| `sub_B7A68` gate | `0xB7AB4`, `0xB7ABE` | called only when `(UWORD[FFFF3DB8] << 1) >> 8 == 0x40` |
| `FFFF3E28/2A` | `0x24D84/0x24D88`, `0xB8750/0xB8754` | written once at startup by `sub_24C70`; later by `sub_B86C0` |
| `sub_24C70` call | `INT_TRAPA62` `0x25062` | before recurring loop `0x2508E` |
| 0x24F48 entry | table `0x13AD8` index 1 | `0x24E50` → branch at `0x24E60` → `loc_24F48` |
| Timer1a trap | `0x10F4` | inherited VBR=0 → vector `0x1F8` → `0x264C` (`Poweron_Reset`) |
| Residual byte | `FFFFDCAA` | read only once at `0x271A`; compare with `0x81` gives r4=`0x40` or `0x04` |

### Pass criteria (static prediction met)

1. Startup writes `TIER3=0x000B` and `TSTR1=0x73` in the recorded order.
2. The first IMI3A compare occurs at the first TCNT3 wrap when TCNT3=GR3A=0 at start.
3. Each serviced IMI3A call reaches `0x20854` exactly one time.
4. The tenth serviced IMI3A call after counter initialization is the earliest bit4-group eligibility for slot 41.
5. `FFFF3DA9`/`FFFF3DAD` contain only `0xFF` or a mapped ID; ID 8 maps to parser `0xB7AA6` through `0x1647C`.
6. `sub_B7A68` is entered only through `0xB7ABE` when the `FFFF3DB8` high-bit test equals `0x40`.
7. The startup `FFFF3E28/2A` write runs before any HCAN callback write.
8. The `0x10F4` trap is reached with VBR=0 and dispatches to `0x264C`.

### Fail criteria (contradiction found)

1. `TIER3` is not `0x000B`, or IME3A bit0 is cleared later by an observed path.
2. A serviced IMI3A path returns before `0x20854`.
3. The first IMI3A occurs before any TCNT3 wrap while GR3A remains 0 at start.
4. `FFFF3DA9`/`FFFF3DAD` take a value outside `0xFF` and the mapped ID set.
5. `sub_B7A68` runs from a caller other than `0xB7ABE`, or with the `FFFF3DB8` test not equal to `0x40`.
6. `sub_B86C0` writes `FFFF3E28/2A` before `sub_24C70` completes in the same startup context.
7. The `0x10F4` trap runs with VBR=`0x20004` and dispatches to `0x201FC`/`0x21A9C`.

### Stop criteria

1. Stop on any request to change ROM, calibration, XML/XDF, A2L, LST or tooling for this check.
2. Stop on any live write, flash operation or bench action that is not separately authorized.
3. Stop if a bench result is needed to resolve an item that this package marks as open (absolute EXTAL, first interrupt time, accepted frame, FFFF82E0.bit6 latch transition, progression transition, flash handoff).
4. Do not convert a static expectation into an authorization decision. G1 remains an explicit user decision.

## Disposition

- M1, M1a, M1b, M2, M3, M4, M5 static checks are recorded with the limits above.
- M1c is closed by audit addendum V3.
- M6 package is prepared. G1 authorization is not granted.
- No ROM, calibration, XML/XDF, A2L, LST, workbook, scanner, tooling, live ECU or hardware changes were made. RECORD_ONLY.

## Addendum V1 — bench interface (2027-01-02)

The user stated that the bench session will use a Tactrix Openport J2534 adapter.

- A J2534 adapter gives bus frame access. It can send and receive CAN/ISO-TP and K-line frames. It can read and write through the vehicle diagnostic services.
- A J2534 adapter does not read internal SFR or RAM values. It does not probe pins. It does not measure clock frequency or interrupt time.
- So the M6 watch-list items split into two groups:
  - Bus-visible items can be checked with Openport: accepted frames, request/response traffic, timeouts, and the flash handoff as seen from the bus. This covers blockers 8 and 9, and part of blocker 7.
  - Internal items need a different method (debug interface or oscilloscope/logic analyzer): `TIER3`, `TSTR1`, `PSCR1`, `TCR3`, `TCNT3`, `GR3A`, `TSR3`, `FFFF8641`, `FFFF3DA9/AD`, `FFFF3E28/2A`, `FFFFDCAA`, `PCDR_W` pin, EXTAL frequency, first interrupt time, and E0.bit6. This covers blockers 2 to 6.
- This addendum records an interface fact only. It does not change any static result. It does not grant G1.


## Addendum V2 — user bench go decision and Openport J2534 run plan (2027-01-02)

### User decision recorded

- The user stated that blockers 2–6 are done, and that the work must go forward without them.
- Blockers 2–6 are recorded as CLOSED by user statement: board EXTAL frequency, first interrupt time, `PCDR_W` pin samples, SCI1 FER event, E0.bit6 / `FFFFDCAA`. No bench data for them is stored in the repo.
- The user instruction to go forward is recorded as the G1 go decision. It is a user statement only.
- No static result changes. RECORD_ONLY.

### Bench interface

- Adapter: Tactrix Openport J2534 (J2534 PassThru API).
- It gives bus frames only: CAN (ISO 15765-2) and K-line (ISO 9141 / KWP2000), through the J2534 filter, periodic-message and programming primitives of the driver.
- It does not read internal SFR/RAM and does not probe pins.

### Run plan (bus-visible checks only)

Pre-check (no ECU write):
1. Open the J2534 device. Read the adapter, driver and DLL version, and the protocol list.
2. Passive capture first. Listen on CAN at 500 kbit/s and on K-line at 10.4 kbit/s for 10 s after key-on. Record every frame.
3. Identify the link the ECU answers on. Do not assume it. Record link, ID/header and rate. These values are not pinned statically.

Check A — accepted frame and parser dispatch (blocker 8):
4. Static anchor: source byte `0x27` maps through `0x165F0[0x27]=0x08` to parser ID 8. Parser pointer `0x1647C` = `0xB7AA6`; callback `0x16480` = `0xB86C0`. Gate for `sub_B7A68`: high bits [15:7] of `FFFF3DB8` = `0x40`.
5. Send the request only after the passive capture is saved. Send the request that carries source byte `0x27`.
6. Pass: the ECU accepts the frame and answers, with no bus error. The response content has no static prediction; record it as observed. Fail: no answer, or a bus error.

Check B — timeouts:
7. Record the ECU answer timeout. No timeout constant is pinned in M1–M6; record the measured value and label it as measured.

Check C — progression transitions (blocker 7, bus-visible part):
8. Static expectation: progression 0→1 needs `PCDR_W.bit1` SET (`PC1/RxD1` line); progression 1→2 needs E0.bit6 from the SCI1 FER path with `PCDR_W.bit1` CLEAR. Both are internal items closed by the user statement.
9. With Openport, log only the bus-visible effect: a change in response content or session state, with timestamp.
10. Do not create a framing error by baud change or break. That is a bench action outside this plan.

Check D — flash handoff (blocker 9, bus-visible part):
11. Static anchor: `loc_24F48` writes `0x00FF` to `APC_POPCRE_B` (`FFFFF700`), polls bit0 of `FFFFF5CA`, calls `sub_24DB2`. The `0x10F4` trap goes to `0x264C` under inherited VBR=0.
12. Log the bus traffic when a programming session is requested. Record whether the ECU answers and whether the link changes.
13. Do not send any erase, write or program command. That needs a separate user authorization.

### Record format

14. For each session record: date and time, adapter and driver version, J2534 protocol, link, ID/header, rate, TX frames, RX frames, timeouts, and the raw log path. Save new logs as new files only.

### Pass / fail / stop

- Pass: the observed bus behaviour matches the item above.
- Fail: a response contradicts a static anchor. Record the raw frame and stop.
- Stop: the M6 stop criteria apply. No ROM, calibration, XML/XDF, A2L, LST, workbook or tooling change. No flash write without separate authorization.


## Addendum V3 — static safety correction to M6 bus-side plan (2027-01-02)

This addendum supersedes any interpretation of Addendum V2 that labels an OpenPort 2.0 `SNIFF_MODE` capture as electrically listen-only or treats Check A's “answer with no bus error” as a non-destructive safety pass.

### OpenPort capture mode

The user's identified OpenPort firmware is `1.17.4877`. The reverse-engineered OpenPort 2.0 protocol study, measured against that firmware and compared with Tactrix's DLL, reports that `SNIFF_MODE` is accepted but ignored: the CAN controller still acknowledges frames, and the study documents a transmit operation on a channel opened with the flag. Therefore:

- A J2534 `SNIFF_MODE` flag is not evidence of an electrically listen-only CAN connection.
- An RX-oriented capture may still make the adapter a second CAN participant by acknowledging frames.
- K-line passive behaviour must be validated separately; the CAN measurement does not establish K-line behaviour.
- Record the adapter/driver/DLL version and exact capture mode, but do not label a capture “passive/listen-only” unless independently validated.

Reference: [OpenPort 2.0 wire-protocol study, §§8 and 10](https://github.com/bisak/openport-j2534/blob/main/docs/PROTOCOL.md).

### Check A — source byte 0x27

The static mapping remains correct: source byte `0x27` maps through `0x165F0` to parser ID 8; parser pointer `0x1647C` resolves to `sub_B7AA6`; later callback pointer `0x16480` resolves to `sub_B86C0`. The ID-8 parser has conditional paths to the same watchdog/timer/exception-control routine, including the separate pending-callback route.

Consequently, a response with no bus error is not a non-destructive pass criterion. **Keep active Check A transmission on hold in the static phase.** Any later live evaluation is a separately supervised shop decision and is not authorized by this static addendum.

### Checks B–D

- **B — timeout:** no static timeout constant is established. A timeout is a measured result only and should not be represented as a target-derived value.
- **C — progression:** preserve the no-induced-framing-error rule. Bus-visible response changes cannot establish internal PC1/RxD1 level, SCI1 FER, `FFFF82E0.bit6`, or the progression word.
- **D — programming session:** session entry is an active state transition, even when no erase/write command follows. No programming-session request is part of this static work.

### Recovery boundary

Renesas SH7058F on-board programming documentation identifies `H'40` as the boot-protocol transition to programming/erasing state and states that this transition erases both the user MAT and user boot MAT. It is destructive and is not a boot-mode “presence” probe. The same application note has a prose/table inconsistency around `H'20` and `H'10`; resolve it against the exact applicable manual/device marking before any tuner-prepared script. No boot command script is authorized or supplied here.

References:
- [Renesas SH7058F on-board programming note, §5.1, Tables 5.1–5.2](https://www.renesas.com/en/document/apn/sh7058f-group-018-m-process-f-ztat-microcomputer-board-programming)
- [Renesas SH7058 hardware manual, §4.1, Table 4.1](https://www.renesas.com/en/document/mah/sh-2e-sh7058-f-ztat-tm-hardware-manual?r=1054746#page=114)

**Disposition:** static documentation correction only. No ECU, J2534, live bus, boot-mode, pin, RAM/SFR or flash operation was performed. This addendum does not amend the historical user-stated G1 entry in V2 into bench evidence or an authorization for this task.
