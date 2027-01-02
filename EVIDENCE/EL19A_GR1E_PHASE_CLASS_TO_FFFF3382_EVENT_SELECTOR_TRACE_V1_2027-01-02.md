# EL19A GR1E phase-class to FFFF3382 event-selector trace V1 — 2027-01-02

**Disposition:** `RECORD_ONLY`. Static cross-ISR dataflow is now connected from the configured channel-1E capture service to the four-value internal event-slot selector. Physical ECM-terminal wiring, live interrupt chronology, first-cylinder synchronization, and count-to-angle conversion remain open.

**Target:** stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N, 1 MiB.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f9d5f64fd6a`.  
**Pinned Stage-16 annotated listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Executive result

The separate ATU-II channel-1E receive path is not only configured and serviced: its ISR updates a renewal counter which is converted into the phase-classification byte that the ICI0A selector path later maps to `FFFF3382`.

The proven static composition is a **cross-invocation state flow**, not a single interrupt's increment-then-lookup sequence:

```text
PD4 / TIO1E falling-edge capture
  -> GR1E / INT_ATU12_IMI1AE
  -> FFFF1101 phase-reference renewal counter
  -> ROM 0x13C1E counter-to-class lookup
  -> FFFF1146 (F2 staging) and FFFF85C4[0] (phase-class byte)
  -> ICI0A-side shared-state / admission checks
  -> ROM 0x13C0F class-to-event-slot lookup
  -> FFFF3382
```

This closes the **static firmware dataflow edge** from the channel-1E capture service into the internal event-slot selector. It does not prove that ECM terminal 65 is physically wired to PD4 on the fitted F501 ECU, that each table branch executes on every live event, or that event slots 1–4 are physically cylinders 1–4. The physical cylinder-1 synchronization anchor remains unresolved.

## 2. Channel-1E capture and stateful renewal counter

The receiver setup and ISR are detailed in [the PHASE receive-path cross-check](EL19A_MR18DE_PHASE_RECEIVE_PATH_CROSSCHECK_V1_2027-01-02.md):

- `sub_258A4` configures PD4 as input and selects TIO1E with `PDCRL=0x0104`.
- `sub_243AE` writes `TIOR1C=0x06` (falling-edge capture into GR1E) and `TIER1A=0x0010` (IME1E enabled).
- Vector entry `0x20194` points to `INT_ATU12_IMI1AE` at `0x26F46`.
- The handler reads GR1E at several PCs and performs timer-interval calculations.
- Under its handler/re-arm and history gates, PC `0x26FFE` reads `FFFF1101` (GBR `FFFF1054+0xAD`), increments it with a saturating byte operation, and PC `0x27022` writes the new value back.

This is one `FFFF1101` update branch, not the immediate precursor of the class store in the same invocation. The counter is **stateful shared phase-reference state**, not a monotonically increasing cam-edge count: the ICI0A state machine also clears it (Path A at `0x26C32`, and Path B at `0x26AA2`), and a separate IMI1E arming branch writes a sentinel before its own saturating increment. The static listing does not establish a one-to-one count of physical cam edges, live event frequency, or runtime ordering among these updates.

## 3. Qualified counter-to-class mapping and paired state writes

The class-write block is on the IMI1E **main branch** reached when `FFFF1E64.bit0` is set. It is separate from the `0x26FAC–0x27022` counter-increment branch above. It also requires the one-time `FFFF866F.bit6` arming state to have been established; the first main-path arming pass exits before the class write.

On a later qualifying main-path invocation:

- PC `0x27546` reloads the current `FFFF1101` state.
- PCs `0x27548–0x2754E` compare the counter against 5.
- If the counter is 0–4, PCs `0x27554–0x27558` index ROM table `0x13C1E`.
- If it is 5 or greater, PC `0x27550` loads `IVECT1`; the low byte subsequently stored is `0x4E`. Treat this as an invalid/sentinel path, not a valid event class.
- PCs `0x2755A–0x27562` store the same selected byte to:
  - `FFFF1146` at PC `0x27560` (GBR+0xF2; phase-class staging byte / F2).
  - `FFFF85C4[0]` at PC `0x27562` (the phase-classification byte consumed by the selector path).

The arming/eligibility distinction is material:

- If `FFFF1E64.bit0` is clear, the ISR takes the `0x26FAC` branch. Subject to its timer/re-arm gates, it can update `FFFF1101` at `0x27022`, but that branch exits through `0x270BE/0x276D4` and does not reach the class store at `0x27560–0x27562`.
- If `FFFF1E64.bit0` is set, the ISR takes the main branch at `0x270D0`. If `FFFF866F.bit6` is still clear, the gate at `0x27212–0x27218` routes to the arming path at `0x276AC`: it sets `FFFF866F.bit6`, writes `IVECT1` (low byte `0x4E`) to `FFFF1101`, increments that byte at `0x276B8–0x276D2`, and exits. This arming pass does not perform the class store.
- The class-writing block at `0x27546–0x27562` is eligible only on a subsequent main-path invocation when `FFFF866F.bit6` is already set and the intervening timer/scheduler path reaches that block.
- The ATU02 ICI0A state machine can also clear `FFFF1101` at `0x26C32` (Path A) or `0x26AA2` (Path B). Therefore a value in the 0–4 lookup domain reflects the current shared phase-state history, not a direct edge ordinal without further chronology proof.

The relevant ROM bytes are:

| Counter index (`FFFF1101`) | `0x13C1E` result / class | Disposition |
|---:|---:|---|
| 0 | 0 | Baseline / null class |
| 1 | 3 | Valid table result |
| 2 | 1 | Valid table result |
| 3 | 4 | Valid table result |
| 4 | 2 | Valid table result |
| 5+ | `0x4E` sentinel | Out of the table's valid 0–4 index range; not a valid class |

The counter-to-class map is target-byte-derived from `0x13C1E–0x13C22 = 00 03 01 04 02`. It does not by itself identify a physical cylinder.

## 4. Shared ICI0A writer and class-to-event-slot lookup

There are **two additional ICI0A class writers** to the same `FFFF85C4[0]` byte. They have different lookup semantics and are selected by different state-machine paths.

### ICI0A F2 mirror — PC `0x268CA`

- The early ICI0A block at PCs `0x268BC–0x268CA` reads F2 from `FFFF1146`, indexes ROM table `0x13C23`, and stores the result to `FFFF85C4[0]` at `0x268CA`.
- The first five bytes at `0x13C23–0x13C27` are `00 01 02 03 04`, an identity mapping over F2 values 0–4.
- This store is gated by the preceding `FFFF8684.bit7` branch at `0x2689A–0x268A0); a set bit skips the early update.

