# EL19A f501 ROM cartography — physical/logical refinement (V3)

**Disposition:** RECORD_ONLY / taxonomy and cross-region structure refinement, 2026-12-26. The existing 31-row physical partition is retained; the 22 functional zones are correctly nested; new logical overlays describe structures spanning physical regions. No ROM bytes, disassembly, calibration definitions, scanner or tool source changed.

**Target:** VERSA f501.bin · 1,048,576 bytes · FID 8CMCKRN5 · SH7058 / SH705822N · SHA-256 bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a · MD5 46991697c502052752a2cabcb84c9e27.

**Listing:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst · SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## 1. V3 purpose and cartography model

V3 refines V2 without changing the byte-address partition. It separates three independent descriptive layers:

1. **Physical regions R01–R31:** contiguous, non-overlapping file-offset ranges that cover the full 1 MiB image.
2. **Functional zones Z01–Z22:** broad executable-code envelopes based on target call, vector, interrupt and dataflow evidence.
3. **Logical object overlays L01 onward:** tables, record arrays, pointer indexes, descriptor pools and copy-source objects. A logical object may cross a physical-region boundary; adjacency alone is not enough to merge objects.

All offsets below refer to the pinned flat BIN image. Do not infer a universal SH7058 memory map, physical flash banking or a global ROM-EA transformation from these offsets. The existing identity/pin rules remain in force.

## 2. Correction: functional zones span R28 and R29

The V2 introductory sentence stating that Z01–Z22 lie wholly inside R29 is incorrect.

- R28 is [0x020404, 0x021A9C): early interrupt/exception service and pre-dispatch runtime support.
- R29 is [0x021A9C, 0x0C2CC8): the main runtime/application code envelope.
- Z01 is exactly [0x020404, 0x021A9C), and therefore corresponds to R28.
- Z02–Z22 subdivide R29.
- Collectively, Z01–Z22 partition [0x020404, 0x0C2CC8), which is R28 plus R29.

This is a nesting-description correction, not a change to any region or zone boundary.

## 3. Physical region refinements

The R01–R31 starts, ends, lengths and total 1 MiB coverage remain unchanged from V2. The following classifications are refined:

### R13 — mixed diagnostic option targets and mirror calibration tail

Physical extent: [0x01135A, 0x0119C4), 1,642 bytes.

R13 must not be described as exclusively a DTC descriptor pool.

- The 198-entry pointer directory in R17 resolves to 198 unique, even-aligned UWORD target addresses within [0x0113CC, 0x0116F4). These are option/descriptor data words, not executable handlers.
- The interval [0x01135A, 0x0113CC) is not assigned to that pointer-target population.
- The interval [0x0116F4, 0x011744) remains unclassified.
- [0x011744, 0x011944) is a 16×16 UWORD object, paired in the tested target comparison with 0x0BB56. Its stock payload is a flat 0x8000 sentinel surface; its query-domain semantics remain unresolved.
- [0x011944, 0x0119C4) is an 8×8 UWORD weighting surface, the exact target mirror of 0x0C3D6.

R13 is therefore mixed: a DTC option-target window plus two mirror/lookup objects in its tail, with two intervening unresolved intervals.

### R14 — continuation of the logical secondary/mirror envelope

Physical extent: [0x0119C4, 0x012E38), 5,236 bytes.

R14 remains the principal secondary / Trustful mirror calibration region, but the logical mirror envelope begins earlier, at 0x011744 in R13. The two R13-tail objects above are part of that wider relationship.

The tested Main/Mirror comparison recorded 27/27 exact payload-equality results. This applies only to the tested pair set, not every object in R12/R14 or every object in the logical mirror envelope. Existing traces prove sequential Main and Trustful execution for selected ETC paths; do not characterize the banks as mutually exclusive alternatives selected by one global mode switch.

### R15 and R16 — physical split, one logical record array

- R15: [0x012E38, 0x012E44), exactly 12 bytes; this is complete DTC slot 0.
- R16: [0x012E44, 0x013780), the remaining 197 records.
- Logical parent: [0x012E38, 0x013780), 0x948 bytes = 198 × 12-byte records.

Retain the R15/R16 physical boundary, but do not describe R15 as an independent metadata prefix or R16 as the complete record array. The first record is slot 0 (P0500); each record has a big-endian code at +6..+7 and a separate byte field at +8.

### R17 — per-slot descriptor/option pointer index

Physical extent: [0x013780, 0x013A98), 198 × 4-byte big-endian pointers. It indexes the descriptor/option word for the same runtime slot being processed. Pointer targets are data UWORDs in R13, not code handlers. The descriptor's precise per-code semantic meaning is only partially classified.

### R18–R22 — preserve substructure boundaries

