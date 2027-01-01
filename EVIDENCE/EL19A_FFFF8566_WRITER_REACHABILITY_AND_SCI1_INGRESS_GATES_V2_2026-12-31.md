# FFFF8566 Writer Reachability and SCI1 Ingress Gate Reconciliation V2

**Date:** 2026-12-31  
**Target:** stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N  
**Scope:** read-only static analysis of the pinned target listing and RAM byte/bit xref. No ROM, calibration, XML, XDF, or A2L content changed.

> **This V2 supersedes V1.** V1 incorrectly attributed parser-state clearing to the State-6 fill, treated the State-5 `0x34` arm as reached by the observed `0x81` handshake, and misidentified one E3 bit0 clear site. The corrected startup and state-transition analysis is below.

## 1. Executive result

The three conditional writers of `FFFF8566` remain present, but the current evidence separates their existence from ordinary Path-B reachability:

1. **Startup initialization:** `sub_2AA4` calls `sub_275C` at `0x2AC2`. Its RAM fills include `FFFF8212`, `FFFF821C`, `FFFF8220`, and the longword containing `FFFF82E3`. These initialize the parser state and RXI1 gate bytes to zero. The relevant fill is a startup/reset path, not the State-6 `0x80/0x08` fill.
2. **State progression:** from initial `U32[FFFF821C] == 0`, `sub_2B4A4` takes its state-0 branch when `FFFF82E0.bit5` is clear, calls `sub_2C18A`, then stores state 1. On the next dispatch, state 1 calls `sub_2C164`; that routine enters `loc_2C00E`, clears `FFFF82E3.bit3`, resets `FFFF8212`, preserves `FFFF82E3.bit0`, and the caller advances `FFFF821C` to 2.
3. **Correct RXI1 polarity:** `INT_SCI1_RXI1` calls `sub_2B9A4` only when `U32[FFFF8220] != 2`, `U8[FFFF8212] != 6`, and **both** `FFFF82E3.bit3` and `FFFF82E3.bit0` are clear.
4. **State-5 reachability is narrower than V1 stated:** the observed state-2-to-state-3 transition validates `FFFF8003 == 0x81`. With `FFFF8220 == 0`, the same `sub_2B4A4` invocation immediately selects State 5 and dispatches that unchanged `0x81) selector. The `0x81) arm builds a response; it does not turn the selector into `0x34`. The State-5 `0x34) copy arm exists, but a normal parser route that reaches it with `FFFF8003 == 0x34` has **not** been identified.
5. The State-6 `0x80/0x08` full fill remains a conditional zero writer covering `FFFF8566`, but its range starts at `FFFF8478` and does not clear parser fields below that address.

Do not assign physical engineering meaning or units to `FFFF8566`. These findings establish static code paths and conditions, not a live transaction or ordinary engine-control producer.

## 2. Startup RAM initialization

`Poweron_Reset` at `0x264C` has a path to `sub_2AA4` at `0x26BE`; the separate stack-setup path beginning at `0x26F8` also calls `sub_2AA4` at `0x2708`. The `sub_2AA4` routine calls `sub_275C` at `0x2AC2`.

`sub_275C` performs four-byte zero stores over these nominal intervals:

| Start | End-exclusive comparison | Relevant contents |
|---|---|---|
| `FFFF7000` | `FFFF7235` | startup RAM |
| `FFFF7238` | `FFFF7241` | startup RAM |
| `FFFF7244` | `FFFF7248` | startup RAM |
| `FFFF8000` | `FFFF825E` | includes `FFFF8212`, `FFFF821C`, `FFFF8220` |
| `FFFF8260` | `FFFF83CD` | includes `FFFF82E0..FFFF82E3` |
| `FFFF83D0` | `FFFF83E1` | startup RAM |
| `FFFF83E4` | `FFFF840D` | startup RAM |

The loops compare the incremented pointer against the end value after each dword store; the relevant parser addresses are well inside the listed intervals. Therefore the startup fill sets:
- `FFFF8212 = 0`;
- `U32[FFFF821C] = 0`;
- `U32[FFFF8220] = 0);
- `FFFF82E3 = 0), so bits 3 and 0 start clear;
- `FFFF82E0 = 0), including bit5.

