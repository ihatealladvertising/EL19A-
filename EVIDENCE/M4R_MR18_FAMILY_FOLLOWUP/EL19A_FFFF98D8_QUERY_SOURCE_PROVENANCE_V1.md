# EL19A query-source provenance — UWORD FFFF98D8

**Status:** SNAPSHOT SOURCE RESOLVED TO FFFF998E; FFFF998E HAS TWO DOCUMENTED CONDITIONAL WRITER PATHS. The upstream source fields and scheduling freshness remain unresolved.

## Pinned target

- ROM: \`VERSA f501.bin\`
- ROM SHA-256: \`bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a\`
- Annotated V16 LST SHA-256: \`148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549\`
- Target remains the SH7058 EL19A ROM \`8CMCKRN5\`.

## Why FFFF98D8 matters

\`FFFF98D8\` is a UWORD operand used in the active producer expression for \`FFFF345E\`:

\`\`\`text
U16[FFFF345E] = max(U16[FFFF84E0], U16[FFFF98D8])
\`\`\`

The read at \`0x7001C\` in \`sub_6FF48\` is proven by the pinned listing and corrected WO65803 xref. A second direct read is present at \`0x70354\` in \`sub_70168\`.

## Immediate transfer producer: FFFF998E -> FFFF98D8

WO65103's enumerated block-copy table records the \`sub_20DCE\` transfer at **PC \`0x20F48\`**:

- Source start: \`FFFF9916\`
- Destination start: \`FFFF9860\`
- Length: \`0xB6\` bytes
- Destination span: \`FFFF9860..FFFF9915\`

\`FFFF98D8\` is offset \`+0x78\` within that destination block. The corresponding source is therefore \`FFFF9916+0x78 = FFFF998E\`. The word is transferred unchanged as bytes at offsets +0x78/+0x79:

\`\`\`text
U16[FFFF9860 + 0x78] <- U16[FFFF9916 + 0x78]
U16[FFFF98D8]        <- U16[FFFF998E]
\`\`\`

This is a bounded transfer edge established by the exact copy bases and length. It is not a claim that FFFF98D8 is refreshed before every consumer; callback/snapshot ordering and freshness are not proven.

## Upstream writers of FFFF998E

The corrected WO65803 effective-address cross-reference confirms the two writer sites and the one additional reader site at the same UWORD cell. WO65389 contains the target-side instruction/branch trace.

### Writer 1 — conditional transfer from FFFF2284 at 0x6CA36

In \`sub_6C4DC\`, the path at \`0x6CA28–0x6CA36\` uses:

- \`R6 = FFFF2150\`
- \`R0 = 0x4D << 2 = 0x134\`
- \`R2 = U16[FFFF2150+0x134] = U16[FFFF2284]\`
- Delay-slot store at \`0x6CA36\`: \`U16[FFFF9916+0x78] = U16[FFFF998E] <- R2\`

The path is gated:
- \`U8[FFFF1E63+7].bit6\` must be set.
- \`U8[FFFF9A04+3].bit2\` must be clear.
- The masked status-byte bit7 condition at \`0x6CA22–0x6CA26\` must pass.

This is a concrete, conditional copy of the current UWORD \`FFFF2284\` into \`FFFF998E\`. WO65401 records four base-proven word reads of FFFF2284 and no direct word writer in its bounded access set. Its source producer remains unresolved; do not label it as a physical input.

### Writer 2 — clamp/output path at 0x6CACA

A separate \`sub_6C4DC\` path reads \`FFFF1908\` or \`FFFF190A\` under distinct status gates, applies \`sub_21AC0\`, and converges at the UWORD store:

\`\`\`text
0x6CACA: U16[FFFF9916 + 0x78] = U16[FFFF998E] <- clamped sub_21AC0 result
\`\`\`

- The \`FFFF1908\` branch reads the result previously written by \`sub_21BE4\` at \`0x6CA0E\`, then calls \`sub_21AC0\` at \`0x6CA64\`.
- The alternative \`FFFF190A\` branch is selected by the \`FFFF8E95.bit5\` gate and calls \`sub_21AC0\` at \`0x6CAB4\`.
- The shared output is bounded by the local \`0x320\` clamp.

WO65377 and WO65389 establish these paths and the different branch gates. The helper bodies and later physical function are not part of this trace.

## Additional FFFF998E reader

At \`0xC21F4\`, \`sub_C1F78\` reads UWORD \`FFFF998E\` using base \`FFFF9916\` and offset \`0x78\`. It multiplies/scales the value, calls \`sub_21AC0\`, and writes the result through the \`GBR=FFFF1860\` path to UWORD \`FFFF187A\` at \`0xC2228\`. This is a separate consumer of the same internal state word.

## Exact read/write index reconciliation

The corrected WO65803 xref (blob \`2e7771338842e6700874ca00bfafea5fe8f1ceee\`) gives three rows with corrected EA \`FFFF998E\`:

| PC | Function | Access | Interpretation |
|---|---|---|---|
| \`0x6CA36\` | \`sub_6C4DC\` | UWORD write | Conditional copy from \`FFFF2284\` |
| \`0x6CACA\` | \`sub_6C4DC\` | UWORD write | Convergent \`sub_21AC0\` clamp result |
| \`0xC21F4\` | \`sub_C1F78\` | UWORD read | Separate downstream consumer |

For \`FFFF98D8\`, the same corrected xref contains two direct reads at \`0x7001C\` and \`0x70354\`. The historical rows at \`0x915D4\` and \`0x91600\` are not writers to FFFF98D8: their corrected effective destination is \`FFFF9800\`. The actual producer for FFFF98D8 is the \`0x20F48\` bulk transfer described above.

## Current source graph

\`\`\`text
FFFF2284 --conditional writer 0x6CA36-------+
                                             |
FFFF1908/FFFF190A --sub_21AC0 clamp 0x6CACA-+--> FFFF998E
                                                      |
                                      sub_20DCE bulk copy 0x20F48
                                      FFFF9916 -> FFFF9860, 0xB6 bytes
                                                      |
                                                      v
                                                  FFFF98D8
                                                      |
                                  sub_6FF48@0x7001C / sub_70168@0x70354
                                                      |
                                   max(U16[FFFF84E0], U16[FFFF98D8])
                                                      |
                                                  FFFF345E
\`\`\`

The graph identifies two established writer alternatives for FFFF998E and its snapshot path to FFFF98D8. It does not establish which branch most recently ran at the time of each lookup, nor the physical meaning of FFFF2284, FFFF1908 or FFFF190A.

## Reused evidence and no-repeat boundary

| Source | Reused conclusion |
|---|---|
| \`CONTROL/WO65103.md\` | Exact \`0x20F48\` copy bases, length and span; receive-parser scope is separate |
| \`CONTROL/WO65377.md\` | \`FFFF190A\` gated reader and path to \`sub_21AC0\` / \`FFFF998E\` |
| \`CONTROL/WO65389.md\` | \`FFFF1908\`/ \`FFFF190A\` branches, both FFFF998E writer paths, \`0xC21F4\` reader |
| \`CONTROL/WO65401.md\` | Four base-proven FFFF2284 word reads and no direct word writer in the bounded set |
| \`EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv\` | Opcode-validated corrected EA rows for FFFF998E and FFFF98D8 |

No broad RAM census was repeated. No XML, calibration definition, A2L, address register, generic index or tool source was changed. No donor semantics or physical units were transferred.

## Remaining boundary

1. Trace the upstream producer(s) of UWORD \`FFFF2284\`; WO65401 has four readers and no direct word writer in its bounded review, but this is not a global absence proof.
2. Retain the two conditional FFFF998E writers separately; do not assume the \`FFFF2284\` path or clamp path always runs.
3. Determine whether the \`sub_20DCE\` snapshot occurs before the \`0x7001C\` consumer on a reachable path. No global freshness/order guarantee is established.
4. Do not assign RPM, load, throttle, airflow, temperature or another physical domain to FFFF98D8 or its source fields.
