# EL19A query-source provenance — UWORD FFFF345E

**Status:** PARTIAL — direct writer and reader operands are established; the value-level source feeding the direct writer remains unresolved.

## Pinned target

- ROM: \`EVIDENCE/VERSA f501.bin\`
- ROM SHA-256: \`bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a\`
- Annotated listing SHA-256: \`148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549\`

## Why this field matters

\`FFFF345E\` is a shared UWORD lookup input used by two distinct EL19A table paths:

1. **Map \`0x0A3C2\`** — at \`0x6F35E–0x6F378\`, the caller reads UWORD \`[FFFF3454+0x0A] = [FFFF345E]\`, zero-extends it, shifts right two, caps the result at \`0xFF\`, and passes the byte as the first query to the \`sub_22B44\` 4×4 UBYTE reader at \`0x6F37C\`. The two ROM axes are passed as R5=\`0x0DF35\` and R6=\`0x0DF29\`. Source: \`CONTROL/WO65002.md\`.
2. **Map \`0x0BB56\`** — \`sub_703A8\` reads UWORD \`FFFF345E\` and passes it as the X/column query to \`sub_22D30\` at \`0x703D0\`. Its X axis is \`0x0F912\`; its Y/row axis is \`0x0F8F2\`. The other query is UWORD \`FFFF85AC\`. Sources: \`FINDINGS/records/FND-000034.md\` and \`FINDINGS/reconciliations/REC-000036.md\`.

These are separate consumers with different query treatment. The \`0x0A3C2\` caller transforms the word by \`>> 2\` and UBYTE saturation; the \`0x0BB56\` caller supplies the UWORD directly.

## Confirmed direct writer

The corrected WO65803 effective-address cross-reference identifies the store at **PC \`0x7002C\` in \`sub_6FF48\`**:

- Instruction: \`mov.w r0, @(h'A,r6)\`
- Base: \`R6 = FFFF3454\`
- Effective address: \`FFFF3454 + 0x0A = FFFF345E\`
- Width: UWORD (16-bit)
- Raw opcode: \`81 65\`
- Verification: \`PASS_ROM_OPCODE\`
- Corrected-index classification: \`corrected_double_scale\`; the LST displacement is already byte-scaled and the earlier WO65117/WO65118 interpretation applied an extra factor of two.

The older EADICT and WO65118 row labelled this access at \`FFFF3468\`. That is the superseded effective address; use the WO65803 corrected row at \`FFFF345E\`.

The same corrected index records the direct readers:

| PC | Routine | Operand | Use |
|---|---|---|---|
| \`0x6F35E\` | \`sub_6EBF8\` | UWORD \`FFFF345E\` | First query preparation for map \`0x0A3C2\`; later transformed by \`>>2\` and UBYTE cap |
| \`0x703C8\` | \`sub_703A8\` | UWORD \`FFFF345E\` | Loads the direct X-query word for map \`0x0BB56\` |
| \`0x70400\` | \`sub_703A8\` | UWORD \`FFFF345E\` | Repeated read of the same word in the same routine |

For the store routine's GBR context, \`sub_6FF48\` establishes GBR=\`FFFF2150\` at \`0x6FF5A\`. The direct store itself uses R6=\`FFFF3454\`, not GBR.

## Candidate upstream value path — not yet proven

A nearby load in \`sub_6FF48\` is relevant but has not yet been joined to the store by a complete instruction-level R0 trace:

- \`0x70014\`: \`mov.w @(h'C,r2),r0\`, with \`R2=FFFF84D4\`; WO65803's corrected address arithmetic gives UWORD \`FFFF84E0\`. The legacy EADICT/WO65118 offset was double-scaled.
- \`0x7001C\`: \`mov.w @(r0,r2),r5\`, with \`R2=FFFF9860\`; this is an indexed UWORD read using R0.
- \`0x7002C\`: R0 is stored to UWORD \`FFFF345E\`.

The \`0x70014\` and \`0x7002C\` instructions therefore provide a concrete candidate connection, but the available published evidence does not yet show every intervening instruction, branch path and register write. This report does **not** assert that the value loaded at \`0x70014\` reaches the store unchanged.

### Reused block-copy evidence for FFFF84E0

WO65496 and WO65739 already establish the periodic 96-byte copy in \`sub_20DCE\` at \`0x20EF0\`:

\`\`\`text
destination FFFF84D4..FFFF8533  <-  source FFFF8534..FFFF8593
length 0x60 bytes
\`\`\`

Therefore, if the \`FFFF84E0\` load at \`0x70014\` is proven to feed the \`FFFF345E\` store, the corresponding source member in that copied structure is \`FFFF8540\` (same offset +0x0C).

The corrected WO65803 index also records a UWORD writer to that source member:

- PC \`0xC2318\`, routine \`sub_C1F78\`
- Instruction: \`mov.w r0, @(h'C,r6)\`
- Base: R6=\`FFFF8534\`
- Corrected EA: \`FFFF8540\`
- Raw opcode: \`81 66\`
- Verification: \`PASS_ROM_OPCODE\`

The value loaded into R0 at \`0xC2318\`, and the path by which the \`sub_C1F78\` write is produced, have not been traced in this pass. Thus the source-side chain is also incomplete.

## Current disposition

- **Direct UWORD writer to FFFF345E:** found at \`0x7002C\`.
- **Direct table-reader uses:** confirmed for maps \`0x0A3C2\` and \`0x0BB56\`.
- **Nearest candidate value input:** UWORD \`FFFF84E0\` loaded at \`0x70014\`; connection to the store remains to be verified instruction by instruction.
- **Candidate copied source:** UWORD \`FFFF8540\`, via the already-proven \`FFFF84D4 <- FFFF8534\` 96-byte copy.
- **FFFF8540 writer:** found at \`0xC2318\`; its R0 source remains untraced.
- **Physical domain / units:** unresolved. Do not label this query RPM, load, temperature, throttle, airflow or another physical quantity based on neighbouring symbols or donor matches.

This is a partial provenance result, not a negative global writer search. Corrected effective-address evidence narrows the direct store location; computed-pointer, indirect-dispatch and unmodelled transport paths remain outside the direct-index guarantee.

## No-repeat sources and provenance

Reuse these records; do not repeat their completed work:

| Source | Reused conclusion |
|---|---|
| \`CONTROL/WO65002.md\` | \`0x0A3C2\` caller, axes, transformed first query and staging |
| \`FINDINGS/records/FND-000034.md\` | \`0x0BB56\` two-query reader and axis assignments |
| \`FINDINGS/reconciliations/REC-000036.md\` | \`0x0BB56\` X/Y and query correction |
| \`CONTROL/WO65496.md\` | 96-byte \`FFFF84D4 <- FFFF8534\` copy |
| \`CONTROL/WO65739.md\` | same copy's field-level source offset examples |
| \`CONTROL/WO65084.md\` | \`sub_6FF48\` ROM-option-bit inventory; bit1 of ROM byte \`0x8405\` is clear in this image |
| \`CONTROL/WO65116.md\` | function GBR provenance; \`sub_6FF48\` GBR and mixed GBR roots in \`sub_C1F78\` |
| \`EVIDENCE/WO65117_effective_address_dictionary.tsv\` | legacy direct-access index; non-byte displacement rows require WO65803 correction |
| \`EVIDENCE/WO65118_ram_byte_bit_xref.tsv\` | historical xref; non-byte displacement rows require WO65803 correction |
| \`EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv\` | opcode-verified corrected effective addresses used for this trace |

Key remote source blobs at time of this report:

- WO65002: \`195036d78520a928a3f83a811e37c18f725bd70e\`
- FND-000034: \`a348be92705b4c7822a4e58efd85e0b68509c839\`
- REC-000036: \`56720ddcf22643febf24a38014e6bd79ca01847c\`
- WO65496: \`b643f32c8961b11c6d3f5960f9fbf70ccc7c11df\`
- WO65739: \`36427932533991783958b2c119b9894cf9f7e121\`
- WO65084: \`746f3d5cb4c07524abe16333fdd66a4d31b1af84\`
- WO65116: \`8608d9c6ff93aba80f4656d4716ef3f187598ae0\`
- WO65117 EADICT: \`8e6045463ab6cb976d184fee3efbbe62b2217093\`
- WO65118 xref: \`2665ee62669ddcc141c1f659c0a1d4ac2cdaf423\`
- WO65803 corrected xref: \`2e7771338842e6700874ca00bfafea5fe8f1ceee\`

**Next bounded step:** inspect the complete instruction sequence and branch conditions in \`sub_6FF48\` from \`0x70014\` through \`0x7002C\`, proving or rejecting R0 continuity; then trace the value source at \`0xC2318\` only as far as its immediate source class is established.
