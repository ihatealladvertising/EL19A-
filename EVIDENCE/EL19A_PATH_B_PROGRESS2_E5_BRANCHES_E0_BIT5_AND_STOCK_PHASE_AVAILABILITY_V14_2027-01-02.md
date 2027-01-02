# Path-B progression-2 E5 branches, E0.bit5 gate, and stock phase availability — V14 (2027-01-02)

## Scope and disposition

This V14 trace follows the E0.bit6 consumer into `sub_2BEAC` progression 2. It reconciles the full `FFFF82E5` branch tree against the pinned Stage-16 listing, the stock ROM byte at `0x8405`, and the SH-2 `TST/BF` semantics. It corrects the low-range `0x8405.bit2` polarity in WO90391 §9 and later duplicated text, and adds the previously omitted E0.bit5 effect in the `4..6` counter band.

Target: stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N, 1 MiB.  
Target SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
Pinned listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`.  
Listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

**Disposition: RECORD_ONLY.** Static disassembly and instruction-manual reconciliation only. No live ECU, bus, J2534, pin/SFR/RAM measurement, boot-mode, erase, write or programming. No runtime counter value, branch, phase transition, accepted message, or flash handoff is claimed. Full flash chain remains **NO-GO**.

## 1. Entry conditions and progression-2 PC1 polarity

`sub_2BEAC` enters the phase-generation branch only when the full `U32[FFFF8224]` value equals 2. The helper loads `PCIOR_W` base `FFFFF73A` and reads `U16[FFFFF73E]` (`PCDR_W`) at `0x2BF06`; it tests bit 1 at `0x2BF0A).

- If `PCDR_W.bit1` is **clear**, `BT loc_2BFB2` at `0x2BF0C` branches to the counter-advance/timeout arm. While `FFFF82E5 <= 0x34`, the common tail increments it at `0x2BFF6` (subject to the internal `R1==2` guard). When it is above `0x34`, the branch takes the SCI/status exit, sets `FFFF82E1.bit4`, and resets the progression selector instead of incrementing further.
- If `PCDR_W.bit1` is **set**, the branch falls through into the phase-range decoder. The common tail does not increment `FFFF82E5`; the sampled counter value is held while the branch selects an output.

The Port-C work is already reconciled in V12: under selected startup, PCDR bit1 reads the PC1/RxD1 pin state. No live pin level or transition is inferred. The E5 byte is reset to zero when progression 1 consumes E0.bit6, then incremented only on the progression-2 PCDR-clear path. It is a counter/threshold state, not a proven millisecond timer or received selector byte.

## 2. Exact E5 branch table when PC1/RxD1 sample is SET

The relevant listing span is `0x2BF14–0x2BF96`. Effective GBR is `FFFF8220`; R0=`0xC0` makes the `OR.B #0x20,@(R0,GBR)` operations write `FFFF82E0.bit5`.

| E5 band | Exact target operations | E0.bit5 | Phase `U32[FFFF8220]` | Progression outcome |
|---|---|---|---:|---|
| `2..3`, ROM bit2 clear | `0x2BF30` ORs `0x20`; `0x2BF36` stores R0=1 | Set | 1 | Common path sets progression 5 |
| `2..3`, ROM bit2 set (stock f501) | `BF loc_2BF38`; writes SCI1 SMR1=0 / BRR1=0x3B; `0x2BF48` sets E3.bit0 | **Not set in this branch** | No phase-1 store | Common path sets progression 5 |
| `4..6` | `0x2BF5A` ORs `0x20`; `0x2BF5E` loads phase 0; `0x2BF74` stores it | Set | 0 | Common path sets progression 5 |
| `7..8` | `0x2BF70` ORs `0x20`; `0x2BF72` loads phase 3; `0x2BF74` stores it | Set | 3 | Common path sets progression 5 |
| `0x30..0x34` | `0x2BF8C` ORs `0x20`; `0x2BF8E` loads phase 1; `0x2BF92` stores it; `0x2BF96` stores progression 5 | Set | 1 | Progression explicitly set to 5 |

The `4..6` branch is important: it **sets E0.bit5 even though it writes phase zero**. It is not merely an intermediate neutral/no-op band. In the outer `sub_2B4A4` machine, E0.bit5 SET is the gate that lets outer State 0 call `sub_2C18A` and advance to outer State 1. Thus phase value and outer-state enable are independent outputs of this progression-2 branch.

The `7..8` and `0x30..0x34` bands also set E0.bit5 while selecting phase 3 and phase 1 respectively. The lower `2..3` band sets E0.bit5 only on its bit2-clear fall-through, which is not the stock f501 condition.

