# EL19A f501 ROM cartography — R22 direct-index limit trace (V7)

Disposition: RECORD_ONLY / focused continuation of V5–V6, 2026-12-26. This pass traces the previously open direct table-reader branch at 0x999CA–0x999FC, resolves its counter address and index arithmetic, reconstructs its normal phase progression, and identifies why a global table-end exclusion is still not justified.

Target: VERSA f501.bin, 1,048,576 bytes, FID 8CMCKRN5, SH7058 / SH705822N.
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.
ROM MD5: 46991697c502052752a2cabcb84c9e27.
Pinned listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst.
Listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## 1. Critical base correction — counter is FFFF3851

The reader is inside sub_9908A. At 0x9909C it explicitly loads r12 from off_99258 = FFFF34C1. No later write to r12 occurs in this routine before the relevant accesses. Therefore word_99A3A / word_99B24 / word_99C54, all containing offset 0x0390, address:

- EA = FFFF34C1 + 0x0390 = FFFF3851.

Do not call this FFFF2150+0x390. The FFFF2150 base is used separately elsewhere in the application.

The byte at FFFF3851 is referred to below as counter C. The fixed-base h'390 occurrences elsewhere in the listing resolve to other bases (including FFFFA378 and FFFF1054); no additional fixed FFFF34C1+0x390 writer was found in the checked literal pool. Some h'390 forms use dynamic pointer/GBR bases; those are not asserted globally unrelated without their own base proof.

## 2. Direct table-reader arithmetic

The reader loads U8[FFFF3851] at 0x99994 and compares it with 4:
- If C < 4, it branches to 0x99A3E and advances the counter by two before returning through the surrounding state path.
- If C >= 4, the reader selects one of two index origins based on U8[FFFF34C1+0xB18].

The direct index is formed as follows:

- If U8[FFFF34C1+0xB18] == 2: idx = U8[FFFF9F15] + ((C - 2) arithmetic-shift-right 1).
- Otherwise: idx = U8[FFFF9F15] + ((C - 4) arithmetic-shift-right 1).

The code then selects table A or B using U8[FFFF9F17]:
- Selector 0: base 0x154E0; direct byte read at 0x999CE or 0x999F6.
- Selector nonzero (the established phase-B value is 1): base 0x15529; direct byte read at 0x999D8 or 0x999FC.

The loaded byte is passed to sub_5D2AC at 0x99A00. This is a distinct helper path from the sub_5CD8C / SCI2 transaction path traced in V5; do not collapse the two helper calls into one.

## 3. Counter lifecycle and normal phase progression

The direct reader's counter writes in this routine are:
- 0x99A58: store the +2 progress value on the initial C<4 branch.
- 0x99A9A: conditionally store C+2 in the later progress path.
- 0x99B8C: reset C to zero when the phase-A completion path installs phase B.
- 0x99BC6: reset C to zero on the phase-B completion/cleanup path.

The +2 updates saturate to 0xFF if the arithmetic result exceeds 0xFF. The counter is not explicitly initialized to zero at sub_9908A entry.

After the direct read and subsequent state work, the routine compares the already-computed direct index r13 against U8[FFFF9F16] at 0x99B62–0x99B6C. If r13 is below the maximum, the routine returns through the non-completion path. If r13 is at or above the maximum:
- Selector 0 installs phase B: maximum 0x62 at FFFF9F16, selector 1 at FFFF9F17, base index 0 at FFFF9F15, and counter C=0.
- Selector 1 takes the completion/cleanup path and resets C=0 while clearing the associated sequence state.

For a valid starting tuple (base index 0, counter C=0, consistent selector and maximum) and with no external write to the sequence state, the local progression is bounded:
- Phase A, max 0x48: the alternate formulas advance through direct indices 0..0x48 or 1..0x48; the direct index equal to 0x48 triggers phase transition and C reset.
- Phase B, max 0x62: the alternate formulas advance through direct indices 0..0x62 or 1..0x62; the direct index equal to 0x62 triggers completion and C reset.

This is a conditional normal-state-machine invariant, not proof that arbitrary entry-state bytes are safe.

## 4. Important ordering — this is not a pre-read bounds check

The direct byte fetch at 0x999CE / 0x999D8 / 0x999F6 / 0x999FC happens before the later maximum comparison at 0x99B62.

The additional computed-index guard around 0x99AB0–0x99AC8 is also later than the first direct fetch. It protects the subsequent shared sub_5CD8C lookup at 0x99AF4 / 0x99B06 by refusing that second lookup when the candidate index exceeds FFFF9F16. It is not a pre-read bounds check for the direct sub_5D2AC path.

Consequently, if C enters this routine stale or externally modified, a direct lookup can occur before the code detects that the computed index has reached/exceeded the configured maximum.

Illustrative target arithmetic with FFFF9F15=0, selector 1 and C=0xFF:
- B18==2: idx = (0xFF-2)>>1 = 126; address = 0x15529+126 = 0x155A7.
- B18!=2: idx = (0xFF-4)>>1 = 125; address = 0x15529+125 = 0x155A6.

