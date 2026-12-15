# EL19A — Gemini-led FFFF1990 capture, transform and selector-state trace (V1)

**Status:** OPEN EVIDENCE — bounded static trace; semantic and transfer-source boundaries remain.
**Target:** VERSA f501.bin · 1 MiB · SH705822N · FID 8CMCKRN5
**ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a
**Primary listing:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst (27,045,080 bytes; SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549).
**Execution posture:** RECORD_ONLY. No ROM, LST, calibration XML, A2L, or tuning edits.

## 1. Purpose and relation to Gemini's lead

This record follows the supplied Gemini investigation sequence: corrected SH7058 RAM cross-reference → FFFF85C4/FFFF85DA indexed lookup → FFFF1990 state → FFFF885C pointer banks → INT_DMAC2_DEI2 → sub_42838 conversion → INT_ATU02_ICI0A / sub_43B6C → sub_436F6 processing.

This is a static code/dataflow record. “Capture buffer”, “transform”, and “selector” describe observed structures and operations only. No sensor, cylinder, physical unit, or actuator identity is assigned.

## 2. Corrected global RAM cross-reference result (Gemini run log)

Gemini ran EVIDENCE/WO65803_ram_byte_bit_xref_generator.py against the pinned f501 ROM and the repository-shipped annotated listing. The transcript records:

| Metric | Result |
|---|---:|
| Generator | WO65803-RAMXREF-CORRECTED-1.0.0 |
| Rows | 22,308 |
| Non-byte displacement paths affected | 4,822 |
| Corrected EAs | 4,692 |
| Pages changed | 2,183 |
| Raw-opcode PC concordance | 306,688 / 306,688 |
| Below FFFF0000 | 0 |
| Unresolved invariants | 4,353 |
| Anchor checks | 12 / 12 |
| Historical parity against WO65118 | NOT RUN (None) |

The correction addresses the documented WO65118 defect: its parser multiplied an IDA LST displacement by access-width scale again, despite the LST displacement already being byte-scaled. WO65803 preserves historical row identity/address columns while adding corrected EA/span/opcode-validation fields.

**Interpretation limit:** the generator's internal PC concordance and anchor checks are useful validation, but historical parity was not run. The transcript's candidate sweep also found zero corrected direct-address hits in FFFF119C..FFFF11A4 and FFFF126C..FFFF127E; this is not proof that no computed-pointer or indirect writer exists. The generator output is retained as Gemini's logged run, not presented as a fresh rerun by this record.

## 3. ROM-selected indexed row lookup: sub_434C4

Existing CONTROL/WO64931.md records the bounded row-pointer derivation:

- sub_434C4 establishes GBR = FFFF85C4.
- UBYTE[FFFF85C4] is read as a row selector.
- UWORD[FFFF85DA] is read as the query.
- The ROM row pointer is computed from anchor 0x0DAD6 as 0x0DAD6 - 0x20 + 0x20 * UBYTE[FFFF85C4].
- Each selected row is 0x20 bytes: 16 big-endian UWORD entries.
- Selector 1 selects row 0x0DAD6; selector 0 selects row 0x0DAB6.
- Query conditioning includes a lower-bound path around UWORD[FFFF85DA] - 0x20, followed by helper-specific fixed-point scaling/interpolation.
- The result is stored as UWORD at FFFF1990 + 0x13E + 2*selector (base address FFFF1ACE).

**Do not promote bank 0.** EVIDENCE/STAGE2_RELEASE2_15TABLE_TRIAGE.md explicitly retains 0x0DAB6 as HOLD_STRUCTURAL_CONFLICT_BANK0. The anchor and 32-byte row stride are established; maximum selector, complete bank extent, and physical meaning are not.

FFFF85C4 is used in many unrelated functions. Its role here is only “row selector for this lookup”. FFFF85DA is only the UWORD query for this lookup.

## 4. Setup and buffer-bank selection: sub_43964

At 0x43964, sub_43964:

