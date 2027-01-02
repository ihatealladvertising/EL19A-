# EL19A Path-B FFFF82E0.bit6 latch lifecycle and consumer timing V1

**Date:** 2027-01-01  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058-SH705822N / 1 MiB  
**Target SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f9d5f64fd6a  
**Listing:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst  
**Listing SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
**Corrected RAM xref:** EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv, blob 2e7771338842e6700874ca00bfafea5fe8f1ceee  
**Companion:** [V3 SCI1 first-seed analysis](EL19A_PATH_B_FFFF82E0_BIT6_FIRST_SEED_SCI1_ERROR_LATCH_V3_2027-01-01.md)  
**Disposition:** RECORD_ONLY. No ROM/calibration or tooling changes.

> **Priority/VBR interpretation superseded by V2:** this report's Section 5 and Section 8 initially treated `INT_TRAPA62` as an exceptional route that was not selected by stock Poweron_Reset. The actual f501 boot guards select VBR `0x20004` and enter `INT_TRAPA62` before the `sub_2AA4` fallback. See [priority/VBR V2](EL19A_PATH_B_SCI1_PRIORITY_INSTALLATION_AND_VBR_CONTEXT_V2_2027-01-01.md). The lifecycle/set/consume trace remains useful, but use V2 for stock boot priority and VBR.

> **Path-B RAM initialization correction:** the selected `INT_TRAPA62` boot path calls `sub_24C70` at `0x25062`, which zero-fills `[FFFF8000, FFFF8474)` before IPRK9 setup and scheduler callbacks. This initializes the Path-B phase/progression/parser bytes, including E0.bit6. `sub_275C` remains the separate fallback initializer. See [alternate-scheduler RAM initialization audit V1](EL19A_PATH_B_ALT_SCHEDULER_RAM_INITIALIZATION_AUDIT_V1_2027-01-01.md).

## 1. Executive result

The set/consume lifecycle of `FFFF82E0.bit6` is statically connected:

1. The shared SCI1 ERI1/RXI1 entry at `0x2B82C` calls `sub_2B88A` at `0x2B83E`, before parser-state gates.
2. When `SSR1 & 0x38 != 0`, `SSR1.bit4` is set (FER), and `PCDR_W.bit1` is clear, `sub_2B88A` sets `FFFF82E0.bit6` at `0x2B8B8`.
3. SCI status cleanup in `sub_2B88A` clears the hardware FER/PER/ORER bits but does **not** clear E0.bit6. The separate ISR tail `sub_2B8EC` clears SSR1.RDRF, not E0.bit6.
4. The principal consumer is `sub_2BEAC`, reached first through the ATU31 62-entry callback group (`loc_2B380` at slot 41) and also through two guarded `sub_31070` callsites.
5. `sub_2BEAC` consumes the software latch only when `U32[FFFF8224]==1) and E0.bit6 is set: it clears E0.bit6 at `0x2BEEA`, clears progression counter E5 at `0x2BEFA`, and advances the progression word to 2 at `0x2BFDE`.
6. The progression-zero arm requires `PCDR_W.bit1 SET` to arm progression 1; the ISR setter requires the same sampled bit CLEAR. Therefore the sequence requires different port-bit samples and at least two distinct `sub_2BEAC` calls when the latch is first generated in progression 0.

**Important qualification:** SCI1 peripheral RIE/RE setup is not sufficient by itself to prove an interrupt can run. Startup clears IPRK, and the resolved IPRK setters are state-dependent. SCI1 can pre-empt the primary `loc_2B380` consumer only when IPRK assigns SCI1 a priority above the wrapper's IMASK 7. The default Poweron_Reset path does not itself leave that priority installed.

No actual FER event, PCDR transition, ISR execution, latch set/consume, or runtime phase transition was observed. No absolute time interval is assigned to the callback group.

## 2. Setter and cleanup lifecycle

### 2.1 First call in the shared SCI1 ISR

The SCI1 ERI1 and RXI1 vector slots at `0x20334` and `0x20338` both target `INT_SCI1_RXI1` at `0x2B82C`. That handler calls `sub_2B88A` at `0x2B83E` before checking `U32[FFFF8220]`, `FFFF8212), or E3 bits3/0, and before any receive-parser call. Thus the error-latch helper is not contingent on a successfully parsed Path-B packet.

