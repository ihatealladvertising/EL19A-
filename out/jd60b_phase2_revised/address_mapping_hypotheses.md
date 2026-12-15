# Ascending field and address hypotheses — JD60B

Read-only. Data: `ascending_field_analysis.tsv` (21,303 rows), `addr24_examples.tsv`, `r9_addr24_gaps.tsv`, `raw/ascending.json`, `raw/addr24.json`, `raw/image24.json`, `raw/absolute_refs.json`. Scripts: `p2_ascending.py`, `p2_addr24.py`, `p2_image24.py`, `p2_absolute_refs.py`.

## Headline: the first 4 payload bytes are two fields, not one

Phase 1 read payload bytes 0-3 as one big-endian 32-bit word `v`. Phase 2 splits them:

| Bytes | Width | Field | Value |
|---|---|---|---|
| payload[0:3] | 24-bit big-endian | **A** | address in a 24-bit space, `0x480000` to `0x87C990` |
| payload[3] | 8-bit | **L** | block length = record length − 12 (48 for all 60-byte records) |
| payload[4:4+L] | L bytes | block data | code or data |
| payload[4+L:4+L+2] | 2 bytes | block tail | unknown |

`v` from Phase 1 is `(A << 8) | L`. The Phase 1 "constant `0x30`" is `L = 48` for the 60-byte records; the 13 short records have other values.

### Evidence for the split (CONFIRMED)

1. **L matches the record length.** `payload[3] == total_length - 12` in 21,302 of 21,303 records. The only exception is record 0 (37-byte identifier; its byte 3 is ASCII). Short records follow the same rule: len 29 → L 17, len 30 → 18, len 40 → 28, len 44 → 32, len 54 → 42, len 56 → 44.
2. **The payload length matches.** `payload_len == L + 6` in 21,302 of 21,303 records; the 2 tail bytes are present in all 21,302 blocks.
3. **The next address is the current address plus the block length.** `A[i+1] == A[i] + L[i]` in 21,242 of 21,302 steps (99.72 %). The 60 steps that differ are small padding (residual +1 ×14, +2 ×6, +16 ×6, +4 ×4, +12 ×2, +3 ×2, +13 ×1) or larger jumps to a new region (`+210,099`, `+236`, `+960`, `+1,008`, `+3,744`, `+211,828`, `+2,662,780`).
4. **No duplicate address.** 21,302 distinct A values.
5. **Fallback check of the alternative.** Any other split of the 4 bytes (for example 32-bit value with a constant low byte) cannot explain why the low byte equals the record's own length − 12 in 21,302 records including 13 different lengths.

### The image built from A (r9, SUPPORTED)

Every block placed at its own A:

| Property | Value |
|---|---|
| Address range | `0x480000` to `0x87C9E4` |
| Span | 4,180,452 bytes |
| Covered bytes | 1,022,245 (24.45 %) |
| Overlaps | 0 |
| Gaps | 59 gaps, 3,158,207 bytes (75.55 %) |
| Largest gaps | `0x5B5EA4` 2,662,748 bytes; `0x54C48C` 211,828; `0x4CCB51` 210,099; `0x86C97E` 65,218; `0x500690` 3,696 |
| Traceability | `reconstructed/traceability/r9_addr24_trace.tsv`, one row per block: address, length, record index, source offset, 2-byte tail |
| Image | `reconstructed/r9_addr24_image.bin` (gap bytes are 0x00 fill, NOT input bytes) |

### Cross-checks that the A space is real

**Code's own absolute addresses** (`p2_absolute_refs.py`, r6 decoding, 2,341 `lis`+`addi` and absolute-branch addresses):

| Test | Result |
|---|---|
| Inside the A span `0x480000`-`0x87C990` | 2,274 of 2,341 = 97.14 % |
| Inside a covered block | 1,995 of 2,341 = 85.22 % |
| Chance block coverage of the span | 24.45 % |
| Inside the full 32-bit word range `v` (Phase 1 test) | 0 |

Example: `lis r3,0x4c` ; `addi r3,r3,0x65ec` → `0x4C65EC`, which is inside a block. So the code's own pointers use the same 24-bit space as A. This is two independent parts of the file agreeing (instruction immediates and record headers).

