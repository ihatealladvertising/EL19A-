# WO90375 — Remaining port data-register read boundary and ECU identity limit V1

**Date:** 2027-01-01  
**Disposition:** RECORD_ONLY. This closes the listed indexed port data-register reads only. A subsequent ATU-II/PFC cross-check identified a separate PD4/TIO1E input-capture path; its physical terminal-65-to-MCU board join remains unresolved.

## Target identity

- ROM: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N, 1 MiB.
- ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Pinned Stage-16 annotated listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Remaining port data-register read classification

This closes the specific data-register read sites in the current SH7058 MMIO census; it is not a global proof against all indirect/peripheral/DMA mechanisms.

| Port data register | Read PCs / function | Instruction-level use | Input conclusion |
|---|---|---|---|
| PADR `FFFFF726` | `0x3B76E`, `0x3B8BA` in `sub_3B2B0` | Reads the word, masks the output-latch bit being changed, merges a RAM-selected value, and writes the word back. The value is not tested as a sampled external state. | RMW/configuration only. PA0 remains a separate active ICI0A capture input; PA7 is not independently consumed as a GPIO sample in these paths. |
| PBDR `FFFFF738` | `0x3B782` in `sub_3B2B0` | Port B direction is initialized `PBIOR=0xFFFF`; readback is used in output-latch RMW/configuration. | Not a sensor input. |
| PFDR `FFFFF74E` | `0x21678` in `sub_21642`; `0x25160` in `sub_24F42` | `0x21678` clears PFDR bit 12 and writes the word back; `0x25160` clears a selected latch bit and writes it back. No branch or RAM value is derived from the pin sample. | RMW only; no cam-sensor input use found. |
| PLDR `FFFFF75E` | `0x0EA0/0x0EAE`, `0x4A9E/0x4AAE`, `0x3495A`, `0x238B2` | PLIOR is initialized to `0x37EF` by `sub_2598E` (calls at `0x238A8` and `0x2503E`). Bits 5 and 7 are therefore outputs. The bit-5 paths change the PLDR output latch; the bit-7 path at `0x3495A` is readback of an output bit. At `0x238B2`, the value in R0 is overwritten by `sub_24166` before any use; the delay slot stores the helper's R2 result instead. | No sampled Port L input consumed. |
| PEDR / PGDR / PJDR / PKDR | `0x3B822`, `0x3B900` and the adjacent `sub_3B2B0` register sequence | Read and immediately written back unchanged as part of the port setup/RMW sequence. | No independent input-state consumer found. |

The Port H, Port C and Port D input paths are not part of this negative group; they are genuine level samples and are described in the preceding evidence notes:

- Port H: `loc_34820` samples PHDR and converts selected pins into discrete state/mode flags.
- Port C: PC1/PCDR.bit1 is used as a serial/control gate.
- Port D: active `sub_258A4` sets `PDCRH=0x0055` and routes PD8–PD11 to PULS0–PULS3 APC alternate outputs. The PDDR reads belong to APC output/state qualification, not GPIO sensor sampling.
- Port A: PA0/TI0A is the sole active capture route, through ICI0A, and is a crank/POS interval candidate rather than proven PHASE.

None of the Port H/C/D read consumers identified in these traces timestamps transitions, counts cam pulses, calculates a phase period, or produces a measured cam-angle word.

## 2. Reconciliation with the PHASE/POS hypothesis

The evidence set now separates the candidates clearly:

1. **PA0 / ICI0A:** actual active input capture; the ISR reads ICR0A and the downstream lineage feeds timer interval / engine-speed state. This is the best POS/crank-reference candidate, but the connector-to-board-to-pin join is still not proven.
2. **Port H:** actual polled GPIO input bank; first consequential consumers include APP plausibility gating through `FFFF8602.bit7` and Mode 22 status composition through `FFFF35BB.bit2`. Not a cam-phase measurement.
3. **Port C bit 1:** polled serial/control handshake gate; not cam phase.
4. **Port D bits 8–11:** PULS0–PULS3 APC alternate outputs; their PDDR reads are output/state qualification, not discrete sensor inputs or cam phase.
5. **P0340 `FFFF98CE`:** snapshot of `FFFF9984`; its source is written by `sub_396CC` from `FFFF85D0` or bounded/history timer-derived state. Not measured cam phase.

The later 2027-01-02 timer/PFC cross-check establishes PD4/TIO1E as a separate channel-1E falling-edge capture candidate: PDCRL=0x0104, TIOR1C=0x06, TIER1A=0x0010, GR1E reads in INT_ATU12_IMI1AE. This is distinct from the PA0/ICI0A channel-0 POS/crank candidate, Port H GPIO state readers, and Port C serial/control input. PD8–PD11 are PULS outputs, not GPIO input readers. The ECM terminal 65 → board protection/conditioning → PD4/SH7058 package net is still not proven. Do not conclude the terminal assignment from firmware alone.

## 3. ECU identity and public hardware-document boundary