## 3. Correct `TST #4` / `BF` polarity at the stock ROM gate

At the low-range band:
- `0x2BF24` loads ROM pointer `0x8405`.
- `0x2BF26` reads the byte at that ROM address.
- `0x2BF28` executes `TST #4,R0`.
- `0x2BF2A` executes `BF loc_2BF38`.

SH-2 semantics are decisive:
- `TST` sets T when the AND result is zero; a clear bit 2 therefore gives T=1.
- `BF` branches only when T=0; it branches when bit 2 is **set**, and falls through when bit 2 is **clear**.

For stock f501, `ROM[0x8405]=0x0C`, so bit2 is set and the branch to `loc_2BF38` is taken. The alternate SCI1 configuration branch writes SMR1=0 and BRR1=0x3B and sets `FFFF82E3.bit0` with the GBR-indexed `OR.B #1` at `0x2BF48`. It does **not** write phase 1 or set E0.bit5 through the low-range arm.

The low-range phase-1 path at `0x2BF30/0x2BF36` requires ROM bit2 **clear**. This V14 polarity supersedes the incorrect wording in WO90391 §9 and its duplicated later low-range summary that said a set bit falls through.

**Independent stock phase-1 route remains:** E5=`0x30..0x34` reaches `0x2BF8C/0x2BF92` without testing ROM `0x8405). The stock ROM therefore blocks only the low `2..3` phase-1 case, not every phase-1 producer.

## 4. Combined consequences for the outer state and parser

- E0.bit5 is a separate outer-state prerequisite. When it is set, `sub_2B4A4` outer State 0 takes `sub_2C18A` and advances the outer state to 1.
- The E5=`4..6` branch therefore supplies a static path to the outer State-0→State-1 gate while phase remains zero.
- E5=`7..8` can supply phase 3 plus E0.bit5; E5=`0x30..0x34` can supply phase 1 plus E0.bit5. Phase 1 and phase 3 select the parser's two-byte command-header path, which includes selector `0x34`; phase zero retains the one-byte header framing.
- The stock E5=`2..3` alternative sets E3.bit0 and progression 5 but does not set E0.bit5 via this branch. E3.bit0 is one of the separate RXI1 parser inhibit gates; its later clearing requires its own qualified path. Do not treat this branch as successful phase-1 entry.

These are static state-machine consequences only. They do not establish a live outer-state transition, accepted SCI1 frame, valid selector-0x34 command, or packet-directed copy.

## 5. Full-longword and timing caveats

The phase decoder requires the entire `U32[FFFF8224]` value to equal 2. The independent HCAN1 receive path can overlay status bits in the high byte of this same longword. Any residual CAN-side status bits can defeat the exact progression comparison; existing cleanup traces are partial, not proof that the longword always returns to 2 or 5.

The E5 increment is conditional on progression 2, PC1/RxD1 sample clear, and the internal `R1==2` path. When PC1 is sampled high, the phase decoder holds E5. No fixed callback cadence, elapsed time, or physical timing unit is assigned.

## Source anchors

### Pinned target listing
- `0x2BF04–0x2BF0C`: progression-2 PC1/RxD1 PCDR read and bit-1 branch.
- `0x2BF14–0x2BF22`: E5 low-range compare.
- `0x2BF24–0x2BF36`: ROM `0x8405` low-range gate, E0.bit5 OR, phase-1 store.
- `0x2BF38–0x2BF48`: alternate SCI1 setup, E3.bit0 set.
- `0x2BF4A–0x2BF5E`: E5 4..6 branch, E0.bit5 OR at `0x2BF5A`, phase zero.
- `0x2BF60–0x2BF74`: E5 7..8 branch, E0.bit5 OR at `0x2BF70`, phase 3.
- `0x2BF7A–0x2BF96`: E5 0x30..0x34 branch, E0.bit5 OR at `0x2BF8C`, phase 1 and progression 5.
- `0x2BFF6`: conditional E5 increment when PCDR bit1 is clear.

### Earlier reconciliations
- `EL19A_PATH_B_FFFF8220_PHASE_PRODUCER_RECONCILIATION_V1_2026-12-31.md`: phase longword values and E5 thresholds.
- `EL19A_SCI1_RIE_AND_E0_BIT5_BOOTSTRAP_DEPENDENCY_RECONCILIATION_V9_2027-01-02.md`: E0.bit5 setter inventory and outer-State0 gate.
- `EL19A_PCDR_PC1_RXD1_FER_QUALIFIER_AND_PROGRESSION1_E0_BIT6_V12_2027-01-02.md`: PC1/RxD1 hardware identity.
- `EL19A_SCI1_FER_LATCH_CLEAR_AND_PROGRESSION0_PREEMPTION_WINDOW_V13_2027-01-02.md`: progression-0 pre-emption/FER-latch sequence.
- `EL19A_PATH_B_ATU31_FIRST_SLOT41_GATE_AUDIT_V1_2027-01-01.md`: slot-41 scheduler ancestry.

### Instruction manual
Renesas, *SH-1/SH-2/SH-DSP Software Manual*, Rev. 5.00, document REJ09B0171-0500O:
- §6.1.6, BF (branch if T=0), printed p.137.
- §6.1.70, TST (T set if AND result is zero), printed p.264.
- Official document: https://www.renesas.com/en/document/mas/sh-1sh-2sh-dsp-software-manual?r=1054686

**Final disposition: RECORD_ONLY.** Progression-2 branch values and stock ROM gate polarity are resolved statically. The E5=`4..6` E0.bit5+phase-zero branch is now explicitly recorded. No runtime counter value, E0.bit5 set, outer-state transition, phase 1/3, accepted message, or flash handoff is observed. Full flash chain NO-GO.

## 6. Companion helper boundary — sub_2B414 writes E1, not E0

The callback wrapper calls `sub_2B414` immediately after `sub_2BEAC`. This helper also uses GBR=`FFFF82E0`, but its indexed RMWs load `R0=1`, so their effective destination is byte `FFFF82E1` (E1), not `FFFF82E0`:

- `0x2B434`: `OR.B #0x80,@(R0,GBR)` → E1.bit7.
- `0x2B442`: `OR.B #0x40,@(R0,GBR)` → E1.bit6.
- `0x2B46C`: `OR.B #0x20,@(R0,GBR)` → E1.bit5.

