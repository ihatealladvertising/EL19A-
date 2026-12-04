# EL19A query-source provenance — UWORD FFFF9878

**Status:** Query reader, snapshot source and direct producer path are reconciled. The upstream origin of FFFF9858 and runtime freshness of the snapshot remain unresolved.

## Pinned target

- ROM: VERSA f501.bin, FID 8CMCKRN5, SH7058
- ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a
- Annotated V16 LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
- Corrected effective-address xref: EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv (blob 2e7771338842e6700874ca00bfafea5fe8f1ceee)

## Consumers of FFFF9878

Two distinct paths consume the same UWORD snapshot field:

1. **Lookup query at 0x6F66A in sub_6F5E8.** R6=FFFF9860; `mov.w @(h'18,r6),r0` reads UWORD FFFF9878. The value is passed as the query to `sub_22F80` with table 0x10A34 and axis 0x109B4 at 0x6F674.
2. **Conditional source for FFFF278C at 0x6EACC in sub_6EAAC.** R6=FFFF9860; the same word is read only when UBYTE FFFF362F.bit3 is set and `sub_228F0(0x5C)` returns zero. The resulting UWORD is written to FFFF278C at 0x6EAD4.

### Effective-address correction

The instruction at both PCs is `mov.w @(h'18,r6),r0`, opcode 0x856C. Its encoded displacement is 0x0C; MOV.W scales that encoded displacement once to byte offset 0x18. The listing's `h'18` annotation is already the effective byte offset. Therefore:

```text
R6 = FFFF9860
EA  = FFFF9860 + 0x18 = FFFF9878
```

WO65803's corrected xref confirms `corrected_ea=FFFF9878` at both 0x6F66A and 0x6EACC. Do not apply another ×2 to the displayed annotation. The alternative FFFF9890 interpretation was an erroneous second scaling and is superseded.

## Snapshot source: FFFF992E -> FFFF9878

At 0x20F48, sub_20DCE copies 0xB6 bytes from FFFF9916 to FFFF9860. The destination FFFF9878 is offset +0x18 within that block; the corresponding source word is therefore FFFF9916+0x18 = FFFF992E:

```text
U16[FFFF9860 + 0x18] <- U16[FFFF9916 + 0x18]
U16[FFFF9878]        <- U16[FFFF992E]
```

This is a word-preserving field transfer inside the established block copy. It proves the source mapping, not that the copy always precedes every reader; no global producer/snapshot/consumer scheduling or freshness guarantee is established.

## Direct source writer: sub_65174 at 0x65226

The corrected xref row for PC 0x65226 is:

- Function: sub_65174
- Instruction: `mov.w r0, @(h'18,r13)`
- Raw opcode: 0x81DC
- Base: R13=FFFF9916
- Corrected EA: FFFF992E
- Width: UWORD
- Corrected-xref status: opcode validation PASS_ROM_OPCODE; `corrected_double_scale` (the historical FFFF9946 address had one extra ×2 applied).

The corrected address is `FFFF9916 + 0x18 = FFFF992E`. The prior address in the uncorrected `address` column, FFFF9946, is not the destination of this instruction. The WO65803 `corrected_ea` field is authoritative for this instruction.

## Raw value expression written to FFFF992E

WO65087 traces the immediate sub_65174 calculation before the store:

1. Read UWORD FFFF9858.
2. Subtract UWORD ROM[0x942E], whose pinned value is 8.
3. Subtract a further 6.
4. Clamp the result to zero if the signed subtraction becomes negative.
5. Cap the nonnegative result to the selected ceiling, 800 (0x0320) or 1000 (0x03E8).
6. Store the capped UWORD at 0x65226 -> FFFF992E.

The resulting stored expression is:

```text
base = max(0, U16[FFFF9858] - U16[ROM 0x942E] - 6)
ceiling = (ROM[0x8405].bit0 != 0) ? 1000 : 800
if U8[FFFF361B].bit2 != 0:
    ceiling = 800
U16[FFFF992E] = min(base, ceiling)
```

WO65086 records the sub_65174 override as FFFF35C8+0x53.bit2. That is byte FFFF361B.bit2. WO65112 reconciles the sibling expression FFFF3616+5 as the same byte, not a separate flag. Preserve that byte identity; do not count the two expressions as independent state.

The subsequent `×727 ÷ 800` operation at 0x65228–0x65230 is downstream of the FFFF992E store. It is a separate scaled result; it does not alter the raw capped word written to FFFF992E.

## FFFF9858 boundary

WO65088's direct literal-root audit and bounded first-memory-operand review did not establish a direct UWORD writer or common source for FFFF9858. WO65103's enumerated state-copy edges also do not include FFFF9858 as a literal destination. The receive-parser has a dynamic accepted destination range that includes this address, but no evidence shows an actual packet targeting FFFF9858. Therefore:

- FFFF9858 remains a source-producer gap within the reviewed direct/literal/copy scope.
- This is not an immutability claim or proof that runtime writes cannot reach it.
- No counter identity, physical quantity, or engineering unit is assigned.

## Reconciliation of the false intermediate address claims

- The two reads at 0x6F66A and 0x6EACC resolve to FFFF9878, not FFFF9890.
- The store at 0x65226 resolves to FFFF992E, not FFFF9946.
- The correct source/snapshot chain is FFFF992E -> FFFF9878 at copy PC 0x20F48.
- The previous FFFF9890 and FFFF9946 hypotheses came from a second scaling of already-scaled offsets; this report supersedes them.

## Reused evidence / no-repeat

- WO65087: sub_65174 source expression, 1000/800 ceiling, 0x8405.bit0 selection, FFFF361B override, and following ×727/800 operation.
- WO65086: twelve-reader 0x8405.bit0 classification and shared 1000/800 pair; the two textual override expressions resolve to FFFF361B.
- WO65088: bounded FFFF9858 producer audit and unresolved source boundary.
- WO65103: sub_20DCE block-copy bases, length and accepted receive-parser destination range.
- WO65112: reconciliation of the two 1000/800 override aliases.
- WO65803 corrected xref: opcode-validated corrected EAs for 0x6F66A, 0x6EACC and 0x65226.
- FFFF28F8 and FFFF278A/278C provenance reports: the two consumer contracts for FFFF9878.

No broad RAM census was repeated. No axis names, donor conversions, physical units, XML objects or production calibration definitions were promoted.

## Remaining boundary

1. Trace the producer/source class of UWORD FFFF9858 using a specific new writer/transfer discriminator; do not repeat WO65088's completed direct-literal review.
2. Establish callback/snapshot timing only if needed to determine when the FFFF992E value becomes visible at FFFF9878.
3. Keep the table-query domain and the conditional FFFF278C selector role as raw UWORD state until target-side physical meaning is independently established.

**Disposition:** UWORD FFFF992E source expression and FFFF9878 snapshot relation confirmed; FFFF9858 upstream producer and runtime freshness unresolved.
