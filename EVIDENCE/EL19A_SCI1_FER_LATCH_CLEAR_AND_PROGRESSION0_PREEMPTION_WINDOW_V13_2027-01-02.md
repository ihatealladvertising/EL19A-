# SCI1 FER latch clear, one-bit behavior, and progression-0 pre-emption window — V13 (2027-01-02)

## Scope and disposition

This is a static sequencing correction to V11/V12. It overlays the progression-0 SCR1 write, the selected-startup SCI1 priority, the shared ERI1/RXI1 ISR, the FER cleanup, and the progression-1 E0.bit6 consumer.

Target: stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N, 1 MiB.  
Target SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
Pinned listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

**Disposition: RECORD_ONLY.** This report makes no claim that an SCI1 interrupt pre-empts the callback on a real ECU, that FER is set at any particular time, or that a pin transition occurs. No live ECU, bus, J2534, pin/SFR/RAM measurement, boot-mode, erase, write, or programming action. Full flash chain remains **NO-GO**.

## 1. Correction to the implied event ordering

V11/V12 correctly identify two different PC1/RxD1 samples:
- progression 0 reads `PCDR_W.bit1` and requires it set before setting SCR1 RIE+RE;
- `sub_2B88A` in the shared SCI1 ERI1/RXI1 handler requires SSR1.FER set and a separate `PCDR_W.bit1` sample clear before setting `FFFF82E0.bit6`.

However, these facts do not require the FER helper to run only after the progression word has already been committed to 1. The progression-0 branch enables RIE before it commits the progression value. A higher-priority SCI1 interrupt can therefore be eligible in the instruction window between those two writes.

For the self-contained V11 clean-start route, the PC1 sample=1 in progression 0 necessarily occurs before that route's SCR1 RIE enable. Once RIE has been written, a later FER-qualified PC1 sample=0 may occur:
1. **inside the same `sub_2BEAC` invocation**, by SCI1 pre-emption after the SCR1 write and before the progression-1 commit; or
2. **after progression 1 has already been committed**, in a later SCI1 interrupt.

Both orders can leave E0.bit6 set when the progression word reaches 1. A later progression-1 consumer call can then consume the latch. This corrects any reading of the older lifecycle note that required the FER sample to precede the progression-0 call itself.

This is an allowed static interleaving, not a claim that a nested interrupt actually occurs.

## 2. Exact pre-emption window and priority relationship

Selected startup statically installs SCI1 IPRK priority 9:
- `sub_259C4` writes `0x798F` to `FFFFED14` at `0x259F0`; the SCI1 priority field is 9.
- This occurs through selected startup `Poweron_Reset → VBR=0x20004 → INT_TRAPA62 → sub_24D98 → sub_246EC → sub_259C4`, before the recurring scheduler loop.

The primary ATU31 callback:
- reaches `loc_2B380` as 62-entry callback-table index 41;
- sets CPU IMASK to 7 at `0x2B394–0x2B39C`;
- calls `sub_2BEAC` at `0x2B39E).

SCI1 priority 9 is above IMASK 7, so after RIE is enabled an eligible pending SCI1 ERI/RXI request can pre-empt this primary callback. The shared SCI1 vector entries at `0x20334` (ERI1) and `0x20338` (RXI1) both target `INT_SCI1_RXI1` at `0x2B82C).

Within progression 0:
- `0x2BEBE` reads `PCDR_W` and `0x2BEC2` tests bit 1;
- `0x2BECE` ORs `0x50` into SCR1;
- `0x2BED2`, the branch delay slot, stores the updated SCR1 byte;
- the branch then reaches the common progression store at `0x2BFDE`, which commits progression 1.

Thus the precise potentially pre-emptible interval is **after the SCR1 store at `0x2BED2` and before the progression longword store at `0x2BFDE`**, subject to an eligible pending SCI1 request and the still-active CPU mask / IPRK relationship. The state-0 branch has already been selected; if the ISR sets E0.bit6 in this window, returning code continues the progression-0 path rather than re-dispatching inside the same call.

The separate guarded `sub_31070` progression call runs under IMASK 15 in its qualifying loop; SCI1 priority 9 cannot pre-empt that particular call. This does not prevent a previously latched E0.bit6 from being consumed there.

## 3. FER status cleanup versus the E0 software latch

The latch producer and hardware-status cleanup are distinct operations:

1. `sub_2B88A` reads SSR1 at `FFFFF00C` and tests `SSR1 & 0x38`.
2. It requires SSR1.bit4 = 1 (FER) for the E0.bit6 setter.
3. It reads `PCDR_W` at `FFFFF73E`; bit1 must be clear.
4. It clears `FFFF82E3.bit0` at `0x2B8B4` and sets `FFFF82E0.bit6` at `0x2B8B8`.
5. The error arm subsequently masks SSR1 with `0xC7` and writes it back at `0x2B8DE–0x2B8E2`. This clears SSR1 error bits 5/4/3 (ORER/FER/PER). It does **not** clear E0.bit6.
6. The shared ISR tail calls `sub_2B8EC`; its write of `0xBF` to SSR1 clears RDRF (bit6). It is a separate status cleanup and does not consume E0.bit6.

