# EL19A query-source provenance — UWORD FFFF345E (V2)

**Status:** DIRECT WRITER AND ACTIVE-PATH VALUE EXPRESSION RESOLVED; upstream producers of the selected RAM state fields remain open.

## Pinned target and disassembly

- ROM: \`EVIDENCE/VERSA f501.bin\`
- ROM SHA-256: \`bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a\`
- Annotated LST: \`EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst\`
- LST SHA-256: \`148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549\`
- The committed V16 archive was decompressed and its output length matched the expected 27,045,080 bytes. The instruction lines below are taken from that pinned listing.

## Readers and caller-side treatment

- **Map \`0x0A3C2\`:** \`sub_6EBF8\` reads UWORD \`FFFF345E\` at \`0x6F35E\`, then shifts it right two and caps to UBYTE at \`0x6F35E–0x6F378\`; it passes the result to \`sub_22B44\` at \`0x6F37C\`. The caller supplies axes R5=\`0x0DF35\` and R6=\`0x0DF29\`. Reuse \`CONTROL/WO65002.md\`.
- **Map \`0x0BB56\`:** \`sub_703A8\` reads UWORD \`FFFF345E\` at \`0x703C8\` and supplies it as the X/column query to \`sub_22D30\` at \`0x703D0\`. X axis=\`0x0F912\`; Y axis=\`0x0F8F2\`; the other query is UWORD \`FFFF85AC\`. Reuse \`FINDINGS/records/FND-000034.md\` and \`FINDINGS/reconciliations/REC-000036.md\`.

These are different consumers: \`0x0A3C2\` applies \`>>2\` plus UBYTE saturation; \`0x0BB56\` uses the UWORD directly.

## Direct writer and exact active branch

The writer at **\`0x7002C\`** in \`sub_6FF48\` is confirmed:

\`\`\`text
00070028  D6 48       mov.l   off_7014C, r6 ; h'FFFF3454
0007002A  60 43       mov     r4, r0
0007002C  81 65       mov.w   r0, @(h'A,r6)
\`\`\`

The stored cell is UWORD \`FFFF3454 + 0x0A = FFFF345E\`. This agrees with the corrected WO65803 opcode-verified address row; the earlier WO65117/WO65118 double-scaled address \`FFFF3468\` is superseded.

The key correction from inspecting the full instruction sequence is that **the nearby \`FFFF84E0\` load is not the active value source in this ROM**. It lies inside a conditional branch which is not taken because ROM byte \`0x8405 = 0x0C\), whose bit 1 is clear:

\`\`\`text
0006FFDC  D5 59       mov.l   off_70144, r5 ; h'8405
0006FFE2  60 50       mov.b   @r5, r0
0006FFE4  C8 02       tst     #2, r0
0006FFE6  89 0B       bt      loc_70000
\`\`\`

When bit 1 is set, the alternative block at \`0x70000–0x70026\` loads UWORD \`FFFF84E0\` and UWORD \`FFFF98D8\`, selects their maximum, and reaches the same \`0x7002C\` store. That is not the active path for the pinned target ROM. The earlier V1 report's \`FFFF84E0 → FFFF8540\` candidate is therefore retained only as an inactive branch note, not the current producer attribution.

### Active-path value expression

On the actual ROM branch (bit 1 of \`ROM[0x8405]\` clear), the value in R4 is prepared by these instructions:

| PC | Instruction effect | Effective operand |
|---|---|---|
| \`0x6FF60\` | Load UWORD using GBR=\`FFFF2150\`, displacement \`0x134\`, into R0; zero-extend into R7 | UWORD \`FFFF2284\` |
| \`0x6FF66–0x6FF72\` | Load base \`FFFF2150\`; read UWORD at offset \`0xA16\`; zero-extend into R4 | UWORD \`FFFF2B66\` |
| \`0x6FF78–0x6FF7E\` | Compare R7 against R4; retain the greater value | \`max(FFFF2284, FFFF2B66)\` |
| \`0x6FF80–0x6FF8C\` | Read UWORD at offset \`0xA18\`; compare and retain the greater value | \`max(previous, FFFF2B68)\` |
| \`0x6FF8E–0x6FF9E\` | Read UWORD at offset \`0xA1A\`; compute the lesser of the running maximum and this word into R12 | \`min(running_max, FFFF2B6A)\` |
| \`0x6FFA2–0x6FFB2\` | Read byte \`FFFF355E\`, test bit 3; select the clamped value or a separate UWORD | see below |
| \`0x70028–0x7002C\` | Move selected R4 into R0 and store UWORD | \`FFFF345E\` |

The active-path expression is therefore:

\`\`\`text
limit_value = min(
    max(U16[FFFF2284], U16[FFFF2B66], U16[FFFF2B68]),
    U16[FFFF2B6A]
)

if (U8[FFFF355E] & 0x08) == 0:
    U16[FFFF345E] = limit_value
else:
    U16[FFFF345E] = U16[FFFF278C]
\`\`\`

The second selection comes from the branch around \`0x6FFA8–0x6FFB2\`: when bit 3 of \`FFFF355E\` is set, the delay-slot load at \`0x6FFB0\` reads UWORD \`FFFF2150+0x63C = FFFF278C\); when bit 3 is clear, R4 receives the clamped value held in R12.

This establishes the direct query's current target-side value expression. It does **not** establish the physical meaning of any of the input state cells.

## Remaining source tracing

The active producer dependency set is now bounded to these fields:

- \`FFFF2284\`
- \`FFFF2B66\`
- \`FFFF2B68\`
- \`FFFF2B6A\`
- \`FFFF355E.bit3\`
- alternate selected value \`FFFF278C\)

The next useful step is to trace the writers/producers of these exact cells and selector bit, reusing the existing effective-address and corrected xref indexes. The physical domain is still unresolved until those inputs can be tied to ADC, timer, RPM, load or another target-side source with a complete conversion.

## Inactive alternative branch — retained for completeness

If \`ROM[0x8405].bit1\` were set, execution would branch from \`0x6FFE6\` to \`0x70000\`:

- \`0x70014\` reads UWORD \`FFFF84E0\`.
- \`0x7001C\` reads UWORD \`FFFF98D8\`.
- \`0x70020–0x70026\` selects their maximum.
- \`0x7002C\` writes that alternative to \`FFFF345E\`.

The 96-byte copy at \`0x20EF0\` maps \`FFFF8540\` to \`FFFF84E0\` at the same +0x0C offset. The corrected xref has a UWORD writer to \`FFFF8540\` at \`0xC2318\` in \`sub_C1F78\`; the listing shows \`mov #IVECT1,r0\` immediately before the store. This alternative path is inactive in the pinned ROM and is not used to describe the current FFFF345E producer.

## No-repeat and supersession

- \`CONTROL/WO65002.md\`: reuse the \`0x0A3C2\` caller and query transformation.
- \`FND-000034.md\` / \`REC-000036.md\`: reuse \`0x0BB56\` axes and query roles.
- \`WO65084.md\`: reuse the ROM option-byte inventory; \`ROM[0x8405]=0x0C\`.
- \`WO65496.md\` / \`WO65739.md\`: reuse the 96-byte copy mechanics for the inactive alternative.
- \`WO65116.md\`: reuse GBR/function provenance.
- \`WO65803\` corrected xref: reuse opcode-verified word displacement corrections.
- \`EL19A_FFFF345E_QUERY_SOURCE_PROVENANCE_V1.md\`: retained as the prior partial checkpoint; this V2 active-path trace supersedes its statement that the \`FFFF84E0\` load was the nearest current value-source candidate.

**Disposition:** direct writer and active-path state expression confirmed; all source-cell physical domains remain unassigned.
