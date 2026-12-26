# EL19A f501 ROM cartography — R22 phase-limit state trace (V6)

Disposition: RECORD_ONLY / focused follow-up to V5, 2026-12-26. This trace resolves the producer of the dynamic ceiling byte used by the second indexed reader of the 0x154E0 and 0x15529 lookup tables. It records a three-byte RAM state record at FFFF9F15–FFFF9F17 and confirms its phase-specific limits. It does not change the ROM or calibration interpretation.

Target: VERSA f501.bin, 1,048,576 bytes, FID 8CMCKRN5, SH7058 / SH705822N.
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.
ROM MD5: 46991697c502052752a2cabcb84c9e27.
Pinned listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst.
Listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## 1. Result — the ceiling is explicitly phase-set, not an unknown runtime maximum

The three consecutive bytes at FFFF9F15–FFFF9F17 form a small sequence-control record used by the shared table readers. The traced fields are:

- FFFF9F15: current/base index byte. It is initialized to zero and subsequently read as the starting index contribution.
- FFFF9F16: inclusive maximum accepted table index for the guarded reader.
- FFFF9F17: phase selector; zero selects the 0x154E0 table, one selects the 0x15529 table in the shared-reader path.

Two target code paths initialize the record with literal values:

Phase A initialization at 0x9966C–0x99682:
- Load base FFFF9F15.
- Store 0x48 to byte +1, i.e. FFFF9F16.
- Store zero to byte +2, i.e. FFFF9F17.
- Store zero to byte +0, i.e. FFFF9F15.

Phase B initialization/transition at 0x99B76–0x99B8A:
- Reload base FFFF9F15.
- Store 0x62 to byte +1, i.e. FFFF9F16.
- Store one to byte +2, i.e. FFFF9F17.
- Reset byte +0 to zero.

This resolves the two values that the V5 trace had left as a dynamic but unknown ceiling: phase A is explicitly capped at 0x48; phase B is explicitly capped at 0x62.

## 2. Guarded shared-reader proof

The reader around 0x99A9C–0x99B0C computes an effective table index from the current/base byte at FFFF9F15 plus a derived offset. It then:
- Reads FFFF9F16 at 0x99AB6.
- Compares the computed index against that maximum at 0x99AC6.
- Branches away from the table access if the computed index is greater than the maximum.
- Reads FFFF9F17 at 0x99ACE to choose which table base.
- Selects 0x154E0 when the phase selector is zero and 0x15529 when it is nonzero.
- Passes the selected byte through the SCI helper route.

This means the dynamic ceiling is now fully explained for this guarded reader: its accepted index windows match the V5 73-byte and 99-byte phase windows.

A second loop around 0x99B62 compares its derived progress byte against FFFF9F16. When the first phase reaches its cap, the transition path installs the second-phase tuple (cursor zero, maximum 0x62, selector one). The phase selector and maximum are therefore changed together by target code, not inferred from similar-looking table contents.

## 3. Relationship to the FFFF3514.bit6 reader

The separate reader around 0x99D50 uses FFFF3514.bit6 and FFFF2900 directly:
- Bit 6 clear selects table A and compares the index with 0x48.
- On exhaustion, it resets FFFF2900 and sets bit 6.
- Bit 6 set selects table B and compares the index with 0x62.

The FFFF9F15–FFFF9F17 sequence record and the FFFF3514/FFFF2900 state path use the same two limits and the same table bases. They are separate RAM state representations in the listing. This report does not assert that their state bytes are aliases, that they are updated atomically, or that every branch in one state machine is driven by the other.

## 4. Global extent boundary retained

The table bases have a compact packed layout:
- Table A guarded span: [0x154E0, 0x15529), 73 bytes.
- Table B guarded span: [0x15529, 0x1558C), 99 bytes.

The guarded readers and their literal phase limits support these two windows strongly. However, the pinned listing also contains nearby table reads through the same bases in an earlier branch around 0x999CA–0x999FC. Those direct indexed reads do not show the same local FFFF9F16 compare in the immediate sequence. Their upstream value bounds were not reconstructed in this pass.

Therefore:
- Keep the 73- and 99-byte spans as confirmed phase windows.
- Do not yet call them the complete global extent of every possible table access.
- Do not split [0x1558C,0x155C4) into a new logical object; it remains residual/unknown pending the separate reader's upstream index proof.
- Do not label the byte tables with a physical device, calibration function or standardized serial protocol meaning.

## 5. Cartography and confidence

- The FFFF9F15–FFFF9F17 control-record role is HIGH for observed field accesses and literal stores; MEDIUM for the concise field-role naming.
- Phase-specific maxima 0x48/0x62 and selector values 0/1 are HIGH confidence.
- The guarded-reader checks and table choice are HIGH confidence.
- The separate FFFF3514.bit6/FFFF2900 state path remains independently target-proven.
- External SCI2 protocol, connected device and physical application remain LOW / UNASSIGNED.
- R22 remains MIXED_STRUCTURED_DATA / DATA over unchanged physical interval [0x154E0,0x16678). R20/R21/R22 physical boundaries and all functional-zone boundaries are unchanged.

## 6. Evidence and stop boundary

Primary pinned-listing windows:
- 0x9965E–0x99690 — phase-A state initialization.
- 0x99990–0x99A12 — first related table-reader branch.
- 0x99A9C–0x99B0C — guarded computed-index reader and table selection.
- 0x99B62–0x99B8A — progress check and phase-B state initialization.
- 0x99D50–0x99DB0 — independent FFFF3514.bit6 / FFFF2900 phase reader.
- 0x99B48/0x99B4C and 0x99E1C/0x99E20 — literal table-base pools.

Prior evidence reused:
- EVIDENCE/EL19A_ROM_CARTOGRAPHY_V5_R22_SCI2_SEQUENCE_TRACE_2026-12-26.md — helper and SCI2 transaction trace plus 73/99 guarded windows.
- EVIDENCE/EL19A_ROM_CARTOGRAPHY_V4_R20_R22_2026-12-26.md — initial R22 reader context.
- CONTROL/ARCHIVE/2026-12-13/WO65422.md — FFFF2900 base proof and first consequences.

Stop boundary:
- Resolved literal producers for the FFFF9F16 ceiling and FFFF9F17 selector in both phases.
- Verified the guarded computed-index compare and corresponding table selection.
- Retained the earlier 0x999CA–0x999FC direct-index branch as an upstream-bound gap.
- No complete global extent claim and no physical/protocol semantic promotion.

Disposition: RECORD_ONLY. No ROM, listing, A2L, XML/XDF, calibration scaling, workbook, scanner/tool source or work-order lifecycle changed.
