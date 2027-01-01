# EL19A Path-B FFFF82E0.bit6 first-seed and SCI1 error-latch reconciliation V3

> **Selected-boot initialization correction, 2027-01-01:** Section 2.1 correctly describes the `sub_275C` zero-fill on the `Poweron_Reset → loc_26BE → sub_2AA4` fallback branch, not the selected f501 boot branch. The selected VBR=`0x20004` route instead calls `sub_24C70` from `INT_TRAPA62` at `0x25062`; its zero-longword loop clears `[FFFF8000, FFFF8474)`, including E0/E1/E3 and the Path-B state/progression fields. Therefore the normal selected f501 route does start these fields at zero, but the responsible initializer is `sub_24C70`, not `sub_275C`. See `EL19A_PATH_B_ALT_SCHEDULER_RAM_INITIALIZATION_AUDIT_V1_2027-01-01.md`. The ISR writer at `0x2B8B8` and its FER/PCDR conditions remain valid.


**Date:** 2027-01-01  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058-SH705822N / 1 MiB  
**Target SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f9d5f64fd6a  
**Listing:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst  
**Listing SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
**Controlling source:** latest 2027-01-01 instruction reconciliation in CONTROL/WO90391.md, plus the pinned Stage-16 LST.  
**Disposition:** RECORD_ONLY. No ROM/calibration or tooling changes.

> **Supplemented by V4:** the SCI1 framing-error latch documented here remains valid. V4 adds the independent phase-zero State-5 selector-`0x80/0x19` packet-copy candidate and corrects its exact source offset to `FFFF800A`; consult V4 for the expanded first-seed mechanism inventory.

> **V3 supersedes the State-4 / first-seed conclusions in V2** `EL19A_PATH_B_FFFF82E0_BIT6_STATE4_REENTRY_AND_BOOTSTRAP_AUDIT_V2_2027-01-01.md`. V2 inverted the phase-zero State-5 branch, incorrectly required E1.bit4 set for the ordinary State-4 path, and missed the RMW at `0x2B8B8`. Use this V3 and the latest controlling WO90391 addenda.

## 1. Executive result

The first-seed source for `FFFF82E0.bit6` is now identified statically: the SCI1 error/RX interrupt handler calls `sub_2B88A` before its parser-state gates, and `sub_2B88A` contains a qualified read-modify-write that sets the bit:

```
0002B8B6  E0 00    mov     #IVECT1, r0       ; R0 = 0
0002B8B8  CF 40    or.b    #h'40, @(r0,gbr)  ; GBR = FFFF82E0; set E0.bit6
```

This is not a packet-directed destination write. It is a fixed, indexed-by-GBR status-latch setter in the SCI1 ISR path. Its conditions are:
- `SSR1 & 0x38 != 0` (at least one of the receive-error status bits 5, 4, or 3 is set);
- `SSR1.bit4 == 1` specifically (SH7058 SSR1 framing-error flag, FER);
- `U16[FFFFF73E].bit1 == 0` (the word read at `PCIOR_W+4`; this address is `PCDR_W` in the LST symbols).

The initial `SSR1 & 0x38` test is necessarily satisfied when FER/bit4 is set, but it is recorded because the code checks it explicitly. No physical interpretation is assigned to the PCDR bit.

The ordinary Path-B state setup also establishes SCI1 receive/interrupt enable in software: state-1 helper `sub_2C164` ORs `0x70` into SCR1 at `0x2C168) with the store in its delay slot at `0x2C16C`. On SH7058, SCR bits 6, 5, and 4 are RIE, TE, and RE, respectively. Therefore this value enables receive interrupts, transmitter, and receiver. The vector table has both SCI1 ERI1 and RXI1 entries pointing to the same handler at `0x2B82C`. This makes the first-seed instruction part of a statically connected normal SCI1 receive/error path, subject to the error and port-bit conditions above.

**Boundary:** the code and its gates are proven statically. No framing-error event, interrupt invocation, PCDR sample, E0.bit6 transition, or live vehicle transaction was observed.

## 2. Normal startup and SCI1 receive setup

### 2.1 Startup reset value

The ordinary `Poweron_Reset` path at `0x264C` calls `sub_2AA4` at `0x26BE`; `sub_2AA4` calls `sub_275C` at `0x2AC2`. In `sub_275C`, the zero-fill loop at `0x27AE–0x27B4` writes longwords from `FFFF8260` up to the `FFFF83CD` end sentinel. This includes `FFFF82E0..FFFF82E3), so normal startup initializes:
- `FFFF82E0.bit6 = 0`;
- `FFFF82E1.bit4 = 0);
- `FFFF82E3.bit3 = 0` and `bit0 = 0).

This confirms the latch begins clear on the ordinary reset path. The first set must be a later runtime event.

### 2.2 State-0 / state-1 setup

In `sub_2B4A4`, the initial outer state 0 path tests `FFFF82E0.bit5`; when clear it calls `sub_2C18A` at `0x2B6E8` and advances `U32[FFFF821C]` to 1. The next state-1 dispatch calls `sub_2C164` at `0x2B670`.