- R18 [0x013A98, 0x013E94) contains firmware identity/database/CPU metadata and static RAM/ROM pointer material. The five-byte sequence at 0x013C0F (00 04 03 02 01) is a reused selector lookup read by the runtime phase path; this does not make all of R18 phase data.
- R19 [0x013E94, 0x0144B0) is the Consult Mode $22 CID descriptor directory. It has 4-byte slot geometry, 259 mapped CID rows across a span of 391 possible slots, with unmapped gaps.
- R20 [0x0144B0, 0x0150A0) is mixed protocol/diagnostic data. A separate CID-like object at [0x014664, 0x0148A4) is 144 × 4 bytes with UWORD_BE + 00 + FF record form. Its trailer bytes are not a proven DTC SupMask and no reader/CID-to-mask interpretation is established. It is not the same directory as R19.
- R21 [0x0150A0, 0x0154E0) contains RAM-address and descriptor-pointer structures. The tables at 0x150A0, 0x150E0 and 0x15120 have a traced consumer that inspects 16 RAM locations and compares pointed-to values against per-entry thresholds; not every byte in R21 is thereby assigned the same schema.
- R22 [0x0154E0, 0x016678) remains mixed structured data, lookup vectors and pointer/opcode-like fragments. Preserve LOW confidence outside individually traced objects.

### R23 — mixed runtime data plus a well-defined Mode $06 sub-object

Physical extent: [0x016678, 0x016CD0), 1,624 bytes.

The Mode $06 row table is not the entirety of R23.

- The exact Mode $06 record family is [0x016750, 0x016CB0): 43 records × 0x20 bytes = 0x560 bytes.
- The rows begin with fields consistent with MID/TID and contain three repeated typed memory-source descriptors, each with a source address and UWORD multiplier.
- Row offsets +0x1C and +0x1E are read as additional control/selection metadata but are not fully decoded.
- The preceding 0x16678-area material has separate executable consumers at 0x1667C, 0x166F4, 0x166F8 and 0x16728, with mixed indexed pointer and mask access patterns. Its complete schema and ownership are unresolved.
- The 32 bytes [0x016CB0, 0x016CD0) are not assigned to the 43-row table.

The reporting parser/formatter in Z22 reads the descriptors; the Mode $06 result producers are a separate runtime-dataflow question. In particular, the A2–A5 current-cycle and ten-cycle EWMA producer bridge remains open.

### R24 — confirmed ROM-to-RAM initialization source

Physical extent: [0x016CD0, 0x017118), 0x448 bytes.

sub_24EA8 copies 274 big-endian longwords from ROM [0x016CD0, 0x017118) to RAM [FFFFB61C, FFFFBA64). This is an initialization/copy-source object, not a continuation of the Mode $06 row table.

A separately recognizable sub-object is the 17-entry BE32 RAM-pointer array [0x016D94, 0x016DD8). It is inside the copied source block. The pointer at 0x16DA4 is FFFF84BB and is copied to FFFFB6F0 (source offset +0xD4). No direct consumer of that copied +0xD4 entry has been established in the bounded trace. The sequences starting at 0x16DD8 and 0x16F8C remain separate, untyped mixed data; do not merge them with the 17-pointer array or with R23 by proximity.

## 4. Three priority logical structures

### L-A — Main / secondary calibration relationship

The primary bank remains R12 [0x009B00, 0x01135A). The tested secondary/Trustful mirror envelope is [0x011744, 0x012E38), crossing the R13/R14 physical boundary.

Key structures include:
- 0x11744 ↔ 0x0BB56: 16×16 UWORD flat/sentinel object.
- 0x11944 ↔ 0x0C3D6: 8×8 UWORD Q15 weighting surface.
- 0x119C4 ↔ 0x0C756 and 0x11BC4 ↔ 0x0C956: 16×16 paired torque/control surfaces.
- 0x11FC4 ↔ 0x0CD56: 16×16 paired surface with bidirectional lookup behavior.
- 0x121C4 ↔ 0x0D456 and 0x123C4 ↔ 0x0D656: paired 16×16 surfaces in the pedal-demand path.
- Additional tested pairs cover pedal curves, Q15 gain, QH0/ADNVPTD and TVO conversion.

The 27/27 payload comparison is equality evidence, not proof of identical semantic use or physical unit interpretation. For selected pairs, target callers separately consume both Main and Trustful copies. Flat stock objects may still be active operands; flatness is not a dead-data classification.

### L-B — DTC record / descriptor / status graph

The logical graph joins three separate ROM objects and a runtime RAM array:

1. Record array [0x12E38, 0x13780): 198 × 12 bytes.
2. Pointer index [0x13780, 0x13A98): 198 × BE32 pointers.
3. Option-word target population in [0x113CC, 0x116F4): 198 unique even-aligned UWORD target addresses and 20 distinct observed values.
4. Runtime status array at FFFFA074 + 3 × slot: 198 × 3 bytes.

The same slot index is used by runtime consumers to reach the record, pointer and status objects. The option pointer table is therefore per-slot metadata, not a code-handler list.

Partially classified descriptor bits:
- 0x0020 selects entries for a status-byte clearing sweep (the helper clears bit 0x80 in status byte +1).
- 0x0040 influences DTC status-helper routing.
- 0x0080 excludes entries from two DTC enumeration paths.
- 0x0001/0x0002 form a two-bit internal descriptor-class calculation.
- 0x0400 and 0x2000 have additional bookkeeping/boolean consumers, with exact option semantics unresolved.