This corrects V1's attribution. The State-6 fill does not initialize these parser fields; `sub_275C` does.

## 3. State-0 → state-1 → state-2 setup

`sub_2B4A4` reads `U32[FFFF821C]` at `0x2B4AE`.

### State 0 to state 1

For state 0, control reaches `loc_2B6DA`. It reads byte `FFFF82E0` through `FFFF82DC+4) and tests bit5 at `0x2B6E0–0x2B6E4). If bit5 is clear:
- it calls `sub_2C18A` at `0x2B6E8);
- the delay-slot path loads `R0=1) at `0x2B6EE);
- the store at `0x2B70E) writes `U32[FFFF821C]=1).

Startup `sub_275C` clears `FFFF82E0). In the audited fixed-base xref, no ordinary writer setting `FFFF82E0.bit5` was identified; the direct state-machine write at `0x2B55C` clears that bit. The state-0-to-1 branch is therefore statically available from the initialized condition, subject to any untraced indirect or external mutation.

### State 1 to state 2

When `U32[FFFF821C] == 1), `sub_2B4A4` calls `sub_2C164` at `0x2B670), then stores `U32[FFFF821C]=2) at `0x2B676).

`sub_2C164` sets SCI1 SCR control bits and branches to `loc_2C00E` (not `sub_2C004`). In `loc_2C00E`:
- GBR is set to `FFFF82D4);
- the masks at `0x2C046–0x2C04E` operate on GBR+0x0F, i.e. `FFFF82E3), clearing bits 7, 6, 5, 4, and 3. **Bit0 is preserved**;
- `FFFF8212` is written as zero at `0x2C062` (the preceding U16 store at `0x2C034` also clears `FFFF8210..FFFF8211)).

Thus the ordinary state-1 setup reinforces the permissive RXI1 values for bit3 and the independent 8212 gate; it does not set or clear E3.bit0. Do not attribute this sequence to `sub_2C004`: `sub_2C004` calls `sub_2C18A` and branches to `loc_2C1C0`, while `loc_2C00E` is reached from `sub_2C164`.

## 4. SCI1 RXI1 gates and E3 bit writers

`INT_SCI1_RXI1` at `0x2B82C` first calls `sub_2B88A`, then applies the following gates:

| Field | Test | Parser proceeds when |
|---|---|---|
| `U32[FFFF8220]` | compare equal to 2 at `0x2B844–0x2B850` | value is not 2 |
| `U8[FFFF8212]` | compare equal to 6 at `0x2B856–0x2B85A` | value is not 6 |
| `FFFF82E3.bit3` | `TST #8` / `BF/S` at `0x2B860–0x2B862` | bit is clear |
| `FFFF82E3.bit0` | `TST #1` / `BF` at `0x2B868–0x2B86A` | bit is clear |

If all conditions pass, the ISR calls `sub_2B9A4` at `0x2B86C`. TST sets T when the masked result is zero; BF/BF-S exits when the bit is set. The required E3 polarity is **clear/clear**, not set/set.

### E3.bit3

- `sub_2B792` with R4=0 clears bit3 using `AND #0xF7` at `0x2B7B0).
- With nonzero R4, `sub_2B792` can OR `0x08` at `0x2B7EA`, setting the parser inhibit/skip bit.
- `sub_2DE1C` has conditional bit3 set/clear operations at `0x2E3A8`, `0x2E470), and `0x2E4C2).
- State-6 `0xA0) handling in `sub_2D104` can call `sub_2B792` with R4=`0xA0` when `FFFF34B2.bit5` is clear.

Treat bit3 setters as parser inhibition, not receive enable.

### E3.bit0