**Block alignment against code-like content** (`p2_codemap.py` definition, >= 10 of 12 words in the common opcode set):

| Block class | 4-aligned A | Misaligned A | Total |
|---|---|---|---|
| Code-like | 13,943 | 386 (2.7 %) | 14,329 |
| Not code-like | 3,731 | 3,242 | 6,973 |
| Total | 17,674 | 3,628 | 21,302 |

`P(code-like | 4-aligned) = 78.9 %`; `P(code-like | misaligned) = 10.6 %`. The instruction-alignment requirement of the processor holds for the code-like blocks in the A space.

**Branch targets in the image space** (`p2_image24.py`, branches only from block words aligned at A):

| Measure | Count | % of 40,248 |
|---|---|---|
| Direct branches | 40,248 | 100 |
| Target inside the image span | 39,713 | 98.67 |
| Target in a covered block | 39,664 | 98.55 |
| Target in a block and 4-aligned | 39,407 | 97.91 |
| Target in a gap | 49 | 0.12 |
| Target outside the span | 535 | 1.33 |
| Control: shuffled displacements, in a block | 36,965 | 91.84 |

The gap and outside targets are the branches the reconstruction cannot resolve. The shuffled control stays high (91.84 %) because blocks are clustered in long contiguous runs; so the 98.55 % versus 91.84 % margin is real but modest and is not the main evidence. The strong evidence is the field split, the 97 % address agreement and the alignment/code correlation.

## Status of the Phase 1 hypotheses, corrected

| Phase 1 hypothesis on the 32-bit word | Status now |
|---|---|
| v is an absolute file offset | REJECTED (v and A both exceed the file size) |
| v is a region size | REJECTED (v is monotone increasing) |
| v is a 4 KiB page number | REJECTED (low 12 bits constant `0x030`; reason now known: the low byte is L and the next 8 bits belong to A) |
| v is one 32-bit value with a fixed low byte | REJECTED (low byte = record length − 12, 21,302 records, 13 different values) |
| v spans a 24-bit address space with 12 KiB "windows" | Rewritten: A steps by 48 bytes (L), not by 0x3000; the "0x3000 step" in v is `48 << 8` |
| v is a load address in the code's space | **SUPPORTED** for A (97.14 % of the code's absolute references fall in the A span; 97.91 % of branch targets land in covered, 4-aligned blocks) |
| A is the load address of the block `payload[4:4+L]` | **SUPPORTED** (A_next = A + L in 99.72 % of steps; phase-0 decode at A is the best of all tests) |
| The code is PowerPC | SUPPORTED (`architecture_comparison.md`) |

## Phase-0 decode of the image (r9)

| Phase | Words on covered bytes | Common opcode % | `stwu`+`mflr` pairs | `addi r1`+`blr` pairs | `blr` |
|---|---|---|---|---|---|
| **0** | 255,535 | **73.64** | **1,123** | **1,119** | 2,168 |
| 1 | 255,511 | 40.61 | 0 | 0 | 0 |
| 2 | 255,514 | 23.56 | 0 | 0 | 0 |
| 3 | 255,505 | 25.72 | 0 | 0 | 0 |

SH-2 on the image: `sts.l pr,@-r15` + `add` pairs 0; `lds.l`+`rts` pairs 0.

The image layout scores slightly above the dense r6 layout (1,123 versus 1,108 prologue pairs, 1,119 versus 1,093 epilogue pairs) and it puts each record at its own address with its own length.

## What remains open

1. The meaning of the base `0x480000` and of the 59 gaps (75.55 % of the span). The file does not contain the gap bytes.
2. The 2-byte tail after each block. CRC-16 and 16-bit sum tests over the block fail at 0 % (Phase 2 `p2_payload_tail.py`, run over payload[52:54] for 60-byte records). Its role is unknown.
3. The 3,628 misaligned blocks: 3,242 of them are not code-like, so they look like data. Why data blocks are unaligned is open.
4. The small padding residuals (+1, +2, ...) between some blocks: not stored.
5. What record 0 is: its bytes 0-3 are `60 42 11 ...` — the "A" field value `0x363042` is ASCII `60B`, so record 0 is not a block in this scheme; it is the identifier record.
6. No memory map, vector table or reset entry was identified in the image in this phase.