- `sub_2C18A` at `0x2C18A` configures SCI1 mode and clears SCR bits 5/4 before the subsequent state-1 setup.
- `sub_2C164` reads SCR1 at `FFFFF00A`, ORs `0x70` at `0x2C168), and stores it at `0x2C16C`.
- In the SH7058 SCR definition, bit6 is RIE, bit5 is TE, and bit4 is RE. RIE enables both RXI and ERI requests; RE enables reception.
- `sub_2C164` then enters `loc_2C00E), which clears E3.bit3 and the `FFFF8212` skip byte. E3.bit0 remains unchanged; normal startup has already initialized it to zero.

The SCI1 interrupt vector slots in the pinned LST are:
- `0x20334`: SCI1_ERI1 → `INT_SCI1_RXI1` at `0x2B82C`;
- `0x20338`: SCI1_RXI1 → the same `INT_SCI1_RXI1` at `0x2B82C).

Thus the same entry can be invoked for either SCI1 receive-data-full or receive-error interrupts when the relevant request is enabled. This report does not infer a particular external frame or physical line state.

## 3. Exact first-seed writer in the ISR

### 3.1 Call order

At `0x2B82C), the shared SCI1 handler saves registers. Its first call is:
- `0x2B83E`: `BSR sub_2B88A`;
- `0x2B840`: delay-slot NOP.

Only after that call does the ISR test `U32[FFFF8220] == 2`, `U8[FFFF8212] == 6), `FFFF82E3.bit3), and `FFFF82E3.bit0`, and decide whether to call `sub_2B9A4` at `0x2B86C`.

Therefore the `sub_2B88A` bit6 setter runs before the parser-state checks and does not require a successfully parsed Path-B packet.

### 3.2 Address and branch proof

`sub_2B88A`:
- loads `FFFF82E0` into GBR at `0x2B88C–0x2B88E`;
- loads SCI1 base `FFFFF008` at `0x2B890`;
- reads SSR1 from base+4 = `FFFFF00C` at `0x2B894);
- tests mask `0x38` at `0x2B896). If all three bits are clear, `BT/S loc_2B8E4` at `0x2B898` takes the branch and does not execute the bit6 setter;
- if any masked error bit is set, it first sets E0.bit7 at `0x2B89A–0x2B89E`;
- rereads SSR1 at `0x2B8A0), tests bit4 at `0x2B8A2), and branches to `loc_2B8D8` at `0x2B8A4` if bit4 is clear;
- reads `U16[FFFFF73E]` using `PCIOR_W` base `FFFFF73A` plus 4 at `0x2B8A6–0x2B8AA); tests bit1 at `0x2B8AC`; `BF loc_2B8D8` at `0x2B8AE` skips the setter when that bit is set;
- sets R0=`IVECT1=0` at `0x2B8B6), then executes `OR.B #0x40,@(R0,GBR)` at `0x2B8B8). With GBR=`FFFF82E0`, this is a byte RMW at `FFFF82E0) that sets bit6.

After the set:
- `0x2B8BA–0x2B8C4` evaluates the separate `FFFF8212` and E3.bit3 conditions;
- the helper may clear further SCI1 error/status flags at `0x2B8C6–0x2B8D6`;
- `0x2B8D8–0x2B8E2` masks and stores SSR1 status bits;
- the shared ISR later calls `sub_2B8EC` at `0x2B870).

The actual E0.bit6 set is already complete at `0x2B8B8`, before those later branches. In particular, the subsequent E3.bit3/8212 checks do not undo the bit6 write.

### 3.3 SH7058 status-bit interpretation

The SH7058 Rev.3 hardware manual defines SSR bits 5, 4, and 3 as ORER (overrun error), FER (framing error), and PER (parity error), respectively; bit4 is FER. It defines SCR bit6 as RIE, which enables RXI and ERI requests, bit5 as TE, and bit4 as RE. This maps the target's literals to named hardware flags without assigning any extra ECU/application semantics.

Consequently, the software's first-seed operation is best described as a **framing-error-conditioned E0.bit6 latch** (plus the sampled PCDR bit1 condition), not a general "any received byte" event and not a packet authorization check.

## 4. Relation to the Path-B phase progression

The existing `sub_2BEAC` trace remains valid:
- It reads `U32[FFFF8224]).
- When progression is 1, tests `FFFF82E0.bit6` at `0x2BEDA–0x2BEDE`.
- If bit6 is clear, it does not take the advance path.
- If bit6 is set, it clears bit6 at `0x2BEEA` and writes progression value 2 through the full-width store at `0x2BFDE`.
- The later phase table can then write `U32[FFFF8220]` values 1/3 under the already documented counter/port gates.

The V3 first-seed result removes the previous circularity: `sub_2B88A` can set bit6 before `sub_2BEAC` consumes it, because the ISR helper is called before parser/phase checks. This is a static control-flow connection; successful timing/order in a live vehicle remains unobserved.

## 5. Corrected State-4 / State-5 route and packet-copy boundary