### 2.2 Exact latch set

In `sub_2B88A`:
- GBR is set to `FFFF82E0` at `0x2B88C–0x2B88E`.
- SSR1 is read from `FFFFF00C` at `0x2B894`.
- `TST #0x38` at `0x2B896) bypasses the error path only when ORER/FER/PER are all clear.
- On the error path, E0.bit7 is set at `0x2B89C–0x2B89E`.
- `TST #0x10` at `0x2B8A2` requires SSR1.bit4 set (FER); the BT branch at `0x2B8A4` skips the setter when FER is clear.
- The word at `FFFFF73E` (PCDR_W = PCIOR_W base `FFFFF73A` + 4) is read at `0x2B8A8`. `TST #2` plus `BF loc_2B8D8` requires PCDR_W.bit1 clear.
- E3.bit0 is cleared at `0x2B8B4`.
- `OR.B #0x40,@(R0,GBR)` at `0x2B8B8`, with R0=0 and GBR=E0, sets E0.bit6.

### 2.3 What gets cleared, and when

The two cleanups are different:

- **SCI status cleanup:** the error arm reaches `0x2B8D8–0x2B8E2`, where SSR1 is masked with `0xC7` and written back. This clears SSR1 bits5/4/3 (ORER/FER/PER). It does not write E0.bit6.
- **No-error marker cleanup:** only the no-error branch at `loc_2B8E4` masks E0 with `0x7F` at `0x2B8E4–0x2B8E6`, clearing E0.bit7. It does not clear E0.bit6.
- **Receive-data-full cleanup:** after parser/status gating, the ISR calls `sub_2B8EC` at `0x2B870`. It writes `0xBF` to SSR1 at `0x2B8F6`, clearing SSR1.RDRF (bit6). This is a hardware status clear, not the E0 software-latch clear.
- **Software-latch consumption:** E0.bit6 remains set until the progression-1 consumer in `sub_2BEAC` clears it at `0x2BEEA`.

E0.bit7 is an error-activity marker; E0.bit6 is the separate pending progression latch. Do not conflate them. The OR operation makes bit6 a one-bit latch, not an event counter; repeated setting while it is already set does not accumulate multiple events.

## 3. Consumer state machine and opposite PCDR samples

`sub_2BEAC` is entered with GBR=`FFFF8220` and reads `U32[FFFF8224]` at `0x2BEB4`.

### Progression 0 — arm state 1

- Reads `U16[FFFFF73E]` (PCDR_W).
- `TST #2` at `0x2BEC2` followed by `BF loc_2BECA` enters the arm path when PCDR_W.bit1 is **SET**.
- The arm path ORs `0x50` into SCI1 SCR at `0x2BECA–0x2BED2` and the common longword store at `0x2BFDE` sets `U32[FFFF8224]=1).
- If PCDR_W.bit1 is clear, progression stays at zero.

### Progression 1 — consume E0.bit6

- Tests E0.bit6 at `0x2BEDA–0x2BEDE`.
- If clear, the routine returns without advancing; progression remains 1.
- If set, it clears E0.bit6 at `0x2BEEA), clears E5 at `0x2BEFA`, puts state 2 in R1 in the delay slot at `0x2BEFC`, and the common full-width store at `0x2BFDE` sets `U32[FFFF8224]=2).

The consumer's PCDR condition is different from the setter's: progression 0 needs bit1 high to arm state1, while the ISR setter needs bit1 low. A first-seed sequence therefore requires:
1. an ISR event while PCDR_W.bit1 is clear;
2. a progression-zero call while PCDR_W.bit1 is set to arm progression 1 (the state0 branch does not re-evaluate the already-chosen progression1 arm during that same call);
3. a later progression-one call to observe and consume E0.bit6.

The physical signal/pin meaning and the runtime transition direction of PCDR_W.bit1 remain unknown.

### Progression 2 — phase decode

After consuming the latch, the phase decoder uses E5 and a later PCDR_W sample. When bit1 is set, it evaluates the documented E5 ranges and may write phase 1 or 3 into `U32[FFFF8220]). When bit1 is clear, it increments E5 through the <=0x34 path and eventually resets progression on the >0x34 branch. See the progression-2 and E5 corrections in WO90391; this report does not reassign E5 units or physical meaning.

