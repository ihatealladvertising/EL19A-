# WO90375 — Port C / Port D GPIO input-candidate reconciliation V1

**Date:** 2027-01-01  
**Disposition:** RECORD_ONLY. This closes the narrow audit of the identified Port C/Port D GPIO reads. It does not map any pin to ECM terminal 65 and does not identify a cam-phase measurement path.

## Target identity

- ROM: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.
- ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Pinned Stage-16 annotated listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Important register classification correction

- `PDIOR_W` is the Port D I/O-direction register at `FFFFF740`.
- `PDDR_W` is the Port D data register at `FFFFF746), not the direction register.
- The constant `0x8000` noted during the initial quick pass is written to the Port B input-register location `FFFFF736` (PBIR), **not** Port D's PDIOR.
- The controlling Port D setup in `sub_258C` writes `PDIOR=0x30EF` at PC `0x25D0`, and initializes `PDDR=0x0F00` at PC `0x25CC`. It writes zero to `PDCRH/PDCRL` at PCs `0x25D4/0x25D6`.
- The second initializer `sub_258A4` writes `PDDR=0x0F02` (PC `0x258EC`), `PDIOR=0x30EF` (PC `0x258F0`), `PDCRH=0x0055` (PC `0x258F4`) and `PDCRL=0x0104` (PC `0x258FA`). This is materially different from the first `sub_258C` setup: PDCRL bit 8 sets PD4MD=1, selecting TIO1E rather than GPIO. PDIOR bit 4 remains clear, so PD4 is an input. See the 2027-01-02 PHASE receive-path cross-check.
- The first `sub_258C` initializer temporarily leaves PDCRH/PDCRL at zero. The later active `sub_258A4` initializer sets `PDCRH=0x0055`, selecting PD8/PULS0, PD9/PULS1, PD10/PULS2 and PD11/PULS3 as APC alternate-function outputs, and sets `PDCRL=0x0104`, selecting PD4/TIO1E (and PD1/TIO1B). Therefore PD8–PD11 are not four GPIO sensor inputs in the established active mux. PDDR at `FFFFF746` is the data register; it is not the direction register.

This corrects wording in older notes that called `PDDR` a direction register. Keep the register names and roles distinct.

## 2. Port D input-level readers

The target performs four relevant PDDR reads in the bounded code census:

| PC | Context | What the read does |
|---|---|---|
| `0x264AE` | Timer/scheduler state path | Tests `PDDR & (U8[FFFF1054+0xEA] << 8)` in the APC/Port-D context; with the later active PULS mux this is not a proven GPIO sensor-level test. |
| `0x2757C` | ATU12/selector-update path | Tests `PDDR & 0x0F00` against `0x0F00`; this reads the upper Port-D data/output state while PD8–PD11 are muxed to PULS0–PULS3, not four external GPIO sensor levels. |
| `0x27628` | Same surrounding event path | Reads the Port D data word as part of the follow-on selected-channel state logic. |
| `0x27802` | `sub_27720`, normal spark-advance service | Tests the selected input bit using the mask `U8[FFFF1054+0xEA] << 8`; the qualified branch permits the `FFFF1154 → FFFF133A` selector mirror refresh, subject to additional `FFFF1B94 >= 0x28` and `FFFF1E64.bit0` gates. |

The routine `sub_27720` is called from `sub_470CC` at PC `0x47180` on the normal advance/spark scheduling path. The PDDR condition is an APC pulse-output/state qualification in the Timer11/APC scheduling logic. It is not an independent sensor edge capture: the reviewed instructions do not timestamp an external PD8–PD11 GPIO transition or derive cam position/phase from those pins.

The selector-derived mask is confined by the existing APC/PULS path to the PD8–PD11 output positions. Firmware and the SH7058 mux manual identify them as PULS0–PULS3 outputs. Their downstream board/driver load and physical function remain unresolved; do not assign them as a cam sensor.

## 3. Port C bit 1 is another discrete input, used in SCI1 control

The main initialization at `sub_258C` writes:

- `PCIOR=0x0015` at PC `0x25C2`.
- `PCCR=0x0005` at PC `0x25C6`.

Thus Port C bit 1 is configured as an input in the general GPIO configuration. The data word is `PCDR` at `FFFFF73E`.

Three independent readers test bit 1:

- `sub_4698`, PC `0x46B6`: after SCI1 status checks, reads `PCDR`, tests bit 1, and conditionally sets `FFFF7224.bit6`.
- `sub_4894`, PC `0x48A6`: tests the same bit during SCI1 configuration/recovery.
- `sub_4894`, PC `0x48F4`: repeats the test on another state branch.

The Path-B SCI1 receive/error logic also reads the same PCDR bit at `0x2B8A8`, with related later state checks. These uses make PC1 a genuine discrete control/handshake-level input candidate. The software uses its level as a gate in serial/recovery control; this is not a cam-edge or cam-phase timing path. The physical pin function and connector route are not assigned.

## 4. Cross-check of other port-data reads in the current MMIO census

- **Port A:** `PAIOR=0x7E7E` leaves PA0 and PA7 as input-direction bits. PA0 is the established ICI0A capture candidate; it feeds the timer interval/engine-speed path, not a proven PHASE input. The `PADR` reads found in `sub_3B2B0` are read-modify-write configuration operations, not a separate sampled-state consumer. PA7's physical/software role remains unresolved.
- **Port B:** `PBIOR=0xFFFF`; the `PBDR` accesses in `sub_3B2B0` are latch read-modify-write operations. They do not provide a sensor sample.
- **Port H:** the scheduled `loc_34820` callback genuinely samples PHDR input bits and converts them to boolean state/mode flags, as detailed in [the Port H assessment](EL19A_WO90375_PHDR_PORT_H_INPUT_BANK_ASSESSMENT_V1_2027-01-01.md). It does not measure phase.
- **Port L:** `PLIOR=0x37EF`; the bit-7 read at PC `0x3495A` is on a bit configured as output. It is not an external sensor sample in that setup.
- **Port F:** the identified PFDR accesses are output/read-modify-write or diagnostic toggle checks, not a demonstrated cam signal input.
- **Ports E/G/K:** the reviewed data-word accesses in `sub_3B2B0` are read-modify-write register setup sequences; no separate value-to-RAM sensor consumer was established in this bounded census.

This is a classification of the known data-register read sites, not a proof that no computed, DMA, alternate-peripheral, or unindexed input path exists.

## 5. VVT / PHASE conclusion

The target has multiple genuine discrete GPIO input candidates:

1. Port H bits sampled by `loc_34820` and reduced to switch/mode flags.
2. Port C bit 1 used as a serial/control gate.
3. Port D bits 8–11 selected as PULS0–PULS3 APC alternate outputs; their PDDR references are output/state qualification, not independent sensor inputs.
4. PA0 connected to the ICI0A capture path, a timer-edge interval/engine-speed candidate.

The Port H/Port C GPIO readers traced here remain discrete-level consumers and are not cam-edge timing paths. PD8–PD11 are not additional input candidates: the later active `sub_258A4` mux sets `PDCRH=0x0055` for PULS0–PULS3 outputs. The separate PD4/TIO1E input-capture path is established by `PDCRL=0x0104`, `TIOR1C=0x06`, `TIER1A=0x0010`, and GR1E reads in IMI1E; see the 2027-01-02 PHASE receive-path report.

The external ECM terminal-65-to-PD4/SH7058 board net remains unproven, as does any raw-count-to-angle conversion. The P0340-associated `FFFF98CE` remains a copied/filtered timer-derived qualifier, not a measured cam angle. See `EL19A_MR18DE_PHASE_RECEIVE_PATH_CROSSCHECK_V1_2027-01-02.md` for the superseding receiver-path result.

The separate PB5/TO7B → board driver → ECM terminal 73/IVT solenoid join also remains open.

## 6. Source pins

- Pinned listing: PCs `0x0258C–0x02634` (port startup); `0x264AE`; `0x2757C`; `0x27628`; `0x27802`; `0x46B6`; `0x48A6`; `0x48F4`; `0x34820–0x34A1C`; `0x3B76E–0x3B8FE`.
- `EVIDENCE/EL19A_APC_PULS_SELECTOR_TIMER11_SEQUENCE_TRACE_2026-12-23.md` — selector, PDDR pin-state gate, Timer11B/Timer5 pulse schedule.
- `CONTROL/WO65106.md` — prior Timer11/APC/Port D context; any phrase calling `PDDR` a direction register is superseded by §1 above.
- `EVIDENCE/EL19A_BFR7B_SELECTOR_AND_UPSTREAM_DATAFLOW_2026-12-31.md` — Port C bit 1 read sites and bounded writer findings.
- `EVIDENCE/EL19A_WO90375_PHDR_PORT_H_INPUT_BANK_ASSESSMENT_V1_2027-01-01.md` — Port H input bank.
- `EVIDENCE/EL19A_WO90375_FFFF98CE_SOURCE_BACKTRACE_V1_2027-01-01.md` — P0340 operand source correction.
- [Renesas SH7058 hardware manual](https://www.renesas.com/en/document/mah/sh-2e-sh7058-f-ztat-tm-hardware-manual) — port direction/data register semantics.

No ROM, calibration values, XML/XDF/A2L, ECU state, PCB, harness or hardware changed.

RECORD_ONLY.

## 2027-01-02 supersession note

The Port C/Port H GPIO consumer classifications remain valid. Both earlier statements treating PD8–PD11 as GPIO inputs are superseded: active `sub_258A4` sets `PDCRH=0x0055` for PULS0–PULS3 outputs and `PDCRL=0x0104` for PD4/TIO1E (plus PD1/TIO1B). The PDDR reads are APC output/state qualification. The separate channel-1E input-capture path is described in the 2027-01-02 PHASE receive-path report; ECM terminal 65 to PD4 PCB net remains open.


## 2027-01-02 PD8–PD11 mux correction

The `PDCRH=0x0055` write at PC `0x258F4` selects PD8/PULS0, PD9/PULS1, PD10/PULS2 and PD11/PULS3 as APC alternate-function outputs. The old GPIO-input reading of the PDDR tests is withdrawn; they are part of APC pulse-output/state qualification. The distinct PHASE capture candidate is PD4/TIO1E, not PD8–PD11.
