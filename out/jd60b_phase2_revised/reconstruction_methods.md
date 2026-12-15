# Payload reconstruction methods — JD60B

Read-only. Data: `reconstruction_comparison.tsv`, `raw/reconstruction.json`, `reconstructed/`, `reconstructed/traceability/*.tsv`. Script: `p2_reconstruct.py`. Code map: `code_data_map.tsv` (`p2_codemap.py`).

## Common base

- A record is a length byte, 4 field bytes, a payload, 1 checksum byte.
- The body set is the 21,289 records of length 60 (field `15 f1 34 82`). The excluded set is record 0 (37 bytes, `JD60B` identifier) and the 13 short records (29-56 bytes), total 14 records.
- Every reconstruction writes a traceability table: one row per contiguous piece, with `stream_start`, `stream_length`, `record_index`, `source_file_offset`. **Every reconstructed byte maps to one file offset and one record index.**
- Provenance check: 4,000 random stream positions per rule are mapped back and compared with the input byte. All seven rules pass at 100.00 %.

## The seven candidates and the map

| ID | Rule | Records | Stream bytes | mod 4 | Segments | Provenance |
|---|---|---|---|---|---|---|
| `r1` | payload as-is, 54 bytes per record | 21,289 | 1,149,606 | 2 | 21,289 | 100 % |
| `r2` | drop the 4 ascending-word bytes: 50 bytes | 21,289 | 1,064,450 | 2 | 21,289 | 100 % |
| `r3` | payload[0:52]: 13 aligned words, last 2 bytes dropped | 21,289 | 1,107,028 | 0 | 21,289 | 100 % |
| `r4` | remove payload byte 3 (the constant `0x30`), 53 bytes | 21,289 | 1,128,317 | 1 | 42,578 | 100 % |
| `r5` | all records, natural payload length (includes 14 exceptions) | 21,303 | 1,150,088 | 0 | 21,303 | 100 % |
| `r6` | payload[4:52]: drop ascending word and last 2 bytes, 48 bytes | 21,289 | 1,021,872 | 0 | 21,289 | 100 % |
| `r7` | field + payload, 58 bytes | 21,289 | 1,234,762 | 2 | 21,289 | 100 % |
| `r8` | sparse address map: each payload at `v - min(v)` | 21,289 | span 1,069,719,552 | — | map only | not applicable |
| `r9` | address image: block `payload[4:4+L]` placed at `A = payload[0:3]`, `L = payload[3]` | 21,302 blocks | 4,180,452 span, 1,022,245 covered | block starts 4-aligned in 17,674 of 21,302 | 21,302 | 100 % |

`r8` has no `.bin`. A 1.07 GB image would be 99.9 % zero fill, and those zeros are not in the input. `r8_sparse_address_map.tsv` holds one row per record with record index, source offset, word and mapped offset. Overlaps: 0. Gaps: 21,288. Density 0.11 %.

## Per-candidate properties

| ID | Whole-stream entropy | Zero byte % | FF byte % | ASCII runs >= 6 | Longest ASCII run | 256-byte window classes (low / mixed / zero-fill / high-entropy) |
|---|---|---|---|---|---|---|
| r1 | 6.52 | 20.93 | 1.38 | 2,011 | 51 | 500 / 3,955 / 33 / 3 |
| r2 | 6.41 | 22.50 | 1.48 | 1,039 | 62 | 377 / 3,641 / 140 / 1 |
| r3 | 6.42 | 22.42 | 1.47 | 1,140 | 62 | 382 / 3,790 / 151 / 2 |
| r4 | 6.52 | 20.93 | 1.38 | 2,003 | 51 | 383 / 3,874 / 150 / 1 |
| r5 | 6.52 | 20.86 | 1.38 | 2,017 | 51 | 500 / 3,965 / 27 / 1 |
| r6 | 6.30 | 22.61 | 1.48 | 584 | 62 | 394 / 3,455 / 141 / 2 |
| r7 | 6.52 | 20.20 | 1.34 | 2,131 | 51 | 548 / 4,275 / 0 / 1 |

