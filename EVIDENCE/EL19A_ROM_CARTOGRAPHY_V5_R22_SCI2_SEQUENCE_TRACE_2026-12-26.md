# EL19A f501 ROM cartography — R22 SCI2 sequence lookup trace (V5)

Disposition: RECORD_ONLY / focused target-side follow-up, 2026-12-26. This resolves the previously unentered sub_5CD8C call path for the R22 lookup bases 0x154E0 and 0x15529. Physical region boundaries remain unchanged. No ROM bytes, listing, calibration definitions, XML/XDF, A2L, scanner or tool source changed.

Target: VERSA f501.bin, 1,048,576 bytes, FID 8CMCKRN5, SH7058 / SH705822N.
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.
ROM MD5: 46991697c502052752a2cabcb84c9e27.
Pinned listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst.
Listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## 1. Main result

The R22 lookup bases are byte-indexed translation tables feeding an SCI2 serial transaction through sub_5CD8C. They are not established calibration maps, DTC masks, direct actuator tables or physical sensor tables.

The caller around 0x99D50 implements a two-phase indexed sequence driven by FFFF3514.bit6 and the byte counter FFFF2900:

- When FFFF3514.bit6 is clear, U8[FFFF2900] is compared with 0x48. Values 0x00–0x48 index the byte table at 0x154E0. When the index becomes greater than 0x48, the routine resets FFFF2900 to zero, sets FFFF3514.bit6, and exits this pass.
- When FFFF3514.bit6 is set, U8[FFFF2900] is compared with 0x62. Values 0x00–0x62 index the byte table at 0x15529. Values above 0x62 exit the dispatch path.
- For an accepted index, the selected byte is loaded into r4 and passed to sub_5CD8C. The caller places I VECT1 in r5 in the jsr delay slot. After the helper returns, FFFF2900 is incremented and stored.

Thus the guarded path proves a 73-entry phase-A read window and a 99-entry phase-B read window. These bounds describe this caller's checked accesses, not necessarily the complete global extents of the underlying data objects.

## 2. Exact caller path

The state byte is read from FFFF3514 through the active GBR-relative base at 0x99D56. The 0x40 mask is retained in r13 at 0x99D5A–0x99D5C. FFFF2900 is read from FFFF2150+0x7B0 at 0x99D6E–0x99D70.

Phase A, bit 6 clear:
- 0x99D6C tests the masked state.
- 0x99D76–0x99D78 compare the counter with 0x48.
- If the counter is within range, 0x99D7C loads base 0x154E0, 0x99D7E moves the counter to the byte index, and the delay-slot instruction at 0x99D82 reads the selected byte into r4.
- If the counter exceeds 0x48, 0x99D84–0x99D88 write zero to FFFF2900. 0x99D8A–0x99D90 set bit 0x40 in FFFF3514 and exit.

Phase B, bit 6 set:
- The branch at 0x99D72 reaches 0x99D92.
- 0x99D92–0x99D94 compare the counter with 0x62.
- If the counter is within range, 0x99D98 loads base 0x15529, 0x99D9A moves the counter to the byte index, and 0x99D9C reads the selected byte into r4.
- A value above 0x62 branches to the routine exit at 0x99DEE without a table read.

Common send and counter path:
- 0x99D9E loads sub_5CD8C; 0x99DA0 zero-extends the selected table byte in r4; 0x99DA2 calls the helper.
- 0x99DA4 places I VECT1 in r5 in the call delay slot.
- 0x99DA6–0x99DB0 reload FFFF2900, add one and write the incremented byte back.

The two state paths therefore form a bounded sequential progression: 73 accepted phase-A indices, a counter reset and state-bit transition, then 99 accepted phase-B indices. No claim is made about what external device or configuration task this sequence services.

## 3. sub_5CD8C helper and SCI2 endpoint

The helper's entry and first effects are target-visible:
- 0x5CD9E–0x5CDA0 copy r4 into a stack byte local.
- 0x5CDA2–0x5CDA6 pass the r5 word through the sub_5D79E call delay slot into a stack word local.
- 0x5CDA8–0x5CDAC call sci_write_control_06_and_poll.
- sub_5D79E establishes the SCI2-related peripheral context, including GBR=FFFF2F00 and the SCI_SMR2_B base at FFFFF010.
- sci_write_control_06_and_poll uses SCI2 status at FFFFF014 and writes byte 0x06 to the transmit data register at FFFFF013.
- sub_5CD8C subsequently consumes the saved byte and word locals in its SCI status/transmit sequence, writes through the SCI2 transmit data register, then calls sci_write_control_04_and_poll at 0x5CF28 and sub_5D828 for cleanup/restoration.

