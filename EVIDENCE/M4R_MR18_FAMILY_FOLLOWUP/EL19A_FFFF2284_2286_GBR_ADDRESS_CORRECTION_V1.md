# EL19A GBR-address correction — FFFF2286 and FFFF2284

**Status:** TWO PREVIOUSLY MISADDRESSED WORD STORES CORRECTED FROM THE PINNED LISTING AND WO65803 OPCODE-VALIDATED XREF. The corrected destinations materially extend the FFFF98D8 / FFFF345E producer chain.

## Pinned target

- ROM: VERSA f501.bin
- ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a
- Annotated V16 LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
- Corrected RAM xref: EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv
- Corrected xref blob: 2e7771338842e6700874ca00bfafea5fe8f1ceee

## Core correction

The code at LST label loc_6F69E establishes GBR=FFFF2150 and r11=FFFF2150. On SH7058 the accepted corrected effective address for the GBR word displacement is the byte displacement as encoded in the instruction; do not multiply the h'134 or h'136 offsets by two.

| PC | Pinned LST instruction | Corrected effective address | Prior erroneous address |
|---|---|---|---|
| 0x6F7D0 | C1 9B — mov.w r0,@(h'136,gbr) | UWORD FFFF2150 + 0x136 = FFFF2286 | FFFF23BC |
| 0x6F7EC | C5 9B — mov.w @(h'136,gbr),r0 | UWORD FFFF2286 read | FFFF23BC |
| 0x6F866 | C1 9A — mov.w r0,@(h'134,gbr) | UWORD FFFF2150 + 0x134 = FFFF2284 | FFFF23B8 |

The corrected xref marks the two writes as UWORD writes and verifies raw opcodes C19B and C19A against the ROM. It also confirms the UWORD read at 0x6F7EC. These are not speculative address arithmetic.

## Value path to FFFF2286

The unlabeled calculation routine begins at LST label loc_6F69E; GBR and r11 are FFFF2150. Existing WO65193 establishes the call at 0x6F6DC to map 0x0C3D6, which generates Q15 crossfade weight UWORD FFFF28E6 from the first-axis query UWORD FFFF84EA. The second query is UBYTE FFFF2462 shifted left eight; with the row-step payload in this ROM, it does not change the output.

At 0x6F6E8–0x6F6F0, FFFF1E13.bit3 selects the normal map pair 0x10206/0x10226 or the Trustful alternate pair 0x10CC2/0x10CE2. Their UWORD results are staged at FFFF2B4E and FFFF2B50, then blended by FFFF28E6. The Q15 blend is clamped to UWORD and stored by the instruction at 0x6F7D0:

**Correct destination: UWORD FFFF2286.**

The old WO65193 / WO65305 descriptions calling this FFFF23BC arose from the doubled GBR-displacement interpretation and are superseded for this store.

## Value path to FFFF2284

After the 2286 intermediate is written, the same routine:

1. Tests FFFF8617.bit3. When set, it calls the third lookup 0x10246 and stages the UWORD factor at FFFF29AC; otherwise it uses the Q15 unity factor 0x8000.
2. Multiplies that factor by UWORD FFFF2286, performs the recorded rounding/shift, and multiplies by UWORD FFFF28F8.
3. Bounds the resulting value against the local 0x320 limit.
4. Selects a value using UWORD FFFF9878 and UWORD FFFF278A.
5. Tests UBYTE FFFF355E.bit3; when set, it loads UWORD FFFF278C as the selected value at 0x6F862.
6. Moves the selected UWORD from R6 to R0 at 0x6F864 and stores it at 0x6F866:

**Correct destination: UWORD FFFF2284.**

The precise comparison outcomes and source/gate conditions are retained as instruction-level evidence in WO65305, WO65193 and WO65425. This erratum corrects the destination addresses; it does not upgrade the internal values to physical units.

## Connection to the current shared-query source graph

The corrected FFFF2284 destination is read at:
- 0x6CA30, as UWORD FFFF2150+0x134, before the conditional writer to FFFF998E at 0x6CA36.
- 0x6FF60, in the clamp/selection path in sub_6FF48.
- 0x70198, in sub_70168 before a stack argument is constructed.

The 0x6CA36 path copies UWORD FFFF2284 into FFFF998E when its documented status gates pass. The 0x20F48 sub_20DCE block copy then carries FFFF998E to FFFF98D8 at offset +0x78. The active FFFF345E writer at 0x7002C selects the unsigned maximum of FFFF84E0 and FFFF98D8.

The updated source relationship is therefore:

- Q15 crossfade intermediate: FFFF2286 (written 0x6F7D0)
- post-lookup/scale/clamp selection: FFFF2284 (written 0x6F866)
- conditional copy: FFFF2284 -> FFFF998E (0x6CA36)
- snapshot transfer: FFFF998E -> FFFF98D8 (0x20F48)
- active maximum selection: max(FFFF84E0, FFFF98D8) -> FFFF345E (0x7002C)

A second, separate FFFF998E writer at 0x6CACA remains the clamp path from the FFFF1908 / FFFF190A alternatives. The two conditional writer paths are not collapsed into one.

## Superseded address claims

| Historical record | Previous claim | Current correction |
|---|---|---|
| WO65193 / WO65305 | 0x6F7D0 stores to FFFF23BC | It stores UWORD FFFF2286 |
| WO65305 | 0x6F7EC reads FFFF23BC | It reads UWORD FFFF2286 |
| WO65275 / WO65305 / WO65425 | 0x6F866 stores to FFFF23B8 | It stores UWORD FFFF2284 |
| WO65401 | 0x6F866 included in a no-write/read-only FFFF2284 disposition | The pinned LST has C1 9A at 0x6F866, a UWORD store to FFFF2284 |

The historical reports are retained. This record is the explicit correction for these two instruction addresses; it does not rewrite their original scope or unrelated findings.

## Evidence anchors and boundaries

- WO65193: C3D6 query, Q15 weight and crossfade payload.
- WO65305: runtime-selected curve pair, blend and post-blend cascade.
- WO65275: bounded producer chain for FFFF1000; the intermediate address at 0x6F866 requires this correction.
- WO65425: FFFF278C gate/source branch; its claimed FFFF23B8 destination at 0x6F866 is superseded.
- WO65401: earlier FFFF2284 consumer trace; its classification of 0x6F866 as a read is superseded.
- WO65803 corrected xref: opcode-verified EA records.

No donor symbol, conversion, engineering unit, calibration label or RomRaider definition is promoted. The physical meanings of FFFF84EA, FFFF2462, FFFF28E6, FFFF28F8, FFFF9878, FFFF278A, FFFF278C and the gated state values remain unassigned. The runtime order of the conditional FFFF998E writers and the 0x20F48 snapshot remains unresolved.


### Corrected query operand EA note

The UWORD query read at 0x6F66A is `mov.w @(h'18,r6),r0` with R6=FFFF9860. Opcode 0x856C encodes raw displacement 0x0C, multiplied by two once to byte offset 0x18; the listing's h'18 annotation is already the byte offset. Correct EA: FFFF9878. Do not multiply the annotation again to produce FFFF9890.
