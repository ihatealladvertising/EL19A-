# Path-B SCI1 poller, state-gate and flash-handoff reconciliation — V1

**Date:** 2026-12-31  
**Target:** stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f9d5f64fd6a`  
**Pinned annotated listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## 1. Executive result

This pass integrates the earlier V19 / WO90266 observation of a second selector-`0x34` call edge with the later V2 SCI1 receive-buffer and gate corrections. It also resolves the IPR subfield mapping against the Renesas SH7058 manual.

1. `FFFFED14 |= 0x0F00` sets SCI1's IPRK priority field, bits 11–8, to level 15. With the target's SR interrupt mask at level 14, SCI1 interrupts are eligible. `FFFFED16 |= 0x00E0` sets WDT's IPRL bits 7–4 to level 14; it is not another SCI1 setting.
2. In addition to the State-5 `sub_2C220` dispatcher, the poller region around `0x2C760` has an independent selector-`0x34` comparison and direct call to `sub_2C574` at `0x2C90E–0x2C910`. This second call edge is recorded in V19 and WO90266; the present report joins it to the V2 RDR1 staging and receive-gate trace.
3. The poller is reached through the State-6 `0x80/0x08` service setup when `FFFF860D.bit5` is clear. It temporarily enables SCI1 RE/RIE, allows the ISR to receive into the shared message buffer if its gates pass, then clears RE/RIE before the later validation/selector-dispatch logic.
4. The second route is therefore a structurally connected, conditional receive-to-copy-handler path. It is not a captured or accepted transaction. In particular, the producer that supplies `FFFF8220` values 1 or 3 for the `0x34` two-byte-header phase remains unlocated, and the broader session/authorization conditions remain unresolved.
5. No completed target-specific copy into `FFFF1800..FFFF1848`, `FFFF83D3`, or `FFFF85FC`, no valid four-byte handler pointer, and no dynamic call to `0x4B34` is established. The flash handoff remains OPEN.

## 2. IPR mapping — resolved

The Path-B setup writes `0x0F00` to `FFFFED14` and `0x00E0` to `FFFFED16`, then establishes the CPU SR interrupt mask at level 14.

Renesas SH-2E SH7058 Hardware Manual, Rev. 3.0:
- Table 7.3 identifies SCI1 ERI1 (vector 204), RXI1 (205), TXI1 (206) and TEI1 (207) as sharing IPRK bits 11–8. The fixed within-field rank is ERI1, RXI1, TXI1, TEI1.
- Table 7.3 identifies WDT ITI (vector 224) as using IPRL bits 7–4.
- Section 6.4.3 states that a maskable interrupt is accepted only when its priority is higher than the SR interrupt mask.

Consequent register interpretation:

| Target write | Register field | Result |
|---|---|---|
| `FFFFED14 |= 0x0F00` | IPRK bits 11–8 | SCI1 group priority = 15 |
| `FFFFED16 |= 0x00E0` | IPRL bits 7–4 | WDT priority = 14 |
| SR mask | `I3–I0` | level 14 |

SCI1 priority 15 exceeds mask 14 and can be accepted. WDT priority 14 equals the mask and is not accepted while that mask remains in force. The within-SCI1 rank still determines ordering among simultaneous SCI1 sources; it does not make the four sources independently programmable.

Manual source: [Renesas SH-2E SH7058 F-ZTAT Hardware Manual, Table 7.3 and §6.4.3](https://www.renesas.com/en/document/mah/sh-2e-sh7058-f-ztat-tm-hardware-manual?r=1054746#page=156).

## 3. The alternate poller route to `sub_2C574`

### 3.1 Setup and receive window

- State-6 dispatcher `sub_2C2C0` recognizes outer selector `FFFF8003 == 0x80` and second byte `FFFF8004 == 0x08`, then enters `loc_2C634`.
- `loc_2C634` tests `FFFF860D.bit5`. The `TST #0x20` / `BT` polarity means bit5 **clear** takes the full setup branch; bit5 set takes the short-response branch.
- The full setup sets `FFFF82E2.bit7`, writes the IPR/SR settings above, and reaches the polling region beginning around `0x2C760`.
- At `0x2C7A2`, the poller sets SCI1 SCR1 `RE` and `RIE` (`OR 0x50`). At `0x2C81C`, it clears both (`AND 0xAF`). The window is temporary, not a persistent reset-time enable.
- During that window, `INT_SCI1_RXI1` can call `sub_2B9A4` only when `U32[FFFF8220] != 2`, `U8[FFFF8212] != 6`, `FFFF82E3.bit3 == 0`, and `FFFF82E3.bit0 == 0`.

