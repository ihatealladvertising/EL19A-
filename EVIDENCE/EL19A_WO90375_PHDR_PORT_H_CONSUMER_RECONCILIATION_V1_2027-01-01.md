# WO90375 — Port H input consumer reconciliation V1

**Date:** 2027-01-01  
**Disposition:** RECORD_ONLY. The target callback's discrete input effects are partially followed to their first known consumers. No PHASE terminal mapping or cam-phase measurement is found.

## Target identity

- ROM: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.
- ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Pinned Stage-16 annotated listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Callback and input sample

The callback pointer at `off_21760+0x34` / ROM `0x21794` selects `loc_34820`. It loads Port H's PHIOR address `FFFFF728` and samples PHDR at `FFFFF72C`, PC `0x34840`. Startup configuration `PHIOR=0x8E00`, `PHCR=0` makes the pins read in this callback general GPIO inputs. The routine re-reads PHDR while converting the inputs into software state bits.

The mapping and bit polarity are:

| PHDR input | Target destination | Relation |
|---:|---|---|
| 0 | `FFFF9A09.bit1` | inverted |
| 1 | `FFFF8602.bit7` | direct |
| 2 or 4 | `FFFF35BB.bit2` | inverted selected input; ROM `0x8F69.bit1` selects PHDR bit 2 vs bit 4 |
| 5 | `FFFF9A06.bit0` | inverted |
| 7 | `FFFF9A0B.bit0` | inverted |
| 12 | `FFFF861E.bit1` | inverted |
| 13 | `FFFF861E.bit2` | inverted |
| 14 | `FFFF861E.bit0` | inverted |

The callback also assembles a composite status byte at `FFFF1860+0x89 = FFFF18E9` at PC `0x34A1C`, using the sampled inputs plus other software-state gates. The fixed-address listing has no direct code reader for `FFFF18E9` in the inspected set; no meaning is assigned.

These operations are state/level sampling. The callback does not record edge timestamps, count transitions, derive a pulse interval, or compute cam position/phase.

## 2. First downstream consumers of the clearest output flags

### PHDR bit 1 → FFFF8602.bit7

The bit is directly mirrored at PCs `0x3489E–0x348AE`. The flag is later read by `sub_6502C` in the APP (accelerator-pedal position) plausibility/selection routine. At `0x6509C–0x650A2`, it is one of the gates evaluated with `FFFF860D.bit3` before the routine selects/retains its candidate state. It is also tested in the surrounding Port-H-related status/qualification routine at `0x34EFC–0x34F02`.

This gives PHDR bit 1 a downstream role in a discrete APP/operating-state qualification path. The code does not convert it into a phase, edge count, crank/cam interval, or cam-angle value. Do not assign an exact physical switch name to the pin.

### PHDR bit 2 or 4 → FFFF35BB.bit2

The callback chooses PHDR bit 2 or bit 4 using ROM `0x8F69.bit1`; the selected input is mirrored with inverse polarity into `FFFF35BB.bit2` at `0x348B0–0x348E0`.