E0.bit6 remains pending until `sub_2BEAC) progression 1 sees it and clears it at `0x2BEEA`. The no-error cleanup at `0x2B8E4–0x2B8E6` clears E0.bit7, the separate error-activity marker; it does not clear E0.bit6.

Consequently, the qualifying FER state is cleared by the error helper after being captured into the software latch. A later qualifying FER helper invocation requires FER to be set again. No source of a fresh FER event is inferred.

## 4. One-bit latch behavior and timing cases

`OR.B #0x40` at `0x2B8B8` is a one-bit set operation. It does not count error events.

- If several qualifying ISR entries set E0.bit6 before progression 1 consumes it, they coalesce into the same set bit.
- If E0.bit6 is set after the progression-1 test has already taken the clear-bit return, it remains pending for a later progression-1 call.
- If an eligible SCI1 interrupt pre-empts before the progression-1 test, that same consumer invocation may observe the set bit, clear it, and advance.
- Once the progression-1 consumer clears the bit and commits progression 2, this particular consumer no longer provides another progression-1 wait. A later FER setter may still set E0.bit6 under its local gates, but its downstream meaning/consumer in progression 2 is not established by this report.

Do not call this a repeatable handshake, count, periodic event, or automatic retry. The ROM proves a sticky one-bit latch and a separate status-clear path.

## 5. Reconciled static order

The self-contained selected-startup path allows the following *conditional* order:

| Order | Code-side condition | Static effect |
|---|---|---|
| A | Progression word 0; PC1/RxD1 sample=1 | Progression-0 branch selected |
| B | SCR1 RIE+RE store at `0x2BED2` | SCI1 ERI/RXI requests become eligible, subject to peripheral status and priority |
| C1 | Optional SCI1 pre-emption before `0x2BFDE`; FER=1 and PC1/RxD1 sample=0 | E0.bit6 set; FER/PER/ORER then cleared in SSR1 |
| C2 | Or, progression 0 commits first; a later FER-qualified ISR samples PC1=0 | E0.bit6 set; error status cleaned |
| D | Progression-0 branch commits `U32[FFFF8224]=1` at `0x2BFDE` | Progression 1 armed |
| E | A later progression-1 `sub_2BEAC` sees E0.bit6 set | E0.bit6 cleared; progression commits 2 |

C1 and C2 are alternatives; D follows the progression-0 path in either case. The actual runtime ordering, interrupt acceptance point, PC1 input values, and time between these instructions are unobserved.

The PCDR sample=1 and sample=0 requirements are still real and opposite. For the self-contained progression-0 RIE enable path, the sample=1 is read before that enable; the sample=0 FER qualification can be nested after it or occur later. This is a static possibility only.

## 6. What this does not close

- Actual arrival/acceptance of SCI1 ERI1 or RXI1.
- Actual SSR1.FER assertion, its origin, or any fresh FER reassertion after the `0xC7` cleanup.
- Actual PC1/RxD1 values or a measured high/low transition.
- Actual nested pre-emption during the `0x2BED2 → 0x2BFDE` window.
- Actual progression-1 latch consumption, later progression-2 counter-band outcome, phase 1/3, accepted Path-B frame, RAM kernel validity, handler installation, or `0x4B34` invocation.

## Source anchors

- `EL19A_SCI1_RIE_EARLY_BOOTSTRAP_VIA_SUB2BEAC_PROGRESS0_V11_2027-01-02.md`: progression-0 SCR1 RIE+RE writer and slot-41 ancestry.
- `EL19A_PCDR_PC1_RXD1_FER_QUALIFIER_AND_PROGRESSION1_E0_BIT6_V12_2027-01-02.md`: selected-startup PC1/RxD1 pin/mux identity and PCDR sample gates.
- `EL19A_PATH_B_FFFF82E0_BIT6_LATCH_CONSUMER_TIMING_V1_2027-01-01.md`: ISR status cleanup, E0 latch lifecycle, interrupt pre-emption and latch-consumer windows.
- `EL19A_PATH_B_SCI1_PRIORITY_INSTALLATION_AND_VBR_CONTEXT_V2_2027-01-01.md`: selected-startup IPRK=9 setup, VBR and interrupt-priority relationship.
- `EL19A_PATH_B_ATU31_FIRST_SLOT41_GATE_AUDIT_V1_2027-01-01.md`: ATU31 callback slot-41 scheduler ancestry and progression gates.

**Final disposition: RECORD_ONLY.** The nested-interrupt window is statically eligible under the selected startup priority and callback mask, but no nested interrupt is observed. The prior V12 ordering remains one possible path; it is no longer treated as the only possible order. Full flash chain remains **NO-GO**.