`sub_2B88A` is called at RXI1 entry. Under its qualified SCI status / port-direction conditions it clears E3.bit0 with indexed `AND.B #0xFE` at `0x2B8B4` (R0=3 while GBR=`FFFF82E0`, so the effective address is `FFFF82E3`). The later `AND.B #0xFE` at `0x2B8D6` is **not** an E3 write: R0 has been set to zero at `0x2B8D2`, so that instruction clears `FFFF82E0.bit0`. No ordinary direct 0-to-1 setter for E3.bit0 was identified in the audited fixed-reference paths.

Other writes: `sub_2B4A4` at `0x2B614` clears E3.bit6 and preserves bits0/3; `sub_30688` sets bit6. `sub_2C004` does not clear E3; the E3 masks belong to `loc_2C00E` on the state-1 path above.

## 5. State-6 `0x80/0x08` fill is separate

The State-6 dispatcher `sub_2C2C0` reaches `loc_2C634` for `U8[FFFF8003] == 0x80` and `U8[FFFF8004] == 0x08`.

At `0x2C640–0x2C644`, the code tests `FFFF860D.bit5). SH-2 TST/BT semantics mean bit5 clear enters the full setup branch; bit5 set takes the short response.

`update_state_2F14_and_status_bits` is callback slot 3 (one-based) in the `sub_20DCE` callback table at ROM cell `0x21884). Selected state classes 2/3/4 set `FFFF860D.bit5` at `0x248B2`; other selected classes clear it at `0x248A6).

The full fill stores zero over nominal range `[FFFF8478, FFFFB614)` (start literal `0x13B00`, end literal `0x13B1C`), four bytes at a time. It includes `FFFF8566` and `FFFF860D), but it **does not include** `FFFF8212`, `FFFF821C`, `FFFF8220`, or `FFFF82E3`, all of which are below `FFFF8478`. After the fill, `sub_2C74E` temporarily enables SCI1 RE/RIE at `0x2C7A2` and later clears those bits at `0x2C81C`. The branch is a conditional target-data zero-fill and SCI setup, not the source of parser-state initialization.

## 6. State-5 dispatch and the `0x81` / `0x34` boundary

The direct caller map in the pinned listing has one callsite to `sub_2C220`, at `0x2B6F6` inside `sub_2B4A4`. The State-5 dispatcher checks `U8[FFFF8003]); selector `0x34` branches to `sub_2C574` at `0x2C242–0x2C246`.

However, the traced ordinary transition into State 5 is not a selector-`0x34` transition:

1. With outer state 2 and `FFFF8220 == 0`, `sub_2B4A4` checks the segmented checksum via `sub_2BD18`, then requires `FFFF8001` in `{0x10,0x11,0x01}`, `FFFF8002 == 0xFD), and **`FFFF8003 == 0x81`** before storing `U32[FFFF821C]=3) at `0x2B504).
2. The nonzero phase branch for `FFFF8220 == 1) or `3` also requires `FFFF8003 == 0x81` at `0x2B542–0x2B54C) before selecting state 3.
3. For state 3 and `FFFF8220 == 0`, the same `sub_2B4A4` invocation selects local state 5 at `0x2B680–0x2B688) and calls `sub_2C220` immediately. The unchanged selector remains `0x81` and is dispatched to `loc_2CBD8`, which builds an outgoing response in the `FFFF810A` message buffer. It does not change `FFFF8003) to `0x34`.
4. After the State-5 handler, the caller checks for selector `0xA1`; otherwise it stores outer state 4 at `0x2B70E). The observed `0x81` route therefore proceeds to state 4, not to a second State-5 `0x34` dispatch on the same buffer.

**Reachability disposition:** the `0x34` branch and generic copy helper are real conditional code, but the audited normal state-2 → state-3 → state-5 path uses `0x81` and does not reach that arm. No other producer of outer state 3 paired with State-5 selector `0x34` has been established. A separate control/indirect-write route remains possible, but is not proven. Do not claim that a packet-directed write to `FFFF8566` has been shown reachable in an ordinary accepted serial session.

### Selector-`0x34` copy semantics (conditional capability)

If State 5 is entered with `U8[FFFF8003] == 0x34`, `sub_2C574` calls `sub_2BD74` with effective offset zero (delay slot at `0x2C57E` is `MOV #0,R4`). The helper assembles a big-endian U32 destination from `FFFF8005..FFFF8008`; count is `FFFF8009`; payload begins at `FFFF800A). `sub_2BDA6` copies payload bytes to the supplied destination, rejects 8-bit source-index wrap (maximum non-wrapping count 250), and has no local destination-region whitelist. `sub_2BDEA` reads back the destination. This remains a conditional generic memory-copy capability, not proof of accepted transaction or live write.