Both are beyond the 99-byte phase-B window [0x15529,0x1558C), inside the residual [0x1558C,0x155C4). This proves the static address calculation can reach at least 27 bytes into the residual if the counter is stale/invalid. It does not prove a normal execution does so.

For phase A with C=0xFF and base index zero, the same invalid-state arithmetic reaches 0x1555D/0x1555E, beyond the 73-byte A window and into the neighboring B window.

## 5. Entry-state and external-writer boundary

sub_9908A does not initialize FFFF3851 on entry. The phase setup in sub_99612 initializes the FFFF9F15–FFFF9F17 tuple, but does not provide a local proof that FFFF3851 was also zeroed before the first direct read. The phase completion paths later reset C, so a completed cycle establishes a clean next-cycle cursor.

Two already-established generic RAM paths are relevant but do not prove the normal first-entry value:
- The command-0x34 destination-controlled copy path statically permits a caller-supplied destination and payload to write RAM without a destination-range check. It could target FFFF3851; no packet targeting that byte was observed.
- The conditional command-0x80/0x08 broad zero-fill loop spans FFFF1000 up to FFFF3B86, so its range includes FFFF3851. It clears this byte only when its documented state gate is satisfied; this is not proof that the sequence always enters through that reset path.

Evidence source for these generic mutators: EVIDENCE/EL19A_FFFF13D5_SERIAL_INGRESS_COPY_AND_ZERO_FILL_PROVENANCE_2026-12-25.md. That work proves static capabilities and explicitly leaves runtime command execution unobserved.

## 6. Table extent disposition

Confirmed guarded phase windows remain:
- A: [0x154E0, 0x15529), 73 bytes, phase maximum 0x48.
- B: [0x15529, 0x1558C), 99 bytes, phase maximum 0x62.

The direct reader's local normal-state progression is consistent with those windows if the counter begins at zero and the sequence record remains valid. However:
- The direct fetch occurs before the maximum comparison.
- Counter C is not initialized at sub_9908A entry.
- A generic destination-controlled copy can statically write C, while the optional broad zero-fill can clear it.
- No runtime trace proves the actual first-entry C value or excludes an external state modification.

Therefore the two spans remain confirmed normal-phase windows, not proven complete global array extents. The residual [0x1558C, 0x155C4) must remain in the cartography; at least [0x1558C, 0x155A8) is addressable by the invalid-C example above. Do not promote the tail to a separate object or assign its bytes a meaning without a direct reader/schema trace.

## 7. Region and overlay disposition

- R22 remains MIXED_STRUCTURED_DATA / DATA over [0x154E0, 0x16678); no physical boundary changes.
- L26 and L27 continue to represent the 73-byte and 99-byte guarded phase windows, with this direct-reader normal-state invariant and invalid-entry caveat added.
- R21 curves L24 and L25 remain separate.
- No calibration, DTC SupMask, physical sensor/actuator, external serial peer or standardized protocol label is introduced.
- Functional-zone boundaries remain unchanged.

## 8. Evidence and stop boundary

Primary pinned-listing windows:
- 0x9908A–0x9909C — sub_9908A entry and r12=FFFF34C1 base proof.
- 0x99990–0x99A00 — counter threshold, index formulas, table selection and direct reads.
- 0x99A3E–0x99A9A — counter +2 updates.
- 0x99AAE–0x99B12 — later guarded shared lookup and sub_5CD8C call.
- 0x99B62–0x99BC6 — phase maximum comparison, phase transition and counter reset.
- 0x9966C–0x99682 — phase-A tuple initialization.
- 0x99B76–0x99B8C — phase-B tuple initialization and counter reset.

Prior evidence reused:
- EVIDENCE/EL19A_ROM_CARTOGRAPHY_V5_R22_SCI2_SEQUENCE_TRACE_2026-12-26.md.
- EVIDENCE/EL19A_ROM_CARTOGRAPHY_V6_R22_PHASE_LIMIT_STATE_TRACE_2026-12-26.md.
- EVIDENCE/EL19A_FFFF13D5_SERIAL_INGRESS_COPY_AND_ZERO_FILL_PROVENANCE_2026-12-25.md.
- CONTROL/ARCHIVE/2026-12-13/WO65422.md.

Stop boundary:
- Resolved the direct reader's counter effective address and arithmetic.
- Reconstructed the local two-phase normal-state progression and its max-triggered reset.
- Established that the max guard follows, rather than precedes, the direct fetch.
- Identified a static invalid-entry path capable of reading beyond 0x1558C; actual runtime occurrence is not established.
- Kept the 56-byte residual interval unresolved as an object.

Disposition: RECORD_ONLY. No ROM, LST, A2L, XML/XDF, calibration scaling, workbook, scanner/tool source or work-order lifecycle changed.
