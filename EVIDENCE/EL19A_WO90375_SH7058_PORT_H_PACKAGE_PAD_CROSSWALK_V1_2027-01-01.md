# WO90375 — SH7058 Port H package lead / ball crosswalk V1

**Date:** 2027-01-01  
**Disposition:** RECORD_ONLY. This is a conditional physical-inspection aid from the Renesas device manual. The fitted package on the F501 ECU is not identified, and no ECM-terminal-to-MCU-pad connection is established.

## Target and source identity

- Target firmware: `VERSA f501.bin`, FID `8CMCKRN5`, processor label SH7058 / SH705822N.
- ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Pinned Stage-16 LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- Package pin source: Renesas *SH-2E SH7058 F-ZTAT Hardware Manual*, Rev. 3.00, §1.3, Tables 1.2 and 1.3, printed pp. 10 and 18–19.

## 1. Port H pins sampled by the target callback

The existing target trace establishes that `loc_34820` samples PHDR and uses the following Port H inputs as discrete state flags. The callback does not capture pulse edges or calculate cam phase. The package columns below are only a mapping from logical PHx signal to a package contact, **conditional on the fitted SH7058 being in that package**.

| Logical signal | Target use in `loc_34820` | FP-256H lead | BP-272 ball |
|---|---|---:|---|
| PH0 | `FFFF9A09.bit1` (inverted) | 63 | D15 |
| PH1 | `FFFF8602.bit7` (direct) | 64 | B18 |
| PH2 | One candidate for `FFFF35BB.bit2`; selected by ROM `0x8F69.bit1` | 65 | A19 |
| PH4 | Alternate candidate for `FFFF35BB.bit2`; selected by ROM `0x8F69.bit1` | 67 | B19 |
| PH5 | `FFFF9A06.bit0` (inverted) | 68 | B20 |
| PH7 | `FFFF9A0B.bit0` (inverted) | 71 | C19 |
| PH12 | `FFFF861E.bit1` (inverted) | 79 | D19 |
| PH13 | `FFFF861E.bit2` (inverted) | 80 | C20 |
| PH14 | `FFFF861E.bit0` (inverted) | 81 | E19 |

Other Port H pins are not used by this sampled-bit set. This is a package-pad lookup only; it does not identify which board trace or connector terminal reaches any listed contact.

## 2. Important numeric coincidence — external ECM terminal 65 is not MCU lead 65

The service-information candidate for the MR18DE PHASE sensor is **external ECM connector terminal 65**. In the Renesas FP-256H package table, **MCU package lead 65 is PH2**. These are unrelated numbering systems.

Do not infer that the PHASE wire reaches PH2 merely because both numbers are 65. No PCB trace, connector-to-package continuity, schematic net, or pin-mux-to-terminal proof currently joins external terminal 65 to FP-256H lead 65 (or to BP-272 ball A19).

## 3. Inspection procedure once the fitted package is identified

1. Identify the actual ECM from its label and record the full Nissan `23710-...` part number plus the board revision/PCB marking. The ROM FID and ROM code do not uniquely select the board revision.
2. Identify whether the MCU package is FP-256H or BP-272 from package markings and board layout. Do not choose the package from the software identifier alone.
3. Use the appropriate contact column above to locate the callback's Port H input pins on the physical package.
4. With the ECU unpowered and disconnected, establish continuity from external ECM connector terminal 65 to the MCU package contact or its intervening conditioning components. Record each board net and component in the chain.
5. Only after the physical net is proven, revisit that precise PHx input's mux, callback and all consumers. A PHx level flag would establish only a discrete presence/state role. A cam-phase measurement claim would still require an edge-timing, interval, or angle-computation dataflow.

Terminal 73 → PCB driver → PB5/TO7B is a separate output-side join and must be traced independently.

## 4. Existing software disposition

- The active ICI0A / PA0 channel-0 capture path remains a POS/crank-reference candidate; it is not proven to be terminal 61. A separate channel-1E capture path at PD4/TIO1E is the firmware-side PHASE candidate; it is not yet physically joined to terminal 65.
- Port H inputs are periodically sampled as discrete state/mode flags; their first identified consumers are APP plausibility and diagnostic/status composition, not measured cam phase.
- Port C bit 1 is a serial/control gate.
- Port D bits 8–11 are muxed to PULS0–PULS3 APC alternate outputs by `PDCRH=0x0055`; their PDDR accesses are output/state qualification, not external discrete input samples. The separate PHASE capture candidate is PD4/TIO1E.
- P0340 operand `FFFF98CE` is a copied/filtered timer-derived qualification byte, not a cam-angle sample.
- No external terminal 65 → fitted SH7058 pin → cam-phase measurement path is established.

## 5. Source

Renesas official manual: [SH-2E SH7058 F-ZTAT Hardware Manual, Rev. 3.00](https://www.renesas.com/en/document/mah/sh-2e-sh7058-f-ztat-tm-hardware-manual?r=1054746), §1.3:
- Table 1.2 lists Port H logical signals and package pin numbers for FP-256H and BP-272 (printed p. 10).
- Table 1.3 lists the corresponding MCU-mode package pin assignments (printed pp. 18–19).

The manual defines package pin assignment only; it does not document the F501 PCB net assignment.

No ROM, calibration values, XML/XDF/A2L, ECU state, PCB, harness or hardware changed.

RECORD_ONLY.

## 2027-01-02 Port D mux correction

The active Port D PFC configuration selects PD8–PD11 as PULS0–PULS3 outputs. This supersedes any description of them as sensor input candidates. The PD4/TIO1E receive path is documented in the 2027-01-02 PHASE receive-path cross-check.


## 2027-01-02 capture-path count correction

The prior phrase “single established input-capture path” is superseded. The target has at least two configured capture routes in the reviewed firmware: PA0/TI0A/ICI0A (channel 0; POS/crank candidate) and PD4/TIO1E/GR1E/IMI1E (channel 1E; PHASE candidate). Neither external terminal-to-board net has been proven.
