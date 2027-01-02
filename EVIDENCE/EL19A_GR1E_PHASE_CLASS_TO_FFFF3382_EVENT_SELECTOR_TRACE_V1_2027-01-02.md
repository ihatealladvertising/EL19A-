# EL19A GR1E phase-class to FFFF3382 event-selector trace V1 — 2027-01-02

**Disposition:** `RECORD_ONLY`. Static cross-ISR dataflow is now connected from the configured channel-1E capture service to the four-value internal event-slot selector. Physical ECM-terminal wiring, live interrupt chronology, first-cylinder synchronization, and count-to-angle conversion remain open.

**Target:** stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N, 1 MiB.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f9d5f64fd6a`.  
**Pinned Stage-16 annotated listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Executive result

The separate ATU-II channel-1E receive path is not only configured and serviced: its ISR updates a renewal counter which is converted into the phase-classification byte that the ICI0A selector path later maps to `FFFF3382`.

The proven static composition is:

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

## 2. Channel-1E capture and renewal counter

The receiver setup and ISR are detailed in [the PHASE receive-path cross-check](EL19A_MR18DE_PHASE_RECEIVE_PATH_CROSSCHECK_V1_2027-01-02.md):

- `sub_258A4` configures PD4 as input and selects TIO1E with `PDCRL=0x0104`.
- `sub_243AE` writes `TIOR1C=0x06` (falling-edge capture into GR1E) and `TIER1A=0x0010` (IME1E enabled).
- Vector entry `0x20194` points to `INT_ATU12_IMI1AE` at `0x26F46`.
- The handler reads GR1E at several PCs and performs timer-interval calculations.
- Under its handler/re-arm and history gates, PC `0x26FFE` reads `FFFF1101` (GBR `FFFF1054+0xAD`), increments it with a saturating byte operation, and PC `0x27022` writes the new value back.

The increment is therefore a **phase-reference renewal/event counter update associated with the IMI1E handler**, not an unconditional count of all physical cam edges. The current static trace does not establish live event frequency, actual event arrival order, or whether every physical PHASE edge satisfies the ISR's software gates.

## 3. Counter-to-class mapping and paired state writes

Later in the same IMI1E handler:

- PC `0x27546` reloads `FFFF1101`.
- PCs `0x27548–0x2754E` compare the counter against 5.
- If the counter is 0–4, PCs `0x27554–0x27558` index ROM table `0x13C1E`.
- If it is 5 or greater, PC `0x27550` loads `IVECT1`; the low byte subsequently stored is `0x4E`. Treat this as an invalid/sentinel path, not a valid event class.
- PCs `0x2755A–0x27562` store the same selected byte to:
  - `FFFF1146` at PC `0x27560` (GBR+0xF2; phase-class staging byte / F2).
  - `FFFF85C4[0]` at PC `0x27562` (the phase-classification byte consumed by the selector path).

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

There is a second writer to the same `FFFF85C4[0]` state:

- In the ICI0A handler, PCs `0x268BC–0x268CA` read F2 from `FFFF1146`, index ROM table `0x13C23`, and store the result to `FFFF85C4[0]`.
- The first five bytes at `0x13C23–0x13C27` are `00 01 02 03 04`, an identity mapping over normal classes 0–4. This path mirrors F2 back into the phase-class byte for those values.

The ICI0A selector consumer then uses the class byte:

- PC `0x2628A` tests `FFFF85C4[0]`; a zero class branches around the selector update.
- PCs `0x26292–0x262B8` perform additional source/equality checks involving ROM bytes `0x8D8B` and `0x8D8A`.
- PCs `0x262BA–0x262C0` test the bit-7 admission/re-arm state at `FFFF866C+9`; the set condition skips the update.
- On the admitted path, PC `0x262D6` reads `FFFF85C4[0]`, PC `0x262DE` indexes ROM table `0x13C0F`, and PC `0x262E4` writes the table result to `FFFF3370+0x12 = FFFF3382`.

ROM `0x13C0F–0x13C13` is `00 04 03 02 01`, giving the class-to-slot map below. The direct selector consumer is in the ICI0A service path; it consumes shared state that the IMI1E path can write.

## 5. Composed counter-to-event-slot mapping

For counter values in the valid 1–4 range, composing `0x13C1E` with `0x13C0F` gives:

| `FFFF1101` counter | `0x13C1E` class written to `FFFF85C4[0]` | `0x13C0F` event slot written to `FFFF3382` | Qualification |
|---:|---:|---:|---|
| 0 | 0 | No update on the ICI0A path's nonzero-class gate | Null/baseline class |
| 1 | 3 | 2 | Requires ICI0A selector admission |
| 2 | 1 | 4 | Requires ICI0A selector admission |
| 3 | 4 | 1 | Requires ICI0A selector admission |
| 4 | 2 | 3 | Requires ICI0A selector admission |
| 5+ | `0x4E` sentinel | Not assigned | Outside the valid class table; downstream handling not promoted as a valid slot |

Thus the cross-ISR counter-to-selector composition is **statically resolved** for counter values 1–4. It supplies internal event-slot values, not a proof of physical-cylinder identity.

## 6. Shared-state and chronology caveats

The path has multiple writers and spans two interrupt services:

1. `INT_ATU12_IMI1AE` writes both `FFFF1146` and `FFFF85C4[0]` from the `FFFF1101` / `0x13C1E` mapping at PCs `0x27560` and `0x27562`.
2. `INT_ATU02_ICI0A` later/independently can read `FFFF1146`, map it through `0x13C23`, and write `FFFF85C4[0]` at PC `0x268CA`.
3. The ICI0A selector path consumes `FFFF85C4[0]` and conditionally writes `FFFF3382` at PC `0x262E4`.

The static listing establishes these writers, data dependencies and gates. It does not establish ISR scheduling priority in a live cycle, relative arrival chronology, atomicity across the two handlers, which writer last owns the class byte at a particular selector update, or what happens when a sentinel is observed. Do not assume that every IMI1E counter increment is followed by a selector write before another event can update the shared state.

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
