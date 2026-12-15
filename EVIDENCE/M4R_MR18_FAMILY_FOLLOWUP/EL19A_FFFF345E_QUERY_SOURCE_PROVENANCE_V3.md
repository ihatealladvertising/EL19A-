# EL19A query-source provenance — UWORD FFFF345E (V3)

**Status:** Direct writer and active-branch expression confirmed. The upstream producer of the selected query inputs remains unresolved.

## Pinned inputs

- Target ROM: \`VERSA f501.bin\`
- SHA-256: \`bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a\`
- Git blob for ROM: \`3c0b1a261a13801ecd703ba05f8f4e88d8bb4267\`
- Annotated V16 LST SHA-256: \`148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549\`
- LST archive blob: \`d07ae7727a23b6781cfcae7babcbd448f8429d20\`
- Extracted LST length: 27,045,080 bytes (matches the pinned listing length)

## Readers and caller transformations

- **Map \`0x0A3C2\`:** \`sub_6EBF8\` reads UWORD \`FFFF345E\` at \`0x6F35E\`, then shifts it right two and caps to UBYTE before calling \`sub_22B44\` at \`0x6F37C\). R5=\`0x0DF35\`, R6=\`0x0DF29\`. Reuse \`CONTROL/WO65002.md\`.
- **Map \`0x0BB56\`:** \`sub_703A8\` reads UWORD \`FFFF345E\` at \`0x703C8\` and passes it as the X/column query to \`sub_22D30\` at \`0x703D0\`. X=\`0x0F912\`, Y=\`0x0F8F2\`; the other query is UWORD \`FFFF85AC\`. Reuse FND-000034 and REC-000036.

The direct writer is \`sub_6FF48@0x7002C\`:
\`\`\`text
00070028  D6 48       mov.l   off_7014C, r6 ; h'FFFF3454
0007002A  60 43       mov     r4, r0
0007002C  81 65       mov.w   r0, @(h'A,r6)
\`\`\`
Corrected EA: \`FFFF3454 + 0x0A = FFFF345E\`, UWORD. Opcode \`8165\` is matched by WO65803. Historical double-scaled index address \`FFFF3468\` is superseded.

## Active target-ROM branch

The branch gate is at \`0x6FFE2–0x6FFE6\`:

\`\`\`text
0006FFE2  60 50       mov.b   @r5, r0
0006FFE4  C8 02       tst     #2, r0
0006FFE6  89 0B       bt      loc_70000
\`\`\`

R5 points to ROM address \`0x8405\`. The pinned target ROM byte is \`ROM[0x8405] = 0x0C\`; therefore bit 1 is clear. SH-2 \`TST #imm,R0\` sets T when the masked result is zero, so this \`BT\` **is taken** and execution enters \`0x70000\). This corrects the V2 branch-polarity mistake.

## Proven active-path expression

The active block is:

\`\`\`text
00070010  92 1B       mov.w   word_7004A, r2 ; h'FFFF84D4
00070014  85 26       mov.w   @(h'C,r2), r0
00070016  92 19       mov.w   word_7004C, r2 ; h'FFFF9860
00070018  64 0D       extu.w  r0, r4
0007001A  E0 78       mov     #h'78, r0
0007001C  05 2D       mov.w   @(r0,r2), r5
0007001E  62 5D       extu.w  r5, r2
00070020  34 23       cmp/ge  r2, r4
00070022  8B 00       bf      loc_70026
00070024  62 43       mov     r4, r2
00070026  64 23       mov     r2, r4
00070028  D6 48       mov.l   off_7014C, r6 ; h'FFFF3454
0007002A  60 43       mov     r4, r0
0007002C  81 65       mov.w   r0, @(h'A,r6)
\`\`\`

The word reads resolve as:

- \`0x70014\`: \`U16[FFFF84D4 + 0x0C] = U16[FFFF84E0]\`
- \`0x7001C\`: \`U16[FFFF9860 + 0x78] = U16[FFFF98D8]\`

The compare/move sequence selects the greater unsigned UWORD. If R4 is greater than or equal to R2, the \`BF\` is not taken and the existing R4 is copied through R2; otherwise the branch skips that copy and R2 (the FFFF98D8 value) is copied into R4. The resulting expression is:

\`\`\`text
U16[FFFF345E] = max(U16[FFFF84E0], U16[FFFF98D8])
\`\`\`

That is the active target-ROM producer expression. No physical quantity or engineering unit follows from the expression alone.

## Upstream member evidence

The already-established 96-byte snapshot at \`0x20EF0\` copies \`FFFF8534..FFFF8593\` to \`FFFF84D4..FFFF8533\`. At offset +0x0C this carries \`FFFF8540\` to \`FFFF84E0\`. Reuse WO65496 / WO65739; do not repeat the copy mechanics.

The corrected WO65803 xref has one direct UWORD writer row for \`FFFF8540\`:

- \`0xC2318\`, \`sub_C1F78\`
- R6=\`FFFF8534\`
- \`mov.w r0, @(h'C,r6)\` → \`FFFF8540\`
- Immediately preceding instruction \`0xC2314: E0 00 mov #IVECT1,r0\` loads immediate zero; the store writes zero on that path.

This establishes a direct initialization/default write to FFFF8540. It does not prove that no other computed or bulk writer exists outside the corrected direct-access records, nor that the copied FFFF84E0 value is always zero at every use.

For \`FFFF98D8\`, the corrected xref contains two direct readers (\`0x7001C\`, \`0x70354\`) and no corrected direct writer. Two historical rows near this address are stores by \`sub_915A4\` at \`0x915D4\` and \`0x91600\`; the corrected effective destination for those stores is **FFFF9800**, not FFFF98D8. Do not treat those rows as FFFF98D8 producers.

## Remaining producer boundary

The exact active query formula is known, but upstream field producers remain open:

- \`FFFF84E0\`: received from \`FFFF8540\` by the established block copy; a direct zero initialization of FFFF8540 is proven, but no global uniqueness/freshness claim is made.
- \`FFFF98D8\`: direct readers are known; the corrected direct xref has no writer row for this exact address. Computed-pointer, bulk-copy and unmodelled transport paths remain possible.

**No RPM, load, airflow, throttle or temperature semantics are assigned.** The next useful discriminator is the producer/transport path for \`FFFF98D8\`, followed by any additional update path for \`FFFF8540\` if one is identified by that trace.

## Supersession

- V1 recorded the direct writer and an unverified nearby FFFF84E0 candidate.
- V2 incorrectly interpreted the SH-2 TST/BT polarity and treated the FFFF84E0/FFFF98D8 block as inactive.
- This V3 listing-based trace supersedes V1 and V2. The actual current-ROM expression is \`max(U16[FFFF84E0], U16[FFFF98D8])\`.

Reuse WO65002, WO65084, WO65116, WO65117, WO65118, WO65496, WO65739, WO65803, FND-000034 and REC-000036. No broad RAM census or XML semantic change was performed.