## 7. Relation to the three `FFFF8566` writers

1. **State-6 `0x80/0x08):** conditional full zero-fill covers `FFFF8566`; not a parser-state clear.
2. **State-5 `0x34):** packet-supplied pointer/count/payload copy; generic helper has no local destination whitelist, but the ordinary state-3/State-5 route traced above is keyed on selector `0x81), so the `0x34) transaction path is not established.
3. **Registered service `0x74):** descriptor/CRC-based copy bounded to `[FFFF8500, FFFFBD00)`, which includes `FFFF8566). The required service state and an actual transaction remain unobserved.

No continuous normal engine-control writer for `FFFF8566` has been established.

## 8. Limits and disposition

Still unobserved:
- live execution of the State-6 fill or any of the pointer-directed copies;
- an accepted selector-`0x34` transaction targeting `FFFF8566`;
- another outer-state-3 producer / alternate route that reaches the `0x34` State-5 arm;
- global session/authorization semantics for the Path-B serial protocol;
- an actual registered service-`0x74` transfer;
- physical engineering meaning or units of `FFFF8566`.

**Disposition:** keep `FFFF8566` raw. Retain all three conditional writer mechanisms, but mark ordinary Path-B selector-`0x34` reachability **unproven**. The controlling RXI1 polarity is E3 bits3/0 clear; parser initialization comes from `sub_275C`, followed by the state-0/1 setup sequence, not the State-6 fill. `WO90391` remains OPEN/P1.

**Source anchors in pinned listing:** `sub_275C` / `sub_2AA4` at ROM `0x275C` / `0x2AA4`; startup calls `0x26BE`, `0x2708`; state transitions and dispatch `0x2B4A4–0x2B72A`; SCI1 RXI1 `0x2B82C–0x2B86C); state-1 setup `sub_2C164` / `loc_2C00E`; State-6 fill `loc_2C634); State-5 dispatch `sub_2C220` / `sub_2C574`.


## 9. 2027-01-01 — Erratum: 0x80/0x08 setup dispatch, bit5 polarity and second fill interval

This section supersedes the incorrect dispatch and polarity statements in §§5 and 8 above.

- The relevant outer dispatch uses the R6==5 branch at 0x2B6F0–0x2B6F8 to call sub_2C220. sub_2C220 handles FFFF8003==0x80 and FFFF8004==0x08, routing to loc_2C634. The separate R0==6 branch at 0x2B710–0x2B718 calls sub_2C2C0; it is not this entry.
- TST #0x20 / BT loc_2C652 at 0x2C640–0x2C644 means FFFF860D.bit5 set enters the full setup/fill and subsequent poller. Bit5 clear takes the short sub_2C6DA(R4=0x80) response path. The earlier reverse-polarity statement is withdrawn.
- The full path zero-fills both [FFFF8478, FFFFB614) and [FFFF1000, FFFF3B86). The latter is based on MEM[0x13B08]=FFFF1000 through MEM[0x13AFC]=FFFF3B86; its zero-longword loop at 0x2C6A8 includes FFFF1E6C. The setup therefore conditionally clears FFFF1E6C.bit5 in addition to the FFFF8566 byte covered by the first interval.
- The 0x80 selector receives a two-byte header in sub_2B9A4 without requiring phase 1/3; selector 0x34 requires U32[FFFF8220] equal to 1 or 3 for its two-byte header. The poller inside sub_2C74E reaches sub_2C574 at 0x2C90E after the temporary SCI1 receive window.
- The previous claim that the poller command arrived through sub_2C2C0 is corrected to the sub_2C220 route. The later 0x34 edge remains a conditional copy capability, not evidence of an accepted transaction or a write to FFFF8566.