## 4. Principal scheduled caller: ATU31 62-entry callback group

### 4.1 Callback identity and gate

The vector at `0x201E4` points to `INT_ATU31_IMI3A` at `0x2040C`. It calls `sub_209A6) at `0x20854), which selects a callback table based on the active `FFFF8641` flags.

The 62-entry group begins at `off_21760` (`0x21760`). `loc_2B380` is entry index 41, table cell `0x21804). The corrected group-selection polarity is:
- bit7 clear;
- bit6 set;
- bit5 set;
- bit3 set;
- bit4 set.

Bit1 of FFFF8641 is a separate active/re-entrancy guard: it must be clear for dispatcher entry, is set while a pass is active, and is cleared on the cleanup route. Bit2 is a post-62-entry-group decision, not an entry prerequisite. Do not use the earlier superseded group polarity in the first lifecycle note.

The producer sequence is coordinated:
- `INT_ATU31_IMI3A` sets bit7 at `0x2045A);
- it conditionally sets bit6 from the `FFFFB61C+0x10` counter at `0x2046A);
- it sets bit5 when that counter reaches 4 at `0x2047A), then resets that counter;
- it sets bit4 and bit0 when the `FFFFB61C+0x0E` counter reaches 10 at `0x2048E), then resets that counter;
- `sub_2088C`, called by `INT_ATU02_ICI0A` and `INT_ATU12_IMI1AE`, sets bit3 and sets bit2 on its own two-count rollover.

This is an event/counter-gated callback group. The exact interrupt cadence and elapsed-time units are not established.

### 4.2 Wrapper interrupt mask and callback order

At `loc_2B380`:
- it saves the prior SR interrupt-mask nibble;
- it sets CPU IMASK to 7 at `0x2B394–0x2B39C);
- calls `sub_2BEAC` first at `0x2B39E);
- calls `sub_2B414` next at `0x2B3A2);
- then continues its later Path-B/state routing and eventually restores the saved mask.

Because the wrapper uses IMASK 7, a pending SCI1 interrupt can pre-empt this consumer **only if** the current IPRK configuration assigns SCI1 a priority above 7. The code does not prove that priority is installed on every normal boot.

## 5. SCI1 priority configuration: conditional eligibility

The startup helper `sub_283E`, called from `sub_2AA4`, clears all interrupt priority words from `FFFFED00` through `FFFFED16), including IPRK at `FFFFED14). Thus the ordinary Poweron_Reset initialization itself does not leave a nonzero SCI1 IPRK priority.

The resolved IPRK writers are distinct state paths:

1. **`sub_259C4` — priority 9.** It writes `0x798F` to `FFFFED14`, whose SCI1 field bits11–8 equal 9. This routine has one direct caller: `sub_246EC` at `0x246FC). That call is inside `sub_24D98` (`0x24D9A`), called from `INT_TRAPA62` (`0x2508A`). The alternate `TRAPA #0x3F` vector enters `alt_Poweron_Reset`, which redirects to `INT_TRAPA62`. This is a trap/alternate-reset path, not a direct call in `Poweron_Reset`'s ordinary `sub_2AA4` chain.
2. **`sub_31070` — priority 15.** At entry it clears the IPR words and ORs `0x0F00` into IPRK at `0x310AA–0x310AE`. Its direct callers are `0x30BFA` and `0x30CCE`, both within guarded state/service handling. The inner qualifying loop sets IMASK 15 at `0x31140–0x31148` before its call to `sub_2BEAC` at `0x31274`. SCI1 therefore cannot pre-empt that particular `sub_2BEAC` call; it can only consume an already-latched E0.bit6 there.
3. **State-5 selector `0x80/0x08` setup — priority 15.** `loc_2C652` ORs `0x0F00` into IPRK at `0x2C662–0x2C666), sets IPRL's watchdog field, then sets CPU IMASK 14 at `0x2C66E–0x2C676). The branch later enables SCI1 RIE/RE temporarily at `0x2C7A2` and clears those bits at `0x2C81C`. With SCI1 priority 15 and IMASK14, SCI1 is eligible during that temporary receive window.