### 3.2 Buffer staging and later dispatch

`sub_2B9A4` reads SCI1 RDR1 and stages one accepted byte stream according to `U32[FFFF8218]`: state 0 into `FFFF8000+index`, state 1 into `FFFF8003+index`, state 2 into `FFFF8005+index`, and state 3 into `FFFF8104`. For the selector-`0x34` framing path, state 1 selects a two-byte header when `U32[FFFF8220]` is 1 or 3; it then advances to state 2 for the destination/count/payload body.

The poller later reads `FFFF8003` at `0x2C828`; after its `0x80` comparison path, it compares the selector with `0x34` at `0x2C90A` and branches to `sub_2C574` at `0x2C90E–0x2C910`. The V19 listing review documents this as a second callsite independent of `sub_2C220`.

Because the polling routine clears RE/RIE at `0x2C81C` before its later selector dispatch, the intended static ordering is receive window first, then poll/validate/dispatch. The code contains timer polling through `FFFFF430` and a call to `sub_2BD18`; however, the exact relation between a successful checksum result and a particular data-bearing `0x34` transaction has not been proven.

### 3.3 Copy sink contract

At the shared `sub_2C574` entry, the delay slot at `0x2C57E` supplies `R4=0` to `sub_2BD74`. The effective command layout is therefore:

| Buffer bytes | Use |
|---|---|
| `FFFF8003` | selector `0x34` |
| `FFFF8004` | second header byte; not tested by this handler |
| `FFFF8005..FFFF8008` | big-endian destination pointer |
| `FFFF8009` | byte count |
| `FFFF800A..` | copy payload |

`sub_2BDA6` copies the body byte by byte and checks source-index wrap, allowing at most 250 bytes without wrap. It has no local destination-range whitelist. `sub_2BDEA` reads the destination back for comparison. These are static conditional copy semantics, not proof of a write to a flash-related address.

## 4. Receive-state producers and their present limits

| Field | Established behavior / writer | Remaining boundary |
|---|---|---|
| `FFFF860D.bit5` | `sub_24740` / callback slot 3 in the `sub_20DCE` 122-entry callback table sets bit5 when selected `U32[FFFF2F14]` is 2, 3 or 4; otherwise it clears bit5. Bit5 clear permits the full State-6 setup. | The upstream producer and operational meaning of `FFFF2F14` are not established. Treat bit5 as a state-class interlock, not proven session authentication. |
| `FFFF8212` | RXI1 skips parsing only when this byte equals 6. Startup and the State-1 setup clear it. Other writers include the `0x2D34C–0x2D35A` threshold branch and selector-`0x22` parser `sub_2E97C`. | Multiple contexts write it; no single global authorization meaning is justified. |
| `FFFF8220` | Separate U32 protocol/phase field, not the outer `FFFF821C` dispatcher state. RXI1 diverts to `sub_33D30` at value 2. The `0x34` two-byte-header route needs value 1 or 3; zero has a different state-machine use. | The producer that establishes 1 or 3 for the receive framing path remains unresolved. This is the most important static state-producer gap for completing the alternate poller chain. |
| `FFFF82E3.bit3` | Clear permits RXI1 parsing; set inhibits/skips it. `sub_2B792` and `sub_2DE1C` have conditional set/clear operations; State-1 setup clears it. | State meaning is parser inhibition, not authentication. |
| `FFFF82E3.bit0` | Clear permits RXI1 parsing; `sub_2B88A` has qualified clear operations. Startup initializes it clear. | No ordinary direct 0-to-1 writer is identified in the bounded direct-reference review; indirect or other-context writes are not globally excluded. |

Do not reuse the superseded gate polarity from earlier V1 notes: the controlling V2 trace establishes that both E3 bits must be **clear** for the `sub_2B9A4` receive-parser call.

## 5. Authorization boundary

`sub_2BD18` is an additive segmented checksum over the staged message regions. It establishes framing/integrity checking, not a cryptographic MAC or keyed-session authorization. The `0x34` copy helper itself does not range-check the destination, but absence of a local whitelist does not prove the absence of all caller-level or session-level constraints.