It reads E0 to qualify these operations and to select phase-dependent E1 status handling, but it does not set or clear E0.bit5. Therefore it is a companion status helper, not an additional outer-State-0 enable writer. Do not merge its E1.bit5 operation with the E0.bit5 progression-2 setters in §2.

## 7. Same-callback handoff to the outer State-0 gate

The scheduler wrapper loc_2B380 executes this order:

1. 0x2B39E: call sub_2BEAC (progression update and E5 phase decode).
2. 0x2B3A2: call sub_2B414.
3. Perform the wrapper's FFFF35AE/status bookkeeping.
4. 0x2B3DA: call sub_2B054.
5. 0x2B3E0: read U32[FFFF8220]; value 2 goes to sub_3188C, every other value goes to sub_2B4A4 at 0x2B3F0.

The intervening helper boundary is now checked:
- sub_2B414 uses GBR=FFFF82E0, but each indexed OR loads R0=1. Its writes at 0x2B434, 0x2B442, and 0x2B46C therefore target E1.bit7, E1.bit6, and E1.bit5 respectively. It reads E0 for gates and phase/state handling, but does not write E0.bit5 or the phase dword.
- sub_2B054 sets GBR=FFFF82EE and calls sub_2ABE0, sub_2AE00, sub_2AEFA, and sub_2AF0C; it then calls sub_31366, updates the word at FFFF82EE, and writes a byte to the FFFF1054+0x344 work area. The inspected callees rebase GBR to other structures (FFFF35B7, FFFF1CA8, FFFF2150) or access FFFF9916, FFFF9A18, FFFF99F1, and FFFFB2E0. No E0.bit5 or FFFF8220 write is identified in this bounded direct helper chain.
- The wrapper then uses the phase dword to select sub_2B4A4 for phase 0, 1, or 3. In outer State 0, sub_2B4A4 tests E0.bit5 at 0x2B6E2/0x2B6E4; SET takes the sub_2C18A / State-1 setup path, while CLEAR returns from that gate.

Implication: for the E5=4..6 branch, the code sets E0.bit5 while writing phase 0; the same wrapper then bypasses the phase-2 sub_3188C route and reaches the outer sub_2B4A4 State-0 gate. The bounded intervening direct helpers contain no identified E0.bit5/phase clobber, so a same-callback State-0→State-1 path is statically supported, conditional on outer state actually being zero, E0.bit5 remaining set, the branch having been taken, and the surrounding status/scheduler gates.

This is not a claim that the callback or transition happened on a vehicle. Computed/indirect writes, asynchronous higher-priority paths, and runtime interleavings are not globally excluded. The result is a static same-wrapper reachability finding only.