The existing State-5 normal-transition boundary remains unchanged: the observed ordinary state-2-to-state-3 path carries selector 0x81, not selector 0x34. The newly joined path is the separate 0x80/0x08 bootstrap into sub_2C74E, followed by a subsequent selector-0x34 receive. Do not merge these as one normal State-5 0x34 transition.


## 10. 2027-01-01 — Final branch-polarity correction for FFFF860D.bit5

This section supersedes the incorrect FFFF860D.bit5 polarity in §9 above. The earlier §5 description, which states that bit5 clear enters the full State-6 setup and bit5 set takes the short path, is correct.

At 0x2C642–0x2C644, the target executes TST #0x20,R0 followed by BT loc_2C652. On SH-2E, TST sets T when the masked result is zero, and BT branches when T=1. Consequently:

- FFFF860D.bit5 CLEAR → branch to loc_2C652 → full setup and zero-fill.
- FFFF860D.bit5 SET → fall through → sub_2C6DA(R4=0x80) short-response path.

Thus the full-fill path is taken when bit5 is clear, not set. The previous §9 polarity statement is withdrawn. The full fill also clears FFFF860D as it lies inside the first fill range.

This uses the Renesas SH-2E Software Manual's TST, BT and BT/S definitions (§§7.2.11–7.2.12 and 7.2.66):
https://www.renesas.com/en/document/mas/sh-2e-software-manual


## 2027-01-01 — Corrective update: FFFF82E3.bit0 has a direct state-2 setter

This supersedes the preceding statement that no direct E3.bit0 setter was identified.

The pinned Stage-16 listing shows a second, GBR-indexed transition in sub_2BEAC. At 0x2BF48, OR.B #1,@(R0,GBR) executes in the delay slot of BRA loc_2BF76. The preceding code at 0x2BF40–0x2BF46 loads R2=0xFFFFFFC3 and then R0=0xC3; GBR was set to FFFF8220 at 0x2BEAE–0x2BEB0. The effective destination is therefore FFFF8220+0xC3 = FFFF82E3, and the instruction sets bit0.

The setter requires all of the following:
- U32[FFFF8224] == 2.
- PCDR_W.bit1 == 1; TST #2 at 0x2BF0A followed by BT loc_2BFB2 sends the clear case to the alternate branch.
- U8[FFFF82E5] is 2 or 3 inclusive; the compare/branch pairs at 0x2BF1A–0x2BF22 reject values below 2 or above 3.
- U8[FFFF8405].bit2 == 1; TST #4 at 0x2BF28 and BF loc_2BF38 enter the setter branch on a nonzero bit. If the bit is clear, the other branch sets FFFF82E0.bit5 and phase U32[FFFF8220]=1, without setting E3.bit0.

The state-2 path clears FFFF82E0.bit6 at 0x2BF12 before these tests. The E3 setter branch writes zero to SCI1 SMR1 and 0x3B to SMR1+1 at 0x2BF3E/0x2BF42, then sets E3.bit0 in the 0x2BF48 delay slot. The common tail commits progression U32[FFFF8224]=5 at 0x2BFDE.

The previously identified sub_2B88A@0x2B8B4 transition clears E3.bit0 under the FER and PCDR_W.bit1-clear gates, then sets FFFF82E0.bit6. Consequently E3.bit0 has both an identified conditional clear and an identified conditional set; do not call the latter a generic restoration or assert that a normal clear/set cycle occurs at runtime.