### ICI0A Path-A remap — PC `0x26D00`

- The ICI0A Path-A branch is selected at `0x2694E–0x26958` when `FFFF8682.bit7` is clear, after the `FFFF8684.bit7` admission gate at `0x26938).
- Path A selects an F2 candidate from its finite-state switch at `0x26C64–0x26C82`, with a possible `sub_25A9C(0)` override when `FFFF3613.bit7` is set.
- PCs `0x26CEE–0x26CFA` index ROM table `0x13C14` using F2. PC `0x26D00` writes the `0x13C14[F2]` result into `FFFF85C4[0]`.
- Table bytes `0x13C14–0x13C18` are `00 02 04 01 03`, so this Path-A writer remaps normal F2 values 1–4 to class values 2,4,1,3.
- The adjacent `0x13C19` lookup is a separate companion state store at `FFFF1154); it is not the class byte written at `0x26D00`.

The two ICI0A writers are not interchangeable: Path-A `0x26D00` remaps F2 through `0x13C14`, whereas the `0x268CA` store mirrors F2 through `0x13C23`. Path A and Path B are opposite sides of the `FFFF8682.bit7` branch, so the Path-A remap is not executed on the Path-B leg. The `0x268CA` mirror is in the ICI0A code block after the earlier selector consumer described below.

### ICI0A selector consumer — PC `0x262E4`

The ICI0A selector read/store block at PCs `0x262D6–0x262E4` is earlier in the same handler's code path than the class refresh blocks at `0x268CA` and `0x26D00`. No branch back from either later class store to `0x262D0` was found in the bounded control-flow check. Accordingly, the two ICI0A class writes prepare shared state for a subsequent selector pass; they are not the input to the earlier `0x262D6` read in that same pass. The IMI1E writer is in a separate interrupt service and may update the class before a later ICI0A selector read, depending on event chronology.

The selector consumer then uses the class byte:

- PC `0x2628A` tests `FFFF85C4[0]`; a zero class branches around the selector update.
- PCs `0x26292–0x262B8` perform additional source/equality checks involving ROM bytes `0x8D8B` and `0x8D8A`.
- PCs `0x262BA–0x262C0` test the bit-7 admission/re-arm state at `FFFF866C+9`; the set condition skips the update.
- On the admitted path, PC `0x262D6` reads `FFFF85C4[0]`, PC `0x262DE` indexes ROM table `0x13C0F`, and PC `0x262E4` writes the table result to `FFFF3370+0x12 = FFFF3382`.

ROM `0x13C0F–0x13C13` is `00 04 03 02 01`, giving the class-to-slot map below. The direct selector consumer is in the ICI0A service path; it consumes shared state that the IMI1E path can write.

## 5. Source-specific class-to-event-slot compositions

The class-to-slot lookup at `0x13C0F` is `00 04 03 02 01` for class values 0–4. It maps a **given class byte** to an internal selector slot. The upstream class byte can come from three statically identified writers, and their composed results differ:

| Class writer | Source value | Class lookup | Class for source 1,2,3,4 | Resulting `FFFF3382` slots for source 1,2,3,4 |
|---|---|---|---|---|
| IMI1E `0x27562` | Current `FFFF1101` renewal-state value | ROM `0x13C1E = [0,3,1,4,2]` | 3,1,4,2 | **2,4,1,3** |
| ICI0A Path A `0x26D00` | F2 / `FFFF1146` | ROM `0x13C14 = [0,2,4,1,3]` | 2,4,1,3 | **3,1,4,2** |
| ICI0A F2 mirror `0x268CA` | F2 / `FFFF1146` | ROM `0x13C23 = [0,1,2,3,4]` | 1,2,3,4 | **4,3,2,1** |

The IMI1E row applies only when its main-path class writer at `0x27560–0x27562` is reached (after the `FFFF866F.bit6` arming condition and intervening gates). It is **not** a claim that each of four successive GR1E edges maps directly to the displayed slots. The two ICI0A rows are separate control-flow paths: Path A's `0x26D00` remap is selected when `FFFF8682.bit7` is clear; the early `0x268CA` mirror has its own `FFFF8684.bit7` admission gate and can precede the later Path-A/Path-B fork.

For all three normal tables, source value 0 maps to class 0 and class 0 causes the ICI0A selector consumer to skip its nonzero-class update. Out-of-range/sentinel values are not promoted as valid indices or slots: IMI1E counter 5+ selects `0x4E`; the F2 lookup domains and the downstream behavior of any invalid state require separate bounded handling.

Therefore the new report closes the **normal dataflow and table transformations**, but it does not claim a unique live source of `FFFF85C4[0]` at every selector update. The actual slot written depends on which class writer last updated the shared byte and whether the ICI0A consumer's admission gates pass. These values are internal event slots, not physical-cylinder identities.

## 6. Shared-state and chronology caveats

The path has multiple writers and spans two interrupt services:

1. `INT_ATU12_IMI1AE` writes both `FFFF1146` and `FFFF85C4[0]` from the `FFFF1101` / `0x13C1E` mapping at PCs `0x27560` and `0x27562`, on its qualified main path.
2. `INT_ATU02_ICI0A` has an early F2-to-class write through `0x13C23` at PC `0x268CA`, gated by `FFFF8684.bit7`.
3. ICI0A Path A has another F2-to-class write through `0x13C14` at PC `0x26D00`, gated by the Path-A fork (`FFFF8682.bit7==0`) and its preceding conditions.
4. The ICI0A selector path consumes the current `FFFF85C4[0]` byte and conditionally writes `FFFF3382` at PC `0x262E4`.

The static listing establishes at least these three class writers, their table mappings and their local gates. It does not establish ISR scheduling priority in a live cycle, relative arrival chronology, atomicity across the two handlers, which writer last owns the class byte at a particular selector update, whether an arming/sentinel pass has been followed by an ICI0A reset before a class write, the complete alternate-writer/copy census, or what happens when a sentinel is observed. Do not assume that every IMI1E counter increment is followed by a selector write before another event can update the shared state.

The separate `FFFF85E4` field must not be confused with this selector bridge. It is a shared timer-derived interval field written by both the ICI0A-side `sub_257AC` and the IMI1E handler; its unit and conversion remain unresolved. The class/selector bridge identified here runs through `FFFF1101`, `FFFF1146`, and `FFFF85C4[0]`, not through a demonstrated `FFFF85E4 → FFFF3382` arithmetic conversion.

## 7. Physical ignition reference — still not the selector identity

The 2008 MR18DE Versa service reference gives firing order **1–3–4–2** and ECM ignition output terminals:
- Cylinder 1 → ECM 17 (red).
- Cylinder 3 → ECM 22 (sky blue).
- Cylinder 4 → ECM 21 (green).
- Cylinder 2 → ECM 18 (light green).

The resulting physical firing/output sequence is **17 → 22 → 21 → 18**. This is a useful external reference, but the newly composed internal counter/class/slot mapping has not been synchronized to the first physical cylinder. Do not equate slot 1 with cylinder 1, or counter value 1 with the first firing event, until that anchor is traced.

The PHASE harness-side terminal is ECM 65 and POS is ECM 61. The external ECM-terminal-65-to-F501-board-to-PD4 connection is still unproven. The hardware pin mux and software capture function are a strong functional match, not a physical net trace.

## 8. Remaining discriminators