The record byte at +8 is a separate one-byte field; sub_71F74 tests its bit 0x40. Do not conflate it with the pointed-to UWORD option word.

No separate EL19A caller/request-supplied DTC SupMask analogous to M4R vDTCMASK is identified. This is NOT_IDENTIFIED, not proof of absence. OBD Mode $01 PID masks, the 144×4 CID-like R20 object, record flags, descriptor bits, runtime status and the enumeration counter remain distinct.

### L-C — Mode $06 reporting definitions and initialization source

R23 contains a 43-row Mode $06 reporting-definition table at [0x16750, 0x16CB0). Each row is 32 bytes and defines three typed/scaled source reads plus additional control metadata. The exact semantic order of those three sources and the per-record test names/units remain open.

R24 begins immediately afterward at 0x16CD0, but is a different logical object: a 274-longword copy source initialized into FFFFB61C–FFFFBA63. The 17-pointer array [0x16D94, 0x16DD8) is nested within R24, and the mixed sequences that follow remain untyped. This adjacency does not establish ownership by the Mode $06 table.

The descriptor/formatter path and the monitor result producers must remain separate in both maps.

## 5. Whole-image accounting and invariants retained

The following V1/V2 invariants are unchanged:
- Target size: 1,048,576 bytes.
- R01–R31 form an exact, contiguous, non-overlapping partition of [0x000000, 0x100000).
- In-image listing rows: 334,938, covering the complete image once.
- Listing tags: 613,376 CODE bytes, 435,118 DATA bytes, 82 UNDEFINED bytes.
- Raw image 0xFF count: 314,385 bytes; 311,265 of those are tagged DATA.
- The checksum at 0x08200–0x08201 covers [0x08202, 0x20000), including the all-FF region [0x17118, 0x20000). It is not a calibration-boundary definition.
- R30 [0x0C2CC8, 0x0FFF80) is all 0xFF; R31 [0x0FFF80, 0x100000) is the 128-byte trailer candidate with five non-FF bytes.
- The main functional envelope is [0x020404, 0x0C2CC8), now correctly described as R28 + R29.

## 6. Remaining cartography opportunities

1. R13 prefix [0x1135A, 0x113CC) and internal target-window gaps in [0x113CC, 0x116F4) need object-level boundaries, not a blanket pool assumption.
2. R13 gap [0x116F4, 0x11744) remains untyped.
3. The complete object inventory and all reader paths in R14 are not proven exhaustive; 27 tested mirror pairs are not a complete bank census.
4. R19 has mapped CID rows and sparse slots, but unused-slot semantics and complete consumer/dispatch relationships can be refined.
5. R20/R22 require exact per-object reader/consumer classification; do not merge all diagnostic-looking sequences into one table.
6. R21 has several target-used pointer/threshold tables, but additional entries require separate schema proof.
7. Z17 [0x090000, 0x0AE670) remains the largest mixed code envelope; subdivision must follow coherent caller/callee/dataflow clusters.
8. Z13 [0x05FA70, 0x0644B2) remains a low-confidence stateful lookup/qualification envelope, not a proven VVT block.
9. R04, R09 and R31 remain active/pattern/trailer islands without a reliable semantic owner.

Do not initiate a broad scanner rewrite or whole-listing re-decode. Reuse pinned target traces and split only where repeated structure, exact pointer geometry, and consumer paths support the boundary.

## 7. Supporting evidence

- V2 refined region/zone taxonomy: EL19A_ROM_CARTOGRAPHY_V2_2026-12-26.md and its REGION/ZONE TSVs.
- V23 Other-to-Main promotion review: EL19A_V23_OTHER_TO_MAIN_PROMOTION_REVIEW_2026-12-26.md.
- Main/Mirror target call and equality evidence: EL19A_0x65XXX_0x6FXXX_ETC_BATCH_SOLVE_V1.md and its TSV; WO65347; WO65323.
- DTC descriptor/option/SupMask trace: EL19A_DTC_SUPMASK_DESCRIPTOR_TRACE_2026-12-26.md; WO90353; FND-000037.
- Mode $06 record geometry and target consumers: EL19A_OBD_MODE06_CROSSWALK_AND_RESULT_SOURCE_MAP_2026-12-25.md; EL19A_RUNTIME_DATA_BLOCK_16678_INVESTIGATION_2026-12-24.md.
- R24 bulk copy and pointer content: WO65055; WO90278 follow-up evidence.
- Whole-image structural partition and accounting: EL19A_ROM_LOGIC_DATA_MAP_V1.md / TSV / JSON.
- Functional zones and cross-zone paths: EL19A_MAIN_APP_FUNCTIONAL_ZONES_V1.md / TSV / JSON.

**Disposition:** RECORD_ONLY. V3 adds logical overlays and corrects categorization/nesting prose. It does not change physical region boundaries, functional zone boundaries, ROM bytes, LST, A2L, XDF, XML, calibration values, scanner/tool source, or work-order lifecycles.