The `FFFF860D.bit5` callback is state-class dependent, not a demonstrated password, key, diagnostic-session bit or flash-write permission. Likewise `FFFF8212`, `FFFF8220`, and E3 are receive/parser state controls with distinct semantics. The global session authorization model remains unproven.

## 6. Remaining flash-handoff chain

The following are separate conditional capabilities and must not be joined as if a transaction had been observed:

1. **Command-copy capability:** `sub_2C574` can write packet-supplied bytes to a packet-supplied RAM destination, subject to receive, polling and protocol-state conditions.
2. **Flash primitive:** ROM routine `0x4B34` is already identified. It uses the SH7058 flash controller and invokes RAM-resident routines at `FFFF1820` and `FFFF1810`. No call edge from `sub_2C574` to `0x4B34` has been found.
3. **TRAPA handler selection:** Service `0x71` at `loc_154E` requires `UWORD[FFFF8230] == 0x40` and `U8[FFFF83D3] == 2`, loads VBR from `FFFF8504`, then executes `TRAPA #0x3E`. With VBR set to `FFFF8504`, the vector slot is `FFFF85FC`; its complete four-byte handler pointer remains unknown.
4. **Potential descriptor copy:** Service `0x74` / `sub_1C5C` has a CRC-validated, range-limited copy into `[FFFF8500, FFFFBD00)`, which includes `FFFF85FC`. The startup state has `FFFF83AD.bit3` set for this path. No live descriptor selecting the handler slot, full pointer installation, or runtime dispatch has been demonstrated.
5. **State prerequisite:** Stock code paths identified for `FFFF83D3` write 0 or 1, not 2. A packet-directed copy could in principle supply a different value, but no accepted target-specific write to `FFFF83D3` is observed.

Still unproven are valid bytes in `FFFF1800..FFFF1848`, a complete valid pointer at `FFFF85FC`, the state transition that meets service `0x71` conditions, and a dynamic handler call that reaches `0x4B34`.

## 7. Updated disposition and next discriminators

- **Closed:** IPRK/IPRL field mapping and resulting SCI1-vs-WDT priority interpretation.
- **Reconciled:** two static `0x34 → sub_2C574` call edges: State-5 dispatcher `sub_2C220`, and the State-6 poller at `0x2C90E`. The latter now joins to the V2 RDR1 staging path as a conditional code-flow candidate.
- **Partially reconciled:** `FFFF860D.bit5` writer and branch polarity. Upstream `FFFF2F14` class producer/semantics remain open.
- **Open:** producer of `FFFF8220` values 1/3; broader acceptance/session gates; accepted packet and target-specific RAM writes; valid flash micro-ROM staging; complete `FFFF85FC` handler pointer; and dynamic `0x4B34` invocation.

**Disposition:** RECORD_ONLY. Keep WO90391 OPEN/P1. No ROM, calibration, XML/XDF, A2L, LST, workbook, scanner, or tooling changes; no live ECU transaction or hardware flash operation was performed.

## 8. 2027-01-01 — Poller entry, fill-range and gate-polarity erratum

This addendum corrects the earlier §3/§4 descriptions in this report.

### Correct dispatch entry

The 0x80/0x08 branch is not reached through the separate dispatch-index-6 call to sub_2C2C0. The relevant caller at 0x2B6F6–0x2B6F8 invokes sub_2C220 when the dispatch index R6==5. sub_2C220 routes selector FFFF8003==0x80, subcommand FFFF8004==0x08, to loc_2C634. The dispatch-index-6 call at 0x2B716–0x2B718 to sub_2C2C0 is a separate branch.

### Correct FFFF860D.bit5 polarity

At 0x2C640–0x2C644, TST #0x20 followed by BT loc_2C652 means:
- bit5 SET enters the full setup and sub_2C74E polling path;
- bit5 CLEAR calls sub_2C6DA(R4=0x80) and returns without entering the poller.

The previous statement that bit5 clear enters the full setup is wrong and is superseded. The callback-slot-3 writer sets bit5 for FFFF2F14 classes 2/3/4 and otherwise clears it; this is a one-shot state-class setup gate, not proven session authentication. The full path zero-fills a range containing FFFF860D itself, so the tested gate is consumed by the bulk clear.

### Second bulk-clear interval and BFR7B byte

The full setup performs two zero-longword loops, not just the high-memory interval:

1. [FFFF8478, FFFFB614), from pointers at ROM 0x13B00 / 0x13B1C;
2. [FFFF1000, FFFF3B86), from pointers at ROM 0x13B08 / 0x13AFC.

The second interval includes aligned dword FFFF1E6C. The loop at 0x2C6A8 stores zero longwords at four-byte increments, so this setup conditionally clears FFFF1E6C.bit5 as well as the other bytes in that dword. This is a new target-side range-writer finding, not a fixed-address-xref row.

### Header bootstrap and later 0x34 receive

In sub_2B9A4, an initial selector byte 0x80 is assigned a two-byte header independently of the FFFF8220 phase value. The later selector 0x34 is assigned a two-byte header only when U32[FFFF8220] is 1 or 3. This permits the 0x80/0x08 bootstrap request to precede the phase-1/phase-3 framing needed by the later poller-delivered 0x34 command.

The bit6 setter from §14 statically feeds the phase progression: sub_2B88A at 0x2B8B8 sets FFFF82E0.bit6 on its qualified SCI1/PCDR path; sub_2BEAC consumes it at progression state 1 and then writes phase 1/3 under subsequent counter and PCDR gates. PCDR bit1 has opposite observed gates at progression-state 0 and at the bit6 setter (state-0 advance requires PCDR bit1 set; the bit6 setter requires it clear). Its runtime transition and direction remain unresolved.

### Updated status

The second selector-0x34 edge at 0x2C90E now has a static setup route through sub_2C220 → loc_2C634 → sub_2C74E, and the range-loop clear of FFFF1E6C is identified. No accepted frame, packet destination, payload byte, runtime memory write or flash handoff is observed. Keep the latter boundaries open.


## 9. 2027-01-01 — Final branch-polarity correction for FFFF860D.bit5

This section supersedes the incorrect polarity statement in §8 above.

The pinned instruction sequence at 0x2C640–0x2C644 is:

- 0x2C640: MOV.B @R6,R0, where R6=FFFF860D.
- 0x2C642: TST #0x20,R0.
- 0x2C644: BT loc_2C652.

The Renesas SH-2E Software Manual specifies that TST sets T=1 when the AND result is zero, and BT branches when T=1. Therefore:

- FFFF860D.bit5 CLEAR → T=1 → branch to loc_2C652 → full RAM-clear / SCI1 setup / sub_2C74E polling path.
- FFFF860D.bit5 SET → T=0 → fall through to sub_2C6DA(R4=0x80) → short response / return path, without the full poller.

The earlier §8 claim that bit5 set enters the full setup was wrong and is withdrawn. The initial executive description in §1 (full setup when bit5 is clear) is correct. Because the full setup zero-fills a range containing FFFF860D itself, the gate is consumed by that operation.

The same TST/BT rule also validates the separate sub_2B88A status-gate reading: TST #0x10 followed by BT branches away when SSR1.bit4 is clear, so the FFFF82E0.bit6 setter requires that status bit set.

Source: Renesas, SH-2E Software Manual, §§7.2.11–7.2.12 and 7.2.66:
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


## 2027-01-02 — V5 correction: poller-tail outer-state ancestry

The prior statement in this report that the poller at `0x2C90E` is reached through the State-6 `0x80/0x08` service setup was incorrect. The direct listing chain is:

- `sub_2B4A4` outer State 5 calls `sub_2C220` at `0x2B6F8`.
- Within `sub_2C220`, selector `0x80` / subcommand `0x08` branches to `loc_2C634` at `0x2C29A`.
- `loc_2C634` calls `sub_2C74E` at `0x2C6CC`; this is the only direct caller of `sub_2C74E` and `0x2C29A` is the only direct branch-in to `loc_2C634`.
- `sub_2C74E` later dispatches selector `0x34` to `sub_2C574` at `0x2C90E`.

This is a second `sub_2C574` call site, but it remains an outer-State-5 descendant. Outer State 6 separately calls `sub_2C2C0` at `0x2B718`; the state-6 dispatcher is not the `loc_2C634` caller. Use `EVIDENCE/EL19A_SUB2C574_SECOND_CALLSITE_STATE5_TAIL_RECONCILIATION_V5_2027-01-02.md` for the exact callsite/boundary audit. The temporary SCI1 RE/RIE and checksum findings remain intact. RECORD_ONLY; no live receive or programming activity was performed.