Window classes use 256-byte windows: zero-fill > 90 % zero, high-entropy >= 7.2 bits, low < 4.0 bits, else mixed.

## r9: the address image

`r9` is not a concatenation. It is the record set placed in the 24-bit address space that the records themselves name (`address_mapping_hypotheses.md`).

- Span `0x480000`-`0x87C9E4`, 4,180,452 bytes; 1,022,245 covered (24.45 %); 59 gaps (75.55 %); 0 overlaps.
- Gap bytes in `r9_addr24_image.bin` are `0x00` fill and are not input bytes. `r9_addr24_gaps.tsv` lists every gap. `reconstructed/traceability/r9_addr24_trace.tsv` maps every covered byte to its record and file offset.
- Decode at phase 0: 73.64 % common opcodes, 1,123 `stwu`+`mflr` pairs, 1,119 `addi r1`+`blr` pairs, 2,168 `blr`.
- 39,664 of 40,248 direct branch targets land in a covered block; 39,407 of those are 4-aligned; 49 land in a gap; 535 outside the span.

## Comparison of the code reading

From `architecture_comparison.md` (PowerPC phase 0, capstone 5.0.7):

| ID | Common opcode % | `stwu`+`mflr` pairs | `addi r1`+`blr` pairs | Code-like 256-byte windows % |
|---|---|---|---|---|
| r1 | 49.67 | 497 | 497 | 2.12 |
| r2 | 48.07 | 497 | 497 | — |
| r3 | 75.65 | 1,007 | 996 | 73.06 |
| r4 | 42.22 | 260 | 266 | — |
| r5 | 33.27 | 6 | 7 | — |
| **r6** | 73.63 | **1,108** | **1,093** | 71.29 |
| r7 | 46.25 | 497 | 497 | — |

## Findings

| Statement | Label | Basis |
|---|---|---|
| 48 code bytes per record (`r6`) and 52-byte chunks with 4 header bytes (`r3`) keep 4-byte alignment and give the only high idiom counts | SUPPORTED | 1,108/1,007 ordered pairs versus 497 in the misaligned rules and 4 in control |
| The 4 payload bytes before the code are the ascending word, not code | SUPPORTED | dropping them raises prologue pairs from 1,007 to 1,108 and common opcodes stay high |
| The last 2 payload bytes are not needed for the code | HYPOTHESIS | r6 scores slightly above r3; not proven to be data |
| The payload holds 48 code bytes after a 4-byte word only | HYPOTHESIS | r3 shows that 52-byte chunks work too; the 2 trailing bytes are unexplained |
| The constant `0x30` byte is a type marker | REJECTED | it is the low byte of the ascending word (`address_mapping_hypotheses.md`); removing it (r4) lowers the code score |
| The record tail 2 bytes at payload[52:54] are a CRC-16 or sum over the 48 bytes | REJECTED | 0 of 21,289 for CRC-16/CCITT (both seeds), 16-bit sum; 1-2 hits for other ranges, chance level (`raw/payload_tail_tests.json`) |
| All records belong to one continuous flat image | REJECTED | the last fifth is data-like (9-13 % code-like windows) and the address field spaces records 0x3000 apart |
| The 14 exceptional records should be included in a code stream | REJECTED for code | r5 (all records) gives 6 prologue pairs; the exceptions break alignment |

## Boundaries inside the stream (r6, per-record map in `code_data_map.tsv`)

- Records 0-17,250: mostly code-like (60 of 86 blocks of 250 records are >= 70 % code-like).
- Records 17,255-21,289: data-like (>= 20 blocks < 30 %), with 0-25 % code-like per block.
- Local non-code blocks: 5,501-6,500 (ERCOSEK banner and string block: 8 % and 3 %), 7,003-7,252, 15,254-15,503.
- The 20-bucket profile in `architecture_comparison.md` shows the same shape: high, dip at bucket 5, high until bucket 15, then low.

These boundaries are heuristic ("code-like"), built from opcode statistics only.