The controlling WO90391 instruction reconciliation establishes:
- From the normal startup-derived zero RAM state, state0→1→2 setup is available; State-1 setup writes `FFFF8444=0x80) through `loc_2C00E`.
- After a completed State-5 operation enters outer state 4, the State-4 poll may pass its clear-bit/status/checksum conditions.
- At `loc_2B65A`, the `FFFF8444 & 0xC0` test uses `BT loc_2B678`: when the mask is nonzero (ordinary 0x80 state), the branch is not taken and the state-3 path writes `U32[FFFF821C]=3).
- With phase `U32[FFFF8220]==0), the branch at `0x2B684` is not taken; BRA `loc_2B6B6` with delay-slot `MOV #5,R6` selects State 5 and reaches `sub_2C220`.
- The State-5 dispatcher can route selector `0x34` to `sub_2C574`. In phase zero the receive parser uses the one-byte header for selector 0x34; it does not require the special phase-1/3 two-byte form.
- `sub_2C574` supplies packet-derived destination bytes `FFFF8005..FFFF8008`, count `FFFF8009`, and payload `FFFF800A+` to `sub_2BDA6`. The generic helper has no local destination-region whitelist.

Thus there are **two statically identified first-seed-capable mechanisms**:
1. the SCI1 error ISR RMW at `0x2B8B8`, gated by FER and PCDR.bit1 clear;
2. the State-5 packet-directed copy via selector 0x34, conditional on the State-4→State-3→State-5 route and a packet targeting E0.

The ISR path does not need a packet targeting E0. The packet-copy path is an independent capability after the ordinary phase-zero State-5 route becomes available. Neither path is dynamically observed.

## 6. Corrections to V2 and prior statements

The following V2 claims are withdrawn:
- E1.bit4 must be set for normal State-4 admission. The pinned branch at `0x2B58A–0x2B58E` sends the set-bit case to the state-8 path; the ordinary clear-bit startup value passes.
- Phase zero does not select State 5. The exact `BF` at `0x2B684` is followed by `BRA loc_2B6B6` and its `MOV #5,R6` delay slot; phase zero selects State 5.
- The only first-seed-like path is downstream packet copying. The ISR's GBR-indexed RMW at `0x2B8B8` sets E0.bit6 before parser-state checks.
- E1.bit4's later setter at `0x2BFCA` was treated as a State-4 admission prerequisite. It is not; the ordinary State-4 path uses E1.bit4 clear.

The V2 power-on zero-fill description remains correct: E0.bit6 and E1.bit4 start clear on the normal reset path. The named shared copy/fill helper census in V2 Section 7 remains a bounded inventory, but it no longer defines the first-seed boundary because the direct ISR RMW is an additional source. The 11-site fixed MOV.B-store census also remains bounded to the forms it inventoried; it missed the GBR-indexed OR.B RMW.

## 7. Status and remaining limits

**Closed statically**
- Normal startup zeroes E0/E1/E3 parser-state RAM.
- Normal State-0/State-1 setup reaches `sub_2C164`, which sets SCR1 RIE/TE/RE.
- ERI1 and RXI1 vector slots share the same ISR entry.
- The shared ISR calls `sub_2B88A` before parser gates.
- `sub_2B88A` conditionally sets `FFFF82E0.bit6` at `0x2B8B8` when SSR1.FER is set and PCDR.bit1 is clear.
- The ordinary phase-zero State-4→State-3→State-5 selector-0x34 copy route is statically reachable under its recorded state/status/checksum gates.

**Still unobserved / open**
- No dynamic SSR1.FER event, PCDR bit sample, ISR invocation, or E0.bit6 transition was captured.
- No accepted serial packet, packet-supplied E0 destination, or actual `sub_2BDA6` copy was observed.
- No live progression transition to `U32[FFFF8224]==2), target micro-ROM staging, valid `FFFF85FC` handler installation, or dynamic call to flash primitive `0x4B34` is proven.
- The physical meaning of PCDR.bit1 for the vehicle harness, the reason/usage of the framing-error latch, and any broader protocol authorization semantics remain unassigned.

**Next discriminator:** keep this a static first-seed closure, then investigate the caller/periodic timing around `sub_2BEAC` and the error-latch lifecycle only if needed to understand how a framing-error event is turned into phase 1/3. Do not repeat the corrected direct-store, progression-word, or shared-helper censuses. Any statement about an actual framing error or successful Path-B transaction requires dynamic evidence.

## Source references

- Pinned Stage-16 LST: `0x20334/0x20338` vector slots; `0x2B82C–0x2B8EA` ISR / helper; `0x2B4A4–0x2B72A` state machine; `0x2C164–0x2C1BE` SCI1 setup; `0x2BEAC–0x2BFDE` phase progression.
- SH7058 Rev.3 Hardware Manual, §15.2.6–15.2.7: SCR bits 6/5/4 = RIE/TE/RE; SSR bits 5/4/3 = ORER/FER/PER. (The status-bit identities are also summarized in the Renesas SH7058/SH7058S manual comparison page.)