1. Saves PR/GBR and sets GBR to FFFF896C.
2. Reads ROM byte 0x8CD1; tst #0x80 at 0x43970 gates setup. With bit 7 clear it returns early; with bit 7 set it calls sub_43C66.
3. Reads UBYTE[FFFF85C4+0x0D] = UBYTE[FFFF85D1], compares it unsigned against 0x50, and stores the resulting boolean at FFFF896C+5 = FFFF8971.
4. Writes initialization values through the FFFF1990 structure pointer: UWORD FFFF1ADA to zero at 0x43998, UBYTE FFFF1ADC to zero at 0x4399E, and UBYTE FFFF1A6C to zero at 0x439A4. This function has GBR=FFFF896C at these sites; do not attribute these stores to GBR-relative FFFF1990 accesses.
5. Constructs a descriptor/control block containing a pointer based on FFFF885C and FFFF1A6C. The fallback construction at 0x43B30–0x43B4A makes the pointer formula explicit.

The byte at FFFF1A6C is the software bank selector in this path; setup initializes it to zero.

## 5. INT_DMAC2_DEI2: two-bank handoff and shared state

The labelled handler begins at 0x439F4 and exits through RTE at 0x43B2C.

### 5.1 Alternating pointer bank

When UBYTE[FFFF896C+4] is zero, the handler toggles UBYTE[FFFF1A6C] at 0x43A52–0x43A62. The setup/rearm path forms:

buffer_pointer = 0xFFFF885C + 0x80 * UBYTE[FFFF1A6C]

and places it in the descriptor at 0x43B30–0x43B4A. With the observed 0/1 toggle, the two candidate buffer bases are FFFF885C and FFFF88DC.

At 0x43A9E–0x43AAA, the handler reloads base FFFF885C, scales the selector by 0x80, and calls the routine at 0x42838 via jsr @r2 at 0x43AA8. The delay-slot add r14,r4 at 0x43AAA completes the pointer argument, so the callee receives the selected bank base.

**Transfer-source boundary:** the handler is named INT_DMAC2_DEI2, and descriptor/pointer alternation is observed, but this bounded trace does not yet prove the peripheral's complete source address, transfer width/count, or exact write operation that fills those RAM buffers. Treat FFFF885C/FFFF88DC as selected and consumed buffer bases, not as a fully reconstructed DMA source/destination configuration.

### 5.2 Conversion routine and data layout

The entry at 0x42838 saves state, establishes its ROM/lookup context, and passes the caller's R4 pointer to sub_425B0 at 0x42854.

sub_425B0 preserves the pointer in R13 and reads UWORD samples from two regions of the selected 0x80-byte bank: the first starting at offset 0x00, the second at offset 0x40, with indexed word reads across the 16-element spans. It prepares two 16-element U32 working arrays under FFFF1990:

- FFFF1990 + 0x50 = FFFF19E0
- FFFF1990 + 0x90 = FFFF1A20

The helper pair is explicitly arithmetic:
- sub_42588: for a pair (A,B), writes (A+B, A-B).
- sub_4259C: for a pair (A,B), writes (A-B, A+B).

sub_425B0 applies these pairwise sum/difference operations across staged positions. No transform-family label (FFT, wavelet, sensor demodulation, etc.) is assigned.

The 0x42838 routine then processes the working arrays with ROM-resident structures rooted at 0x14A14 and 0x14DF0, using sub_4269C for per-element weighted/interpolated accumulation. It writes eight UWORD results to FFFF895C..FFFF896B.

The key established chain is therefore:

FFFF885C or FFFF88DC → sub_42838 → sub_425B0 → work arrays FFFF19E0 / FFFF1A20 → sub_4269C-based processing → eight UWORDs FFFF895C..FFFF896B.

The exact physical source represented by the 16-word input slices and the meaning of the eight output words remain unresolved.

### 5.3 Post-call accumulation and counters

After the sub_42838 call, the interrupt handler checks UBYTE[FFFF896C+4] again. On the zero path it processes four iterations of UWORD input pairs based from FFFF895C, adds the values, and writes UWORD results through two GBR-relative destination sequences rooted at offsets +0x12E and +0x130 from FFFF1990. These are overlapping adjacent sliding windows in the current instruction trace; do not rename them as independent physical channels.