The target ROM contains an 11-byte ASCII identification field at `0x8204` and the corresponding copy at `0x820F`; the pinned bytes are `1EL19A00000`. The project’s Nissan firmware identifier register records 12 MR18DE/C11 2008 applications with FID `8CMCKRN5), including multiple `23710-ELxx` part-number variants. The matching `1EL19A` record is `23710-EL19A` (2008, MR18DE, 5MT, NAM, 2WD, no ABS/ASCD in that source listing). The same FID also appears against other listed part numbers/configurations. The register explicitly classifies these as an exact software-code/part-suffix metadata crosswalk only, **not automatic binary equivalence or proof of identical physical board revision**.

The Nissan 2008 Versa parts catalogue also lists multiple ECM applications according to equipment/production details; those external part numbers cannot be silently substituted for the target's `23710-EL19A` candidate. The actual ECM label / Consult C-III ECU part number is needed to select a part-number-matched board document.

A public search for `8CMCKRN5`, `1EL19A`, and `23710-EL19A` did not surface a part-number-matched F501 PCB photograph, schematic, or SH7058 package-pin netlist. Unrelated Nissan SH7058/NEC007 board photos are not transferable to this target.

### What would close it

The next decisive artifact is one of:

- a clear photo of the actual ECU's full label, including its Nissan `23710-...` part number and any board/Hitachi identifier;
- the exact Nissan ECU connector-to-PCB schematic for that part number; or
- unpowered continuity from ECM connector terminal 65 to the fitted SH7058 package pin/board net, followed by confirmation of that pin's configured mux and software consumer.

After the exact ECU part number/board is fixed, the same method should be applied separately to terminal 73 → driver → PB5/TO7B. The output and input hardware joins must remain separate.

## 4. Source pins

- Pinned listing: `0x0E9A–0x0EB6`, `0x21674–0x2167E`, `0x238A8–0x238B6`, `0x24960–0x2498C`, `0x2598E–0x259A2`, `0x25160–0x25168`, `0x34956–0x34960`, `0x3B766–0x3B7A6`, `0x3B8B4–0x3B910`.
- `CONTROL/WO65175.md` — target identification bytes at `0x8204/0x820F), `1EL19A00000).
- `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_ecu_firmware_identifier_register.tsv` — source lines 2696–2716, same FID `8CMCKRN5) across 12 MR18DE/C11 ECM P/N entries; `EXACT_23710_SUFFIX_CROSSWALK_ONLY;NO_AUTOMATIC_MASTERROM_OR_ROM_IMAGE_EQUIVALENCE).
- `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/NTB09-116_VERSA_C11_MR18DE_ECM_APPLICATION_CROSSWALK.tsv` — same-family bulletin Table A and requirement to confirm the actual C-III ECM part number.
- `EVIDENCE/EL19A_WO90375_PHDR_PORT_H_INPUT_BANK_ASSESSMENT_V1_2027-01-01.md`, `EL19A_WO90375_PHDR_PORT_H_CONSUMER_RECONCILIATION_V1_2027-01-01.md`, and `EL19A_WO90375_PORT_C_D_GPIO_INPUT_CANDIDATE_RECONCILIATION_V1_2027-01-01.md`.
- `EVIDENCE/EL19A_WO90375_FFFF98CE_SOURCE_BACKTRACE_V1_2027-01-01.md`.
- [Nissan official 2008 Versa ECM parts catalogue](https://parts.nissanusa.com/v/2008/nissan/versa/engine--control-modules).
- [Nissan 23710-EL19C supersession listing (replaced by 23710-EL19A)](https://www.nissanpartsdeal.com/parts/nissan-engine-control-module~23710-el19c.html).
- [BitSoftware Nissan Hitachi Petrol Gen1 SH7058 software catalogue](https://www.bitsoftware.com/bitedit/catalog/sw/46) — firmware family listing only; not a board pinout.
- [Renesas SH7058 Hardware Manual](https://www.renesas.com/en/document/mah/sh-2e-sh7058-f-ztat-tm-hardware-manual) — port register direction/data semantics.

No ROM, calibration values, XML/XDF/A2L, ECU state, PCB, harness or hardware changed.

RECORD_ONLY.

## 2027-01-02 supersession note

The earlier broad negative on any second capture input is withdrawn. See `EL19A_MR18DE_PHASE_RECEIVE_PATH_CROSSCHECK_V1_2027-01-02.md`: F501 routes PD4 to TIO1E, configures falling-edge capture into GR1E, enables IME1E, and services GR1E values in the IMI1E handler. The external terminal-65-to-board net and degree conversion remain open.


## 2027-01-02 Port D mux correction

The active `sub_258A4` setup writes `PDCRH=0x0055`, selecting PD8/PULS0, PD9/PULS1, PD10/PULS2 and PD11/PULS3. This supersedes the prior description of PD8–PD11 as GPIO inputs/discrete gates. Their PDDR accesses are APC pulse-output/state qualification. The distinct input-capture candidate is PD4/TIO1E.