The RXI1 parser still requires E3.bit3=0 and E3.bit0=0, in addition to phase not 2 and FFFF8212 not equal to 6. The FER path's clear makes the bit-0 gate permissive; the state-2 setter sets the inhibit bit again under its separate gates. The external PC1 signal, live counter/status values, exact event ordering and accepted RXI1 frame remain unobserved.


## 2027-01-01 — Progression-state-5 return, FER re-entry, and HCAN1 overlay qualification

The local sub_2BEAC progression transition is now resolved, with a newly found shared-memory caveat.

### State 5 and state 1
- The state-2 E3.bit0 setter sets R1=5 at 0x2BF78 and commits U32[FFFF8224]=5 at 0x2BFDE.
- On the next sub_2BEAC invocation, if the full U32[FFFF8224] still equals 5, CMP/EQ #5 at 0x2BFD6 passes; R1 is set to 1 at 0x2BFDA and stored at 0x2BFDE. State 5 is a one-invocation bridge.
- With progression 1, sub_2BEAC tests FFFF82E0.bit6 at 0x2BEDA–0x2BEDE. Clear means wait in state 1. Set means clear E0.bit6 at 0x2BEEA, reset FFFF82E5=0 at 0x2BEFA, and commit progression 2 at 0x2BFDE.
- sub_2B88A is called at 0x2B83E by the shared SCI1 ERI1/RXI1 entry. Its FER=1 and PCDR_W.bit1=0 arm clears E3.bit0 at 0x2B8B4 and sets E0.bit6 at 0x2B8B8. The progression-1 consumer does not itself clear E3.bit0.

### RXI1 eligibility after the FER helper
The common ISR calls sub_2B88A before the parser gates. If U32[FFFF8220]==2 it diverts to sub_33D30. Otherwise ordinary sub_2B9A4 parsing requires FFFF8212!=6 and E3 bits3/0 both clear.

In the FER arm, after clearing E3.bit0 and setting E0.bit6:
- If FFFF8212==6, it takes the reset path and writes FFFF8212=0.
- Otherwise, if E3.bit3 is clear, it clears SCI1 SCR with mask 0x5B and writes FFFF8212=0.
- If FFFF8212!=6 and E3.bit3 is set, it leaves FFFF8212 alone; the later parser gate still rejects on bit3.