The Mode 22 CID `0x1302` status/reason-byte builder `sub_2ABE0` reads `FFFF35BB.bit2` at `0x2AC50–0x2AC58`. It contributes one predicate to the six-condition bitmap written at `FFFF2A2E). The output bit is set when `FFFF35BB.bit2` is clear. This is diagnostic status serialization, not a cam-phase calculation or a named fault attribution.

### Remaining Port H destinations

- `FFFF9A06.bit0` is read as a snapshot byte by `sub_84CF4` at `0x84D7C`; the existing bounded consumer trace does not assign its physical meaning.
- `FFFF9A0B` has a separate bit-5 option/configuration use documented in WO65236, but that is not the callback's bit-0 destination. Do not merge the two bits.
- `FFFF9A09.bit1` and `FFFF861E.bit0..2` remain discrete state flags in this trace; no phase-angle or pulse-time consumer is identified for them.
- `FFFF1F4B/FFFF1F4C`, written by the callback's two zero-vector branches, are separate state-transition flags described in FND-000054 / REC-000055. Their zero-vector outputs do not create a sensor measurement.

## 3. What this says about PHASE terminal 65

The callback is strong evidence that Port H is sampled as a set of general-purpose discrete inputs. Its first identified downstream uses are APP/operating-state qualification, a Mode 22 status bit, and unclassified state latches. It is not a cam-phase measurement path in the code examined.

Together with the previously established facts:

- The active ICI0A path remains the channel-0 capture route into timer/engine-speed lineage and is a POS/crank-reference candidate. A separate channel-1E capture path is now established in the 2027-01-02 PD4/TIO1E report as the firmware-side PHASE candidate.
- The P0340-only `FFFF98CE` operand is a snapshot of `FFFF9984`; `sub_396CC` writes the source from `FFFF85D0` or a bounded/history update. Both branches are timer-derived, not measured cam phase.
- Port C bit 1 is sampled as an SCI/control gate.
- Port D bits 8–11 are selected as PULS0–PULS3 APC alternate outputs by `PDCRH=0x0055`; the PDDR checks belong to APC output/state qualification, not external GPIO sensor inputs. PD4/TIO1E is the separate capture candidate.
- None of these target-side software paths maps an input to ECM terminal 65.

The PD4/TIO1E capture path is the strong firmware-side PHASE receiver candidate; however, no physical target-side net from external ECM terminal 65 through the F501 board to SH7058 PD4 has been established. The Port H inputs remain possible diagnostic/switch inputs, but the exact external net assignments remain unknown.

## 4. Next decisive evidence

A part-number-matched F501 ECU schematic/PCB image or an unpowered continuity trace from ECM terminal 65 to the SH7058 package is required to identify the physical receive pin. If it reaches Port H, the exact PHx input can then be compared with this callback and any separate pin-mux/interrupt configuration. A boolean level read alone would establish only presence/state; a cam-phase feedback claim would still require a demonstrated edge-time or angle calculation.

The PB5/TO7B → board driver → ECM terminal 73/IVT solenoid join remains separately open.

## 5. Source pins

- Pinned Stage-16 LST: `0x21794`, `0x34820–0x34Cxx`, `0x2AC50–0x2AC78`, `0x6502C–0x650A6`, `0x84D7C`, `0x39084`.
- `EVIDENCE/EL19A_WO90375_PHDR_PORT_H_INPUT_BANK_ASSESSMENT_V1_2027-01-01.md` — PHDR direction setup and callback input map.
- `EVIDENCE/EL19A_APP_TO_COMMANDED_THROTTLE_FULL_CHAIN_TRACE_V1_2027-01-01.md` — `sub_6502C` APP plausibility/selection context.
- `CONTROL/WO65058.md` — `0x0A0F2` target input/gate context; note its `FFFF8603.bit7` use is a different adjacent byte from `FFFF8602.bit7`.
- `CONTROL/WO90274.md` — Mode 22 CID `0x1302` status-byte composition and `FFFF35BB.bit2` contribution.
- `CONTROL/WO90228.md` / `EVIDENCE/EL19A_WO90228_VECTOR_CONSUMER_FOLLOWTHROUGH_V10.md` — `FFFF9A06` snapshot consumer boundary.
- [Renesas SH7058 Hardware Manual](https://www.renesas.com/en/document/mah/sh-2e-sh7058-f-ztat-tm-hardware-manual) — Port H PHIOR/PHCR/PHDR definitions.

No ROM, calibration values, XML/XDF/A2L, ECU state, PCB, harness or hardware changed.

RECORD_ONLY.

## 2027-01-02 Port D mux correction

The active Port D setup uses `PDCRH=0x0055` for PULS0–PULS3 outputs. The prior discrete-input description is superseded. See the 2027-01-02 PD4/TIO1E PHASE receive-path cross-check.


## 2027-01-02 PHASE receiver / Port D correction

A separate target channel-1E capture path is established at PD4/TIO1E (falling-edge into GR1E, IME1E enabled, ISR consumes GR1E). This supersedes the earlier negative statement above about no receiver candidate. `PDCRH=0x0055` maps PD8–PD11 to PULS0–PULS3 APC outputs, not discrete GPIO sensor inputs. The external ECM65-to-PD4 board net and count-to-angle conversion remain unproven.
