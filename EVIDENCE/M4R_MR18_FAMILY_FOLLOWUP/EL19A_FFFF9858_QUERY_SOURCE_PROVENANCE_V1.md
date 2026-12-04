# EL19A query-source provenance — UWORD FFFF9858

**Status:** A direct UWORD writer is now established at 0x6512C in sub_6502C. The routine's final clamp inputs and branch-selected intermediate are identified; the upstream producers and physical meaning of those input fields remain unresolved.

## Pinned target and inputs

- ROM: VERSA f501.bin, FID 8CMCKRN5, SH7058
- ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a
- Annotated V16 LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
- Corrected xref: EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv, blob 2e7771338842e6700874ca00bfafea5fe8f1ceee

## Direct writer

Function sub_6502C enters at 0x6502C. Its first instructions load UWORD literal 0xFFFF9858 at 0x65032 and set GBR from R0 at 0x65034. The writer is:

```text
0006512A  60 53       mov     r5, r0
0006512C  C1 00       mov.w   r0, @((dword_984C+h'C - h'9858),gbr)
```

The displacement expression evaluates to zero relative to the GBR base established by this function. Therefore the store writes UWORD FFFF9858. The corrected WO65803 xref independently records:

- PC: 0x6512C
- Function: sub_6502C
- Access: UWORD write
- Base: FFFF9858 (GBR)
- Corrected effective address: FFFF9858
- Raw opcode: C1 00
- ROM opcode validation: PASS_ROM_OPCODE

This store is the direct producer missing from the earlier WO65088 literal-root / first-memory-operand review. That earlier bounded negative did not cover this later GBR-relative write; its conclusion is superseded for the existence of a direct writer.

## Local value flow into the final store

At function entry the routine loads two UWORD state words through the FFFF9858-based GBR:

- 0x65036 reads UWORD FFFF9936. The `cmp/pz` branch clamps a negative signed value to zero; the nonnegative value is retained in R2 and then R4.
- 0x65040 reads UWORD FFFF9932. The next `cmp/pz` branch similarly clamps a negative signed value to zero; the nonnegative value is retained in R5.
- 0x65050 initially writes that R5 value to UWORD FFFF9928. Further status-controlled branches can update R4/R5 and may write an alternate intermediate to FFFF9928.
- The branch logic tests UBYTE FFFF1E63 bits 6, 7 and 0; it also reads UBYTE FFFF1E6C, FFFF1E68 and FFFF1E69 through the FFFF1E63-based status structure.
- Later branches read ROM words 0x91A8 or 0x91AA and ROM bytes 0x8464 or 0x8465, and use UBYTE FFFF362F.bit3 as a selector.
- Depending on those branch conditions, the function writes or reuses UWORD FFFF10FC (FFFF1054+0xA8).

The final clamp is explicit:

```text
0x6511E: R4 = U16[FFFF10FC]
0x65120: R5 = U16(R5)
0x65122: R4 = U16(R4)
0x65124: cmp/gt R4,R5
0x65126: if R5 > R4, branch is not taken
0x65128: otherwise R5 = R4
0x6512A: R0 = R5
0x6512C: U16[FFFF9858] = R0
```

Thus the final store is `U16[FFFF9858] = min(R5_branch_value, U16[FFFF10FC])`. The branch-dependent R5 value descends from the nonnegative UWORD values at FFFF9932/FFFF9936, with the status and ROM-threshold adjustments listed above. The local routine contains no subroutine calls; the remaining source questions are upstream writers/refresh paths of those input fields, not hidden callees inside sub_6502C.

## Relationship to the FFFF9878 query chain

WO65087 establishes the separate consumer-side calculation in sub_65174:

```text
base = max(0, U16[FFFF9858] - U16[ROM 0x942E](8) - 6)
ceiling = ROM[0x8405].bit0 ? 1000 : 800
if U8[FFFF361B].bit2 != 0: ceiling = 800
U16[FFFF992E] = min(base, ceiling)
```

At 0x65226, sub_65174 stores the capped UWORD to FFFF992E (corrected effective address; the older uncorrected index called it FFFF9946). The sub_20DCE block copy at 0x20F48 transfers UWORD FFFF992E to UWORD FFFF9878 at offset +0x18. Thus the newly identified FFFF9858 writer is the input to this capped-value chain:

```text
FFFF9932 / FFFF9936 + status/ROM limit path
              -> FFFF10FC / branch-selected R5
              -> sub_6502C@0x6512C writes FFFF9858
              -> sub_65174 subtracts 8 and 6, caps 800/1000
              -> FFFF992E at 0x65226
              -> sub_20DCE copy at 0x20F48
              -> FFFF9878
```

## Supersession and no-repeat

- WO65088: its bounded literal-root and first-memory-operand audit correctly found no writer within that method, but did not include the later GBR-relative direct store at 0x6512C. The general unresolved-immutability boundary is superseded; FFFF9858 has a direct writer.
- WO65116 / INDEX/function_gbr_map.tsv: reuse the function's GBR base identity at 0x65034; the pinned LST resolves its initial value directly from word_65136.
- WO65803 corrected xref: reuse the opcode-validated EA and access width at 0x6512C.
- WO65087 / WO65086: reuse the source-to-FFFF992E formula and the ceiling/override controls; do not repeat their clamp audit.
- WO65103 / WO65112: reuse the 0x20F48 snapshot transfer and FFFF361B override alias reconciliation.

No broad RAM census, shared index regeneration or calibration/XML modification was performed. No physical units or donor calibration semantics are assigned.

## Remaining boundary

1. Trace the upstream producers and refresh conditions of UWORD FFFF9932, UWORD FFFF9936 and UWORD FFFF10FC only through exact writer/transfer sites.
2. Determine whether those fields are updated before sub_6502C runs; this report does not establish their scheduler ordering or freshness.
3. Preserve FFFF9858 as an internal UWORD ceiling input. No RPM, load, temperature or other physical domain is proven.

**Disposition:** direct UWORD writer and local capped-state flow confirmed; upstream source fields, runtime ordering and physical meaning remain unresolved.