- Prove the F501 PCB route/protection path from ECM terminal 65 to SH7058 PD4/TIO1E; keep POS terminal 61 / PA0 separate.
- Establish live/operational activation and actual event cadence for IMI1E and ICI0A; no live edge or interrupt has been observed.
- Trace the runtime priority/order and shared-state writer precedence among IMI1E (`FFFF1146`, `FFFF85C4[0]`), ICI0A (`FFFF85C4[0]`, `FFFF3382`), and associated gates.
- Anchor the first selector slot to physical cylinder 1 using the actual PHASE/POS reference relationship and factory firing sequence. Keep slots ordinal until then.
- Resolve the counter-to-timer/event relationship and any counter-to-angle conversion; no degrees-per-count is established.
- Trace `FFFF3382` and its downstream selector-indexed structures into the per-cylinder Mode $06 current-cycle and EWMA result producers; their result-writer bridge remains open.
- Keep the PB5/TO7B-to-board-driver-to-ECM-terminal-73 solenoid path, output polarity/current transfer and actuator response separate and open.

No ECU, ROM, calibration values, XML/XDF/A2L, axes, hardware, PCB, harness or flash state changed. V23 remains canonical; V24 remains a noncanonical preview. Numeric VVT changes remain on hold.

## 9. Evidence/source pointers

- [MR18DE PHASE receive-path cross-check](EL19A_MR18DE_PHASE_RECEIVE_PATH_CROSSCHECK_V1_2027-01-02.md) — PD4/TIO1E, falling-edge capture, IME1E, GR1E interval path.
- [MR18DE/MR20DE service timing and ECM pin fingerprint](EL19A_MR18DE_MR20DE_VVT_SERVICE_TIMING_AND_ECM_PIN_FINGERPRINT_V1_2027-01-02.md) — separate PHASE/POS/IVT harness functions and mechanical timing envelope.
- [Phase-reference / physical ignition-output crosswalk](EL19A_PHASE_REFERENCE_IGNITION_OUTPUT_CROSSWALK_2026-12-25.md) — physical MR18DE firing order, coil-output terminals, and prior selector/Mode $06 context.
- [WO90377 phase synchronization / selector / Mode $06 follow-up](EL19A_WO90377_PHASE_SYNC_SELECTOR_MODE06_FOLLOWUP_2026-12-26.md) — startup phase state, selector writer and remaining physical-cylinder sync boundary.

RECORD_ONLY.


## 10. 2027-01-02 startup/arming chronology qualification

A later cross-check of the bounded startup/first-eligible ISR audit tightens the interpretation of `FFFF1101`:

- The `0x26FFE–0x27022` increment belongs to the `FFFF1E64.bit0==0` ATU12 branch, which exits before the class-store block.
- The `FFFF1E64.bit0==1` main branch tests `FFFF866F.bit6` at `0x27212–0x27218`. If clear, the first main-path visit arms the bit at `0x276AC–0x276B2`, writes `IVECT1` to `FFFF1101` at `0x276B6`, then increments/stores the sentinel byte at `0x276B8–0x276D2`; it exits without executing `0x27560–0x27562`.
- A later main-path visit with `FFFF866F.bit6` already set can reach the qualified class-writing block at `0x27546–0x27562`, subject to intervening calculation/scheduler gates.
- ICI0A Path A at `0x26BCC–0x26C32` clears `FFFF1101`; Path B at `0x26A9C–0x26AA2` also clears it. Thus the counter's 0–4 values are a shared phase-state domain that is created/reset across handlers, not a simple per-edge sequence.

This supersedes any reading of the composed table rows as “the first four GR1E edges yield slots 2,4,1,3.” Only the conditional value mapping is established. The order in which the counter enters each valid value, the event that resets/restarts it, the class-writer invocation, and the first physical cylinder anchor remain open.


## 11. 2027-01-02 additional ICI0A class-writer correction

A further fixed-PC audit found the ICI0A Path-A writer at `0x26D00`, which writes `ROM[0x13C14 + F2]` to `FFFF85C4[0]`. The table `0x13C14–0x13C18` is `00 02 04 01 03`, producing a different class permutation from the IMI1E `0x13C1E` table. The ICI0A early writer at `0x268CA` uses `0x13C23` (`00 01 02 03 04`) as an F2 identity mirror. This means at least three class producers exist; no unique runtime class source can be assumed. The source-specific compositions and gating are now in §4–§6. The `FFFF3382` result remains an internal event-slot selector, and the first-cylinder physical anchor remains open.


## 12. 2027-01-02 same-handler ordering qualification

The ICI0A selector consumer (`0x262D6–0x262E4`) appears before both ICI0A class-refresh stores (`0x268CA`, `0x26D00`) in the handler's control-flow region. The bounded branch-target search found no backward branch from those later stores to `loc_262D0`. Therefore the ICI0A writes are next-state/class refreshes for a subsequent selector service, not same-invocation feed-forward into the earlier `FFFF3382` store. A class value produced by IMI1E (`0x27562`) can be consumed by a later ICI0A invocation if it precedes that invocation; live interrupt priority and arrival chronology remain unobserved.