It then increments UBYTE[FFFF1ADC] at 0x43AFA–0x43B02. Separately, UWORD[FFFF1ADA] is advanced by 0x20 at 0x43A64–0x43A68 on the bank-toggle path. The FFFF1ADC state gates descriptor rearm (< 7 branch to loc_43B30) and is also read by the ATU-side processing path.

## 6. Separate ATU interrupt caller and helper: INT_ATU02_ICI0A → sub_43B6C

Do not merge sub_43B6C into the preceding DMAC2 handler. INT_DMAC2_DEI2 ends with RTE at 0x43B2C; the distinct ordinary subroutine begins at 0x43B6C and returns with RTS at 0x43C22.

INT_ATU02_ICI0A calls it at 0x26930 through a loaded function pointer. sub_43B6C:

- Establishes GBR=FFFF1990.
- Tests bit 7 of ROM byte 0x8CD1; the clear path goes to common cleanup.
- Reads UBYTE[FFFF1ADC] and compares it against 8.
- On the bounded below-8 path, reads the peripheral word at FFFFECE8, forms a clamped/timer-derived update to UWORD[FFFF1ADA], and stores it.
- Calls sub_436F6 at 0x43BDA.
- Continues with a four-entry zeroing/output sequence and a call to sub_43C50, then returns normally.

The peripheral register's full device-level function and the reason this helper is paired with the capture routine are not assigned here.

## 7. Selector-indexed processing pipeline: sub_436F6

sub_436F6 sets GBR=FFFF1990 and reads the selector UBYTE at FFFF85C4.

- If that selector is zero, it returns along the early path.
- It reads the state byte FFFF1ADC (FFFF1990+0x14C). A nonzero value selects the alternate branch beginning at 0x4386A; the zero-state branch initializes sentinel-filled working ranges and proceeds through the eight-entry calculation.
- In the zero-state path, it constructs eight UWORD difference inputs from structures based at FFFF1990+0xDE and FFFF1990+0x170+16*selector, storing eight U32 results at FFFF1990+0x150 (four-byte stride).
- It invokes, in order, sub_4329A, sub_433B4, and sub_434C4.
- sub_4329A consults ROM mask byte 0x86D1, constructs sentinel values (0x80000000) for inactive entries, compares/reorders the eight U32 candidates, and stores a selector-indexed selected value under the FFFF1990 structure. The selection byte sourced from FFFF8960 participates in the ranking path. The output is not assigned a physical meaning.
- sub_433B4 consumes the selector, ROM coefficient bytes/words at 0x8764 and 0x874F, and FFFF1990 working values; it applies multiply/shift/clamp operations and stages further values. No coefficient unit or sensor identity is established.
- sub_434C4 performs the dynamic 16-UWORD ROM-row lookup from 0x0DAD6 described in §3.
- The routine then compares selector-indexed values and updates state/flags in FFFF1E54 and FFFF1990; state-dependent follow-on paths include sub_435EC.
- sub_435EC queries sub_228F0 with byte argument 0xCA. One branch fills two eight-entry UWORD working ranges from the ROM word at 0x94EC; the other derives indexed values using selector FFFF85C4, ROM byte 0x8938, and interpolation arithmetic. The output arrays remain structurally identified only.

This chain is now a concrete caller/helper order, but its physical purpose is unproven.

## 8. Important boundary correction: overloaded function extent / separate entry

The annotated LST and existing repository evidence expose a function-boundary trap:

- Entry 0x42838, reached from INT_DMAC2_DEI2, is the selected-buffer conversion described in §5.
- loc_42994 is a separate dispatcher entry within the broad IDA function extent also labelled sub_42838. Existing CONTROL/WO70084.md and FND-000031.md show a dispatch table at 0x21980 with an entry to 0x42994.
- The loc_42994 entry establishes GBR=FFFF1D7C and performs the separate fixed-axis paired lookups at 0x9C2E (0x42BB2) and 0x9DAE (0x42BC8), then the associated conditional FFFF1C79 path described by REC-000043.
- These paired ignition-family lookups do not consume the DMA buffer pointer passed to entry 0x42838, and their result cells are not the FFFF1990 capture/transform arrays.