Thus FER can clear bit0 and make FFFF8212 permissive, but it does not clear E3.bit3. sub_2B792 has parameterized bit3 set/clear behavior (R4=0 takes AND #0xF7); its many callers have not been linked to this progression cycle.

### HCAN1 status overlay on the same FFFF8224 longword
The separate HCAN1 receive ISR path at 0x4304–0x43A8 copies an accepted mailbox frame, calls sub_33FE, and calls sub_3DDE at 0x435A unless the selector result is 0x40. The sub_3DDE accepted path requires:
- FFFF8224.bit5 initially clear;
- frame byte [R4+8]==8;
- the first frame byte's high nibble nonzero and its value 1..7.

It sets FFFF8224.bit5, copies seven bytes to the selected 0x4D70 destination, then sets FFFF8224.bit4 and bit6. Since FFFF8224 is also read as a 32-bit progression value by sub_2BEAC, this HCAN1 path overlays its high byte. If that happens after the state-2 branch commits value 5, the longword no longer equals 5 and the next state-5-to-1 comparison fails.

sub_3458 clears bit5 with AND #0xDF at 0x352C–0x352E or 0x3552–0x3556; these specific operations do not clear bits4/6. The HCAN1 bit4/bit6 consumer/reset lifecycle and any mutual-exclusion rule between the HCAN1 status byte and SCI1 progression remain unclosed.

**Disposition:** state 5 -> 1 is proven only if the full U32[FFFF8224] is still exactly 5 on the next sub_2BEAC call. State 1 -> 2 is conditional on the FER-produced E0.bit6 latch. RXI1 is only permissive after FER when bit3 is already clear and phase is not 2. A normal live cycle, accepted HCAN1 packet, live FER, and accepted RXI1 frame are unobserved. This does not close the work order; keep OPEN. No ROM or hardware modification.


## 2027-01-01 — Corrective addendum: HCAN1 FFFF8224 status cleanup and state-5 caveat

This addendum refines the §23 statement that the CAN-side FFFF8224 bits4/5/6 cleanup lifecycle was wholly unknown. Two service-side consumers are now identified; the bit4 reset path remains unconnected.

### Periodic sub_36A6 service consumes FFFF8224.bit6

The timer/service routine sub_36A6 has a direct call at 0x0E76 from the periodic service sequence at loc_E74. In sub_36A6, GBR=FFFF8220. At 0x37BA–0x37BE it reads byte FFFF8224 and tests bit6:
- If bit6 is clear, BT loc_37EC skips this service arm.
- If bit6 is set, the code falls through, clears bit6 with AND #0xBF and stores the byte at 0x37D2–0x37D6.
- It then calls sub_3458 at 0x37E8, with R4=1 in the delay slot at 0x37EA.

This is a resolved periodic service-side clear path for FFFF8224.bit6, not just a hypothetical reset. It does not by itself prove the HCAN1 message is accepted or that this service runs after the CAN write in a particular event ordering.

### sub_3458 has conditional FFFF8224.bit5 clear paths

sub_3458 uses GBR=FFFF821C, so its dword_8224 byte access is FFFF8224. It clears bit5 with AND #0xDF at 0x3528–0x352E or at the alternate branch 0x3552–0x3556. Those are conditional paths; do not claim every call clears bit5. Its demonstrated masks do not clear bit4.

### Separate routine at 0x360E clears bit4, but its caller is unresolved

A separate, unlabeled routine begins at 0x360E. With GBR=FFFF821C, it sequentially masks the FFFF8224 byte:
- 0x365C–0x3660: AND #0x7F (bit7 clear).
- 0x3662–0x3666: AND #0xBF (bit6 clear).
- 0x3668–0x366C: AND #0xDF (bit5 clear).
- 0x366E–0x3672: AND #0xE7 (bits4 and3 clear).
- 0x3674–0x3678: AND #0xFB (bit2 clear).
- 0x367A–0x367E: AND #0xFD (bit1 clear).
Bit0 is preserved by these masks.

This routine supplies an explicit software clear for bit4, which is set by sub_3DDE@0x3E42–0x3E44. However, the pinned listing review did not resolve a direct call site or a fixed ROM function-pointer entry to 0x360E. Do not attribute this reset to sub_36A6 or claim it necessarily runs after an HCAN1 receive. Its activation and timing remain unknown.

### Consequence for Path-B progression

The CAN receive path sub_3DDE can set FFFF8224 bits5,4,6. The periodic sub_36A6 service can clear bit6; sub_3458 can clear bit5 on its qualified branches; the separate routine at 0x360E can clear bit4 if invoked. Since the full 32-bit U32[FFFF8224] is compared by sub_2BEAC, residual bit4 still prevents the exact state-5 comparison (CMP/EQ #5 at 0x2BFD6) from succeeding. Therefore:
- The local 5 -> 1 instruction path is proven only if the entire longword still equals 5 on the next sub_2BEAC call.
- A CAN status overlay is not necessarily permanent: bit6 has a periodic consumer, and bit5 has conditional cleanup.
- Complete high-byte cleanup is not established in a normal sequence because the bit4-clear routine's caller is unresolved. A runtime 5 -> 1 progression after an accepted CAN status frame remains unproven.

No accepted HCAN1 message, executed reset-at-0x360E path, live SCI1 FER event, accepted RXI1 frame, or actual Path-B progression cycle was observed. No ROM/calibration/XML/XDF/A2L/LST/tooling/hardware change.
