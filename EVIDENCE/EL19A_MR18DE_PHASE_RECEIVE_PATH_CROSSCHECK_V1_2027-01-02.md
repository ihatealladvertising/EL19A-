# EL19A MR18DE PHASE receive-path cross-check V1 — 2027-01-02

**Disposition:** RECORD_ONLY. Static firmware receive architecture is identified; external terminal-to-board-net and live waveform remain unverified.

**Target:** stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N, 1 MiB.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f9d5f64fd6a`.

## 1. Result

The target does have a distinct second ATU-II input-capture path suitable for the MR18DE PHASE signal:

- The Port D setup routes **PD4 to TIO1E**, with PD4 configured as an input.
- Channel 1's **TIOR1C is initialized to `0x06`**, selecting falling-edge input capture on TIO1E into **GR1E**.
- **TIER1A is initialized to `0x0010`**, setting IME1E and enabling the channel-1E capture/compare interrupt request.
- Vector entry `0x20194` points to `INT_ATU12_IMI1AE` at `0x26F46`. That handler reads GR1E and processes its timer values through interval/difference arithmetic and retained state.
- The already identified PA0 / TI0A / ICR0A / ICI0A path is separate. This is consistent with the MR18DE external split between POS (crank) and PHASE (cam).

**This is now a strong firmware-side PHASE-receiver match, not yet a physical terminal-65 proof.** The exact F501 PCB net from ECM terminal 65 to SH7058 PD4/TIO1E has not been established. No live interrupt or sensor edge was observed.

## 2. External MR18DE signal contract

The C11 MR18DE service wiring separates:
- **PHASE:** sensor connector F21 pin 3 → ECM terminal 65.
- **POS:** sensor connector F15 pin 3 → ECM terminal 61.

These are separate signal inputs, with their own sensor supply and ground references. The service timing/pin fingerprint is documented in [the companion MR18DE/MR20DE VVT report](EL19A_MR18DE_MR20DE_VVT_SERVICE_TIMING_AND_ECM_PIN_FINGERPRINT_V1_2027-01-02.md).

The service-terminal numbering is an external harness/ECM connector fact. It does not identify SH7058 package lead 65, nor does it by itself prove a terminal-65-to-PD4 PCB trace.

## 3. Target pin mux: PD4 → TIO1E

Target routine `sub_258A4` configures Port D from the port-register block:

| Target PC | Register | Value | Meaning |
|---|---|---:|---|
| `0x258EC` | PDDR `FFFFF746` | `0x0F02` | Port D data-register initialization; PDDR is not the direction register |
| `0x258F0` | PDIOR `FFFFF740` | `0x30EF` | PD4 direction bit 4 is 0 (input) |
| `0x258F4` | PDCRH `FFFFF742` | `0x0055` | PD8/PULS0, PD9/PULS1, PD10/PULS2, PD11/PULS3 alternate outputs |
| `0x258FA` | PDCRL `FFFFF744` | `0x0104` | PD4MD bit 8 selects TIO1E; bit 2 also selects PD1/TIO1B |

The Renesas SH7058 manual defines PD4MD as the selector for PD4/TIO1E: 0 is GPIO; 1 selects the ATU-II TIO1E input-capture/input-output-compare function. It also states that PFC must be configured when an ATU-II external pin is used. Therefore the target's `PDCRL=0x0104` and `PDIOR=0x30EF` form a coherent PD4/TIO1E input configuration. The same `sub_258A4` call sets `PDCRH=0x0055`, selecting PD8/PULS0, PD9/PULS1, PD10/PULS2 and PD11/PULS3 as alternate-function APC pulse outputs; those four pins must not be treated as additional GPIO sensor inputs.

Renesas' package table maps TIO1E to FP-256H lead 253 / BP-272 ball D2. This is a package pin-function reference only; the exact fitted package and PCB net still need confirmation. Keep the external **ECM terminal 65** numbering separate from the MCU package lead/ball numbering.

## 4. Target timer setup and interrupt enable

Routine `sub_243AE` starts from ATU-II channel-0 base `FFFFF420`, adds `0x20`, and configures channel 1 at `FFFFF440`:

- PC `0x24400`: byte write `0x06` to `TIOR1C` at `FFFFF45B`.
- PC `0x24422`: word write `0x0010` to `TIER1A` at `FFFFF462`.
- PC `0x24426`: word write `0x0000` to `TIER1B` at `FFFFF464`.

In `TIOR1C`, bits 2:0 are IO1E2:IO1E0. The SH7058 manual's input-capture table defines `110b` as **falling-edge capture into GR1E at TIO1E**. In `TIER1A`, bit 4 is IME1E; `0x0010` therefore enables IMI1E requests when the associated input-capture/compare-match flag is set.

The setup call chain is explicit:
- `sub_246EC` calls `sub_243AE` and later calls `sub_258A4`.
- `sub_24D98` calls `sub_246EC` at PC `0x24D9A`.
- `sub_24D98` is called at PC `0x2508A`.

The earlier `sub_2898` reset helper clears the timer configuration, but it is not the final state: the later `sub_243AE` path writes the capture mode and IME1E enable. This corrects the earlier audit that missed the immediate `0x0010` write at PC `0x24422`.

## 5. Capture handler and timed re-arm behavior

Vector-table entry `0x20194` contains the pointer `0x00026F46`, labelled `INT_ATU12_IMI1AE`.

Within that handler, with R11 holding `FFFFF440`, the code reads **GR1E at `FFFFF44C`** at PCs `0x26FC4`, `0x27034`, `0x270D0`, and `0x27112`. One explicit interval path at PC `0x27034` subtracts the retained word at `FFFF1290` (`FFFF1054 + 0x23C`) from the captured GR1E word and stores the delta at `FFFF1C50` (`FFFF1990 + 0x2C0`). Further arithmetic/scaling and retained-state updates follow; the handler also writes a GR1E-derived calculated value to `FFFF85E4` at PC `0x271F2`. A separate consumer later reads `FFFF85E4` and computes `FFFF8596`, but the physical units and role remain unresolved. This is a consequential interval-processing path, not just a vector stub.

There is also a two-mode timer handoff around the adjacent ICI0A / IMI1E handlers:

- In the ICI0A-side tail, PCs `0x26F06–0x26F0C` clear bit 2 of `TIOR1C` (the IO1E2 bit); PCs `0x26F0E–0x26F12` write `TCNT1A + 2` to `GR1E`.
- In the IMI1E handler, the qualifying branch at PCs `0x26FDC–0x26FE6` sets bit 2 of `TIOR1C` again.

Thus the code temporarily changes the E-channel mode and schedules a near-term compare before restoring the falling-edge input-capture encoding. The exact state machine and edge-qualification intent remain to be fully traced, but this handoff further supports an active coordinated timer-input path.

The ISR's arithmetic establishes timestamp/interval processing; it does **not** establish a direct raw-count-to-crank-degree or cam-degree conversion. It also does not prove that the input is physically terminal 65 until the board net is joined.

## 6. Reconciliation with previous input-path findings

- **PA0 / ICI0A** remains a separate active channel-0 capture candidate, best matched to the MR18DE POS/crank input. The physical terminal-61-to-PA0 join is not proven.
- **PD4 / TIO1E** is the newly identified channel-1E capture candidate, best matched to the separate MR18DE PHASE/cam input. Its physical terminal-65-to-PD4 join is not proven.
- PD8–PD11 are selected as PULS0–PULS3 APC alternate-function outputs by `PDCRH=0x0055`; the existing PDDR references belong to APC output/state qualification and are not evidence of a separate external sensor input. PD4/TIO1E is the distinct input-capture candidate.
- Port C bit 1 and the sampled Port H bits retain their previously traced serial/control and discrete-state roles.
- P0340-associated `FFFF98CE` remains a copied/filtered timer-derived qualifier from the ICI0A-related timing state; it is not the GR1E capture timestamp or a measured cam angle.
- `FFFF1113–FFFF1116` remain an unproven donor-derived phase-history analogy. This pass does not establish them as GR1E outputs or as target-side cam-angle samples.

## 7. Confidence and remaining boundary

| Claim | Disposition |
|---|---|
| PD4 is muxed to TIO1E in the target configuration | High — target writes `PDCRL=0x0104`; SH7058 manual defines PD4MD |
| TIO1E is configured for falling-edge capture into GR1E | High — target writes `TIOR1C=0x06`; manual defines IO1E2:0 = 110 |
| IMI1E interrupt is enabled by target setup | High — target writes `TIER1A=0x0010`; manual defines IME1E at bit 4 |
| IMI1E handler consumes GR1E timer values | High — direct reads and subsequent arithmetic in target ISR |
| This receive path corresponds to MR18DE PHASE terminal 65 | Strong functional match; physical terminal-to-PCB net remains open |
| GR1E delta reaches a downstream interval state (`FFFF1C50`, `FFFF85E4`) | High — direct ISR arithmetic and stores; units/meaning remain unresolved |
| GR1E/IMI1E service can update the class consumed by `FFFF3382` | High — `FFFF1101` → `0x13C1E` → `FFFF85C4[0]`; ICI0A maps the current class through `0x13C0F` under admission gates |
| `FFFF85C4[0]` has a unique producer | No — at least three writers are identified: IMI1E `0x27562`, ICI0A early F2 mirror `0x268CA` via `0x13C23`, and ICI0A Path-A F2 remap `0x26D00` via `0x13C14` |
| `FFFF85E4` interval field directly feeds `FFFF3382` | Not established; it is a shared timer-derived interval field with multiple writers |
| Captured values are already degrees of cam or crank angle | Not established |
| A one-shot VVT calibration can safely use the AF72 raw Z values as degrees | Not established; keep numeric changes on hold |

## 8. Next discriminator

The highest-value next step is a part-number-matched F501 ECU board schematic/PCB net trace, or an already available board image with enough detail to trace **ECM terminal 65 → protection/conditioning → SH7058 PD4/TIO1E (FP-256H lead 253 / BP-272 ball D2, subject to package confirmation)**. Keep the POS terminal-61 / PA0 join separate.

The GR1E/IMI1E-to-selector path is now statically connected through a conditional event-renewal/classification route: `FFFF1101` is mapped by ROM `0x13C1E`, and the result is stored to `FFFF85C4[0]` (and FFFF1146) at PCs `0x27560–0x27562` on a later eligible main-path invocation. It is not the only class source: ICI0A has a later-in-handler F2 identity-mirror writer at `0x268CA` via `0x13C23`, and a Path-A F2 remap writer at `0x26D00` via `0x13C14`. The selector consumer maps whichever class byte is current through `0x13C0F` to `FFFF3382` at `0x262D6–0x262E4`, subject to nonzero-class and additional event-validity gates. See `EL19A_GR1E_PHASE_CLASS_TO_FFFF3382_EVENT_SELECTOR_TRACE_V1_2027-01-02.md`. The separate `FFFF85E4` interval field remains shared timer-derived state and is not the direct selector input. First-cylinder anchoring, live ISR chronology/writer precedence, physical terminal-65-to-PD4 board net, and counter-to-angle conversion remain open. Do not infer an AF72 degree/count scale from the mechanical 40° VVT envelope.

No physical measurement, flash, ECU operation, ROM edit, calibration edit, axis edit, XML/XDF/A2L edit or hardware change was made. V23 remains canonical; V24 remains a noncanonical preview.

## 9. Source references

- [Renesas SH7058 Hardware Manual — TIOR1A–D and IO1E capture-mode encoding](https://www.renesas.com/en/document/mah/sh-2e-sh7058-f-ztat-tm-hardware-manual#page=288) — printed pp. 288–291.
- [Renesas SH7058 Hardware Manual — TIER1A / IME1E](https://www.renesas.com/en/document/mah/sh-2e-sh7058-f-ztat-tm-hardware-manual#page=329) — printed pp. 329–330.
- [Renesas SH7058 Hardware Manual — PDCRL / PD4MD](https://www.renesas.com/en/document/mah/sh-2e-sh7058-f-ztat-tm-hardware-manual#page=804) — printed pp. 804–805.
- [Renesas SH7058 Hardware Manual — ATU-II TIO1E pin function and package pin table](https://www.renesas.com/en/document/mah/sh-2e-sh7058-f-ztat-tm-hardware-manual#page=246) — printed pp. 246–247 and p. 55.
- [MR18DE/MR20DE VVT service timing and ECM pin fingerprint](EL19A_MR18DE_MR20DE_VVT_SERVICE_TIMING_AND_ECM_PIN_FINGERPRINT_V1_2027-01-02.md).
- [WO90375 FFFF98CE P0340 operand source backtrace](EL19A_WO90375_FFFF98CE_SOURCE_BACKTRACE_V1_2027-01-01.md).

RECORD_ONLY.


### PD8–PD11 mux correction

The `PDCRH=0x0055` setting in the same active `sub_258A4` initialization selects PD8/PULS0, PD9/PULS1, PD10/PULS2 and PD11/PULS3 (Renesas SH7058 manual, PDCRH bit map). Earlier descriptions of these pins as GPIO input-level sensor candidates are superseded. Their existing PDDR tests are part of the APC pulse-output/state qualification path. PD4/TIO1E remains the separate input-capture candidate.


### GR1E interval-data boundary

The explicit PC `0x27034` path establishes the arithmetic sequence — captured `GR1E` minus retained `FFFF1290`, stored at `FFFF1C50`. The handler also produces a derived value at `FFFF85E4`, which a separate consumer uses to calculate `FFFF8596`. These are timer-interval side paths and do not themselves form the selector bridge. The separate GR1E/IMI1E renewal-counter/class route to `FFFF85C4[0]` and then the ICI0A-side `FFFF3382` lookup is established in the companion selector trace. Neither path supplies cam-angle units.


## 2027-01-02 selector bridge correction

The earlier §7/§8 statement that the GR1E-derived service did not connect to `FFFF85C4` / `FFFF3382` is superseded. The static bridge is through the IMI1E phase-reference renewal counter `FFFF1101`, not through a proven `FFFF85E4` angle calculation: `FFFF1101` → ROM `0x13C1E` → paired stores to `FFFF1146` and `FFFF85C4[0]` at PCs `0x27560–0x27562`; the ICI0A consumer then maps `FFFF85C4[0]` through ROM `0x13C0F` to `FFFF3382` at `0x262D6–0x262E4` when its admission checks pass. The dedicated [GR1E-to-selector trace](EL19A_GR1E_PHASE_CLASS_TO_FFFF3382_EVENT_SELECTOR_TRACE_V1_2027-01-02.md) records the counter/class/slot composition and its caveats. `FFFF85E4` remains a separate, shared timer-interval field. Physical wiring, ISR chronology, first-cylinder synchronization and count-to-angle units remain unresolved.


## 2027-01-02 ATU12 arming-pass qualification

The `FFFF1101` → `0x13C1E` → `FFFF85C4[0]` class mapping is a conditional state flow across ISR invocations, not a single GR1E capture increment followed immediately by the table store. The `0x26FFE–0x27022` increment is on the `FFFF1E64.bit0==0` branch, which exits before the class store. On the main branch, a clear `FFFF866F.bit6` routes to the arming path at `0x276AC`: it sets bit6, seeds `FFFF1101` with `IVECT1` (`0x4E`) and increments that sentinel before exit. Only a later main-path invocation with bit6 already set can reach the class-write block at `0x27546–0x27562`, subject to subsequent gates. ICI0A Path A/Path B can reset `FFFF1101` at `0x26C32` / `0x26AA2`. See §10 in the dedicated GR1E selector trace. This is why the valid 1–4 table mapping must not be read as the first four physical cam edges or as a live event chronology.


## 2027-01-02 additional shared-class writer correction

`FFFF85C4[0]` is not uniquely written by IMI1E. In addition to the GR1E-associated IMI1E class writer at `0x27562`, ICI0A has an early F2 mirror at `0x268CA` through ROM `0x13C23` and a Path-A F2-to-class remap at `0x26D00` through ROM `0x13C14`. These sources compose to different internal slot permutations through `0x13C0F`; see §§4–6 and §11 of the dedicated selector trace. Runtime writer chronology remains open.


## 2027-01-02 ICI0A class-refresh ordering note

The ICI0A selector consumer at `0x262D6–0x262E4` executes earlier in the handler's code flow than the ICI0A class-refresh stores at `0x268CA` and `0x26D00`. No backward branch from either later store to `0x262D0` was found in the bounded review. Treat those ICI0A stores as next-state refreshes; the IMI1E writer in the separate ISR is the cross-handler source that can populate the shared class before a later ICI0A selector read, subject to live chronology.


The ICI0A mirror/remap writers are later than the selector read/store block in the same handler. They should not be read as values feeding that earlier `FFFF3382` write in the same invocation; they prepare shared class state for a subsequent selector service. See the dedicated selector report §12.