Do not merge the two entry paths merely because IDA assigns them one broad function extent or both use the label family around sub_42838.

## 9. Findings / confidence

| Claim | Status |
|---|---|
| FFFF85C4 / FFFF85DA feed the DAD6 dynamic UWORD row lookup | Confirmed structural |
| DAD6 row stride is 0x20 bytes / 16 UWORDs | Confirmed structural |
| DAB6 is the selector-0 row | Address derivation confirmed; promotion held |
| FFFF1A6C toggles the selected 0x80-byte buffer bank | Confirmed in observed handler/rearm path |
| Selected buffer pointer is passed into sub_42838 and consumed by sub_425B0 | Confirmed dataflow |
| Working arrays at FFFF19E0 / FFFF1A20 receive pairwise transforms | Confirmed structural |
| Eight UWORD values are staged at FFFF895C..FFFF896B | Confirmed structural |
| DMAC2 full peripheral transfer source/configuration | Unresolved |
| Physical identity/units of buffer samples, eight results, ranking values, or lookup output | Unassigned |
| sub_43B6C is an ordinary RTS helper called from the ATU02 interrupt path | Confirmed |
| loc_42994 paired 9C2E/9DAE path is separate from the 0x42838 buffer entry | Confirmed entry/call separation |

## 10. Existing evidence reused (not repeated)

- CONTROL/WO64931.md — DAD6 dynamic UWORD row-bank mechanics and extent limitation.
- EVIDENCE/STAGE2_RELEASE2_15TABLE_TRIAGE.md — 0x0DAB6 HOLD_STRUCTURAL_CONFLICT_BANK0.
- CONTROL/WO65063.md — FFFF885C pointer-root derivation and explicit boundary limits.
- CONTROL/WO65287.md, CONTROL/WO70084.md, FINDINGS/records/FND-000031.md, and FINDINGS/records/REC-000043.md — separate 9B2E/9C2E/9DAE caller and selector paths.
- EVIDENCE/EL19A_WO90271_INDEXED_STORE_RAM_INIT_FOLLOWUP_V1.md and related WO90271 records remain separate work; this trace does not close the FFFF3348 indexed-writer residuals.

## 11. Next bounded discriminators

1. Trace the exact peripheral/DMA descriptor fields written by sub_43964 and loc_43B30 to the hardware transfer registers, proving source, destination, width, count, and trigger without inferring from the ISR label.
2. Build a corrected, opcode-validated read/write inventory for FFFF885C..FFFF88FF, FFFF895C..FFFF8971, and the relevant FFFF1990 state ranges. Use corrected EAs, not legacy double-scaled EAs.
3. Continue the sub_436F6 branch equations for selector FFFF85C4 and state FFFF1ADC; resolve the FFFF1ADA timer/count progression and FFFF1A6C two-bank selector initialization/toggle/rearm behavior.
4. Establish all writers/readers and initialization/copy/clear paths for indexed structures around FFFF1990+0xDE, +0x12E, +0x130, +0x13E, +0x14C, +0x150, +0x170, +0x248, and working arrays +0x50/+0x90, preserving overlapping-window distinctions.
5. Determine selector bound and full ROM extent, if provable, for the DAD6 row bank. Keep selector-0 row 0x0DAB6 on HOLD_STRUCTURAL_CONFLICT_BANK0 unless the structural conflict is resolved by target-side evidence.
6. Preserve the separate-entry boundary: the 0x42838 buffer-conversion entry and loc_42994 paired 9C2E/9DAE path must not be conflated.
7. Stop at the first unsupported physical-semantic or actuator claim.

**Disposition:** useful static subsystem trace completed for this checkpoint; investigation remains OPEN. No semantic label, axis unit, DMA transfer source, or calibration promotion is made.