The helper therefore establishes a real serial transmit path and the lookup result is a byte parameter to that path. The serial protocol's external framing meaning, peer identity, attached hardware and physical function remain unresolved. The symbol names for the control helpers are retained as listing labels, not interpreted as standardized protocol definitions.

## 4. Table geometry and parent data block

The pinned listing presents a compound data run beginning at 0x154D0 and ending at the next label 0x155C4, a 244-byte span. The first 16 bytes are the two previously separated R21 tail curves:
- 0x154D0–0x154D8: existing L24 curve.
- 0x154D8–0x154E0: existing L25 curve.

The two R22 reader windows begin immediately after those curves:
- 0x154E0–0x15529: 73 bytes addressable by the guarded phase-A caller. The visible payload is 0x08 through 0x4D followed by 0x6C, 0x6D and 0x6E.
- 0x15529–0x1558C: 99 bytes addressable by the guarded phase-B caller. The raw sequence begins with 00 00 00 01 00 02 00 03 00 04 and continues within the compound data run.

Do not classify 0x1558C–0x155C4 as a separate object yet. The earlier caller described below uses the same bases with a different dynamic index ceiling, so bytes beyond the phase-B guarded window may still be reachable through that caller.

## 5. Additional shared reader and remaining boundary

A second shared reader around 0x99A9C–0x99B0C uses the same table bases:
- The selected index is staged on the stack at 0x99AC0.
- The branch at 0x99AF0 selects the 0x154E0 or 0x15529 base.
- The table result is passed to sub_5CD8C at 0x99B0A–0x99B0C.
- This reader compares its derived index against a dynamic ceiling sourced from FFFF9F16. The producer and reachable value range of FFFF9F16 have not been closed.

Consequently, V5 promotes the two guarded read windows and the SCI2 transaction relationship, but does not claim complete global array extents beyond those windows. The residual 0x1558C–0x155C4 span remains unclassified as a separate logical object. The second reader's index ceiling is the next bounded trace if a complete table-end boundary is needed.

## 6. Cartography disposition

- R22 remains MIXED_STRUCTURED_DATA / DATA over the unchanged physical interval [0x154E0, 0x16678).
- L26 and L27 are refined as phase-A and phase-B SCI2 sequence lookup windows, respectively.
- The confidence is HIGH for the guarded index windows, state transition and SCI2 helper route; LOW / UNASSIGNED for external protocol semantics and physical peer/function.
- R21 curves L24 and L25 remain separate and unchanged.
- No new DTC SupMask, calibration object, sensor identity, actuator identity or engineering unit is introduced.
- No physical region or functional-zone boundary changes. The logical data run does not redefine R21/R22 parent regions.

## 7. Evidence sources and stop boundary

Primary source: the pinned V3 NEXT6.16 listing at 0x99D50–0x99E20, 0x99A9C–0x99B0C, 0x5CD8C–0x5CF42, 0x5D79E–0x5D828 and 0x5F116–0x5F1C2.

Prior evidence reused:
- EVIDENCE/EL19A_ROM_CARTOGRAPHY_V4_R20_R22_2026-12-26.md — initial R22 reader bases and region classification.
- CONTROL/ARCHIVE/2026-12-13/WO65422.md — FFFF2900 base proof, state gate and first-consequence stop.
- EVIDENCE/EL19A_MAIN_APP_FUNCTIONAL_ZONES_V1.md — broad Z17 classification and SCI/CAN context.

Stop boundary:
- Resolved the 0x99D50 state gate, two index thresholds, both byte reads, counter increment/reset and bit-6 transition.
- Entered sub_5CD8C and followed the helper to SCI2 setup, transmit-register use and cleanup.
- Located the second shared reader and retained its dynamic ceiling as unresolved.
- Did not identify the external serial peer, protocol schema, attached hardware or mechanical function.
- Did not close the complete global table extents beyond the guarded caller windows.

Disposition: RECORD_ONLY. No ROM, listing, A2L, XDF, XML, calibration scaling, workbook, scanner/tool source or work-order lifecycle changed.