Therefore:
- **Possible pre-emption of the principal ATU callback:** established conditionally when IPRK is configured to priority 9 or 15; both exceed wrapper IMASK7.
- **Not established on the untouched reset state:** IPRK is zero immediately after `sub_283E`; the ordinary setup's SCR1 RIE/RE writes do not themselves change IPRK.
- **No pre-emption during the masked `sub_31070` consumer:** its qualifying progression call runs under IMASK15.
- No evidence here establishes exactly when a vehicle executes the trap or service paths that install IPRK, or how often the 62-entry group is selected.

## 6. Latch timing windows and one-bit behavior

The relationship between the ISR and consumer depends on the relative point of pre-emption:

- If SCI1 pre-empts `sub_2BEAC` **before** its progression-1 E0.bit6 read, the same invocation can observe and consume the newly set bit.
- If SCI1 pre-empts **after** that read/test, the newly set bit remains pending until a later progression-1 consumer call.
- If the consumer entered in progression 0, a mid-call ISR set does not switch the current call into the progression-1 branch. The current invocation finishes its progression-0 work; a later call must first arm progression 1 with PCDR_W.bit1 set; a subsequent progression-1 call then consumes the bit.
- If the consumer runs under IMASK15, a new SCI1 ISR cannot pre-empt it, although an E0.bit6 latch set earlier can still be consumed.
- Repeated qualifying FER events while E0.bit6 is already set coalesce into the same bit. A new event after the consumer's clear can set it again, subject to the interrupt-priority and PCDR conditions.

No fixed number of milliseconds or callback ticks can be assigned. The only static minimum is state ordering: progression 0 → progression 1 → progression 2, with a later PCDR_W bit1-high sample between the ISR's bit1-low setter gate and progression-zero arming. Runtime timing is unobserved.

## 7. Current disposition and next narrow boundary

**Closed statically**
- SCI1 ISR setter, FER/PCDR conditions and call order before parser gates.
- Separation of SSR1 flag cleanup, RDRF cleanup, E0.bit7 marker clear and E0.bit6 software-latch consume.
- Exact progression-zero arm and progression-one consume sequence.
- ATU31 62-entry callback group slot 41 as the principal `sub_2BEAC` caller.
- Conditions under which SCI1 can/cannot pre-empt that consumer.
- The reset-time IPRK zero and the three resolved conditional priority-setting paths.

**Still open**
- Which IPRK-setting path executes before any particular normal SCI1 receive/error activity.
- Actual SSR1.FER events, PCDR_W.bit1 level changes and the physical significance of that port bit.
- Whether the primary ATU group or either `sub_31070` caller executes in a given vehicle session, and their real time cadence.
- Dynamic E0.bit6 set/consume, phase 1/3 transition, accepted Path-B frame, micro-ROM staging, complete `FFFF85FC` handler pointer or flash primitive `0x4B34` invocation.

**Next useful discriminator:** bound the startup-to-application transition that first installs a nonzero SCI1 IPRK priority, distinguishing the ordinary reset route from the trap/alternate-reset and Path-B service routes. Do not reopen the already completed direct E0 byte-store or FFFF8224 progression-word censuses.

RECORD_ONLY. No accepted packet, live ECU transaction, or hardware operation was observed. No ROM, calibration, XML/XDF, A2L, LST, workbook, scanner, or tooling changed.


## 8. Bounded IPRK writer inventory and startup ordering

A final cross-check of every literal `FFFFED00` base use in the pinned LST separates IPRK (`FFFFED14`) from neighboring priority words. The bounded resolved IPRK field writers are:

| PC / routine | Operation on IPRK | Reachability classification |
|---|---|---|
| `0x2882` / `sub_283E` | write zero | ordinary startup, called by `sub_2AA4` |
| `0x259F0` / `sub_259C4` | write `0x798F` (SCI1 field = 9) | one caller through `sub_246EC` → `sub_24D98` → `INT_TRAPA62` |
| `0x310AE` / `sub_31070` | OR `0x0F00` (SCI1 field = 15), after clearing priority words | two guarded state/service callsites, `0x30BFA` and `0x30CCE` |
| `0x2C666` / `loc_2C652` | OR `0x0F00` (SCI1 field = 15) | State-5 outer selector `0x80`, subcommand `0x08` setup |

Other literal `FFFFED00` base uses do **not** set the SCI1 field:
- `loc_DD0` changes IPRD at `FFFFED06`, not IPRK.
- `sub_1564`, startup `sub_2982`, and HCAN callback `sub_B86C0` update IPRL at `FFFFED16), not IPRK.
- The other occurrences use a different computed base/destination (for example `FFFFEDE0` or a RAM structure) and are not writes to `FFFFED14`.

Startup ordering is therefore specific: `sub_2AA4` calls `sub_283E` to zero IPRK; it later calls `sub_2982`, which modifies IPRL only; the final `loc_DD0` configures IPRD only. The ordinary Poweron_Reset helper sequence contains no later IPRK setter. A nonzero SCI1 priority is installed only after one of the three state/exception paths in the table above executes.

This closes the bounded literal-base IPRK writer population, not the runtime ordering among those separate routes. It does not prove which route is first in a particular vehicle session, whether the alternate-reset trap path is taken, or when the main ATU callback first becomes SCI1-pre-emptible. The open item is now **which IPRK-setting context executes before the first relevant SCI1 ERI/RXI event**, rather than an unidentified IPRK writer.


## 2027-01-02 corrective V2 — progression-0 RIE enable and nested SCI1 pre-emption

This correction supersedes only the event-order sentence in §3 that said a first-seed sequence necessarily requires the ISR event before a progression-zero call. With the V11-discovered progression-0 SCR1 setter, the selected-startup path itself can enable RIE before its progression commit.

Selected startup installs SCI1 IPRK priority 9 through `sub_259C4`. The primary `loc_2B380` callback sets CPU IMASK 7, then calls `sub_2BEAC). In progression 0, `sub_2BEAC` samples PCDR_W.bit1=1, writes SCR1 RIE+RE at `0x2BED2`, and only later commits progression 1 at `0x2BFDE`. Because SCI1 priority 9 exceeds IMASK 7, an eligible SCI1 ERI/RXI request can statically pre-empt after the SCR1 write and before the progression store. If FER and a later PCDR_W.bit1=0 sample qualify, that ISR can set E0.bit6 while the progression word is still 0; the suspended progression-zero branch then returns and commits 1. A later progression-one call consumes the latch.

If no such pre-emption occurs in that interval, progression 0 can commit first and a later FER-qualified ISR can set E0.bit6 while progression is already 1. Both paths are statically compatible. The mandatory facts are: the progression-zero input sample is SET before this bootstrap route enables RIE; the FER helper's separate sample is CLEAR; the latch must be set before a progression-one consumer observes it. No actual interrupt, pre-emption, pin level, or runtime ordering is observed.

The error helper clears SSR1 ORER/FER/PER with mask `0xC7` after the E0.bit6 RMW; the ISR tail separately clears RDRF with `0xBF`. Neither operation clears E0.bit6. The latch remains a one-bit pending flag until `sub_2BEAC` progression 1 clears it. Repeated qualifiers before consumption coalesce; a fresh FER assertion is needed for a later helper pass after the hardware error bits are cleared.

See `EL19A_SCI1_FER_LATCH_CLEAR_AND_PROGRESSION0_PREEMPTION_WINDOW_V13_2027-01-02.md`. RECORD_ONLY; full flash chain remains NO-GO.
