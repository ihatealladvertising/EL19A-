# WO90375 — Port H GPIO input-bank assessment V1

**Date:** 2027-01-01  
**Disposition:** RECORD_ONLY. A real, polled GPIO input bank is now identified in the target; its physical relationship to ECM terminal 65 remains unknown, and the sampled values are not used as a cam-phase timing measurement in this callback.

## Target identity

- ROM: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.
- ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Pinned Stage-16 annotated listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. PHDR register configuration

The SH7058 PHDR is at `FFFFF72C`; PHIOR is at `FFFFF728`; PHCR is at `FFFFF72A`.

Two initialization sequences establish the same Port H setup:

- In `sub_258C`, register base `r4 = FFFFF720`. At PC `0x25FE`, it writes zero to `@(0x0C,r4)` = `PHDR`; at `0x2600–0x2602`, it writes `0x8E00` to `@(0x08,r4)` = `PHIOR`; at `0x2604–0x2606`, it writes zero to `@(0x0A,r4)` = `PHCR`.
- `sub_258A4` repeats the corresponding setup at PCs `0x25922–0x2592A`: PHDR=0, PHIOR=0x8E00, PHCR=0.

Per the Renesas SH7058 hardware manual, a PHIOR bit set to 1 makes the corresponding Port H pin an output; a bit cleared to 0 makes it an input when the pin functions as general I/O. PHCR selects the multiplexed Port H function in operating modes where that setting is valid. PHDR reads return the actual pin state for pins configured as general inputs.

Thus the target's `PHIOR=0x8E00` sets output direction only for bits 15, 11, 10 and 9. All remaining bits are input-direction bits. The bits actually sampled by the callback below—0, 1, 2, 4, 5, 7, 12, 13 and 14—are all configured as inputs. PHCR is initialized to zero. No Port H timer/capture mux is configured by these setup writes.

## 2. Actual PHDR sampling routine and call context

The instruction at PC `0x34840` is inside `loc_34820`. This is a scheduler callback-table entry at ROM pointer `0x21794` in `off_21760`; the adjacent entry at `0x21798` is `loc_34D3C`.

A previous MMIO census attributed PC `0x34840` to `sub_346E0`. That is a function-ownership error: `sub_346E0` ends at `0x346F6` and is only a short timer-value conversion helper. PC `0x34840` belongs to the separately scheduled `loc_34820` callback.

At entry, `loc_34820` loads the address `FFFFF728` (PHIOR) and reads `@(4,r6)` = `FFFFF72C` (PHDR) at `0x34840`. It then re-reads PHDR at several points, tests individual bits, and converts them to state flags:

| PHDR input bit | Boolean state updated by the callback |
|---:|---|
| 0 | `FFFF9A09.bit1` |
| 1 | `FFFF8602.bit7` |
| 2 or 4 | `FFFF35BB.bit2`; ROM selector `byte_8F69.bit1` chooses which pin is used |
| 5 | `FFFF9A06.bit0` |
| 7 | `FFFF9A0B.bit0` |
| 12 | `FFFF861E.bit1` |
| 13 | `FFFF861E.bit2` |
| 14 | `FFFF861E.bit0` |

The routine also combines these and other existing mode/status fields into a composite byte stored at `FFFF1860+0x89` (PC `0x34A1C`). The port samples are used as discrete boolean states. The reviewed path does not capture edge timestamps, count transitions, compute pulse periods, or convert a sampled value into cam angle/phase.

This is a real receive-side GPIO read path that the earlier fixed-address-only audit missed. It is not, however, proof that one of these Port H pins is connected to ECM terminal 65, and it is not a cam-phase measurement path in the demonstrated software use.

## 3. Port B read is not a competing sensor candidate

The separate dynamic `PBDR_W` read at PC `0x3B782` belongs to a read-modify-write sequence in `sub_3B2B0`. Startup configures `PBIOR=0xFFFF` in `sub_258A4` (PC `0x258D4`) and initializes the PBDR output latch at PC `0x258CE`. The read is used to preserve/update the output latch; it is not consumed as an external input bit. The unused ROM pointer to `PBDR_W` at `0x15498` still has no established dataflow to the PHASE function.

## 4. PHASE / POS interpretation

The active ICI0A capture remains the target's demonstrated timer-capture path feeding interval/engine-speed state. The P0340-associated `FFFF98CE` operand has separately been traced to a copied/filtered timer-derived value from `FFFF85D0`, not a cam-angle measurement. The Port H callback adds a plausible physical input bank to the search, but its software consumer is a set of static input-state flags rather than a measured-cam phase or edge-timing path.

Accordingly:

1. **Established:** the target periodically samples multiple Port H GPIO inputs.
2. **Established:** the callback consumes those pins as boolean state/mode flags.
3. **Not established:** which Port H bit, if any, is electrically connected to external ECM connector terminal 65.
4. **Not established:** a PHASE pulse capture, edge counter, phase-period measurement, or measured-cam-angle RAM value on this path.
5. **Not excluded:** a distinct PHASE receive route elsewhere in the MCU, or a Port H input participating in a separate diagnostic-only presence check not found in this callback.
6. **Still open:** the PB5/TO7B output to ECU board driver to external terminal 73/IVT solenoid physical join.

## 5. Next discriminator

A part-number-matched F501 board image/schematic or a continuity trace from ECM connector terminal 65 to the SH7058 package is now the decisive discriminator. If terminal 65 lands on Port H, identify the exact PHx net and determine whether the discrete flag observed here responds to the Hall sensor. That would establish a polled level/diagnostic role only; a cam-phase feedback role would still require a separate edge-timing or angle computation path. Do not infer a terminal-65-to-Port-H assignment from register configuration alone.

## 6. Source references

- Pinned target listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, PCs `0x25FE–0x2606`, `0x258C–0x2592A`, `0x34820–0x34A1C`, `0x21794`, and `0x3B782`.
- [Renesas SH-2E SH7058 Hardware Manual, Rev. 3.00, 2004.09](https://www.renesas.com/en/document/mah/sh-2e-sh7058-f-ztat-tm-hardware-manual) — §§21.3.16 (PHIOR), 21.3.17 (PHCR), 22.9 (Port H/PHDR); especially printed pages 778–779 and 821–822. It specifies PHIOR direction semantics and that PHDR reads return pin state for pins configured as general inputs.
- `EVIDENCE/EL19A_WO90375_MR18DE_PHASE_AND_IVT_TERMINAL_RECONCILIATION_V1_2027-01-01.md` — external PHASE/POS connector context and previous bounded receive-path audit.
- `EVIDENCE/EL19A_WO90375_FFFF98CE_SOURCE_BACKTRACE_V1_2027-01-01.md` — source resolution for the P0340-associated operand.

No ROM, calibration values, XML/XDF/A2L, ECU state, PCB, harness or hardware changed.

RECORD_ONLY.