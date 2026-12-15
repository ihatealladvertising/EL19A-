# Architecture comparison — JD60B

Read-only. Data: `architecture_scorecard.tsv`, `raw/arch.json`, `architecture_disassembly/*_opcode_summary.txt`. Script: `p2_arch.py` (capstone 5.0.7).

## Method

Every reconstruction candidate (`r1`-`r7`, see `reconstruction_methods.md`) is decoded with capstone as:

- **Candidate 1: PowerPC big-endian, 32-bit** (the instruction set of the MPC5xx family: MPC555, MPC561, MPC562).
- **Candidate 2: SH-2 big-endian** (the instruction set of the SH7058 family).
- **Control:** the r1 bytes with the 4-byte words shuffled, same decoder, same metrics.

Branch targets are computed from the instruction encoding in this script, not taken from the disassembler text: PowerPC `b/bl` (opcode 18, 26-bit `LI`, `AA` bit) and `bc/bcl` (opcode 16, 16-bit `BD`, `AA` bit); SH-2 `bra/bsr` (12-bit displacement), `bt/bf` (8-bit displacement).

The decoder restarts at the next word after a rejected instruction, so an illegal word does not truncate the count. Capstone stops its own disassembly at the first bad word; the loop handles that.

## Scorecard (phase 0, whole stream)

| Reconstruction | Arch | Words | Rejected % | Common opcode % | `stwu`+`mflr` pairs | `addi r1`+`blr` pairs | `blr` / 1000 | Branch targets inside stream % |
|---|---|---|---|---|---|---|---|---|
| r1 54-byte concat | PPC | 287,401 | 37.94 | 49.67 | 497 | 497 | 3.78 | 83.88 |
| r2 50-byte no address | PPC | 266,112 | 39.33 | 48.07 | 497 | 497 | 4.08 | 93.72 |
| r3 52-byte words | PPC | 276,757 | 15.20 | 75.65 | 1,007 | 996 | 7.67 | 85.74 |
| r4 53-byte no 0x30 byte | PPC | 282,079 | 36.55 | 42.22 | 260 | 266 | 1.87 | 77.68 |
| r5 all records | PPC | 287,522 | 35.20 | 33.27 | 6 | 7 | 0.05 | 52.98 |
| **r6 48-byte no address, no tail** | PPC | 255,468 | 14.25 | 73.63 | **1,108** | **1,093** | 8.31 | 96.78 |
| r7 field+payload 58-byte | PPC | 308,690 | 38.73 | 46.25 | 497 | 497 | 3.52 | 84.37 |
| control (r1 words shuffled) | PPC | 287,401 | 37.94 | 49.67 | **4** | **4** | 3.78 | 81.68 |
| r6 | SH-2 | 510,936 | 27.66 | n/a | 0 | 0 | 0.14 | 99.95 |
| r3 | SH-2 | 553,514 | 27.30 | n/a | 0 | 0 | 0.15 | 99.96 |
| control (r1 words shuffled) | SH-2 | 574,802 | 26.92 | n/a | 0 | 0 | 0.14 | 99.90 |

"Common opcode" = top 6 bits in {14-23, 31-47}, the same set as Phase 1. Random baseline measured in Phase 1: 42.74 %.

## PowerPC phase test (4-byte alignment)

The r6 stream at all four byte phases:

| Phase | Common opcode % | `stwu`+`mflr` pairs |
|---|---|---|
| **0** | **73.63** | **1,108** |
| 1 | 39.95 | 0 |
| 2 | 22.98 | 1 |
| 3 | 27.00 | 14 |

The r3 stream gives the same shape: 75.65 % at phase 0, 40.28 / 24.21 / 24.92 at phases 1-3; prologue pairs 1,007 at phase 0, 0 / 1 / 12 at phases 1-3.

## PowerPC idiom counts in r6 (255,468 words)

| Idiom | Count | Per 1000 words | Control count |
|---|---|---|---|
| `stwu r1,-N(r1)` | 1,260 | 4.93 | 632 |
| `mflr r0` | 1,189 | 4.65 | 588 |
| `stw r0,N(r1)` | 1,287 | 5.04 | 640 |
| `addi r1,r1,N` | 1,255 | 4.91 | 627 |
| `blr` (`4e800020`) | 2,122 | 8.31 | 1,086 |
| `stwu r1` immediately followed by `mflr r0` | **1,108** | **4.34** | **4** |
| `addi r1,r1` immediately followed by `blr` | **1,093** | **4.28** | **4** |

The two adjacency counts separate real code from chance by about 270 times. Single instructions do not: `blr` occurs 1,086 times in the shuffled control because the 4-byte pattern `4e800020` exists in the byte pool. The ordered pair `stwu …` then `mflr …` occurs 4 times in the control and 1,108 times in r6.

## SH-2 result

| Metric | r6 | r3 | control |
|---|---|---|---|
| Capstone rejected % | 27.66 | 27.30 | 26.92 |
| `sts.l pr,@-r15` (0x4F22) | 0 | 0 | 1 |
| `lds.l @r15+,pr` (0x4F26) | 0 | 0 | 0 |
| `sts` then `add #imm,r15` pair | 0 | 0 | 0 |
| `lds` then `rts` pair | 0 | 0 | 0 |
| `rts` (0x000B) | 83 | 83 | 83 |
| `nop` (0x0009) | 314 | 314 | 314 |

The SH-2 scores equal the shuffled control. SH-2 procedure save/restore pairs occur 0 times. SH-2 is REJECTED as a candidate for these payloads.

## Code/data split inside the stream (r6, "code-like" = 80 % or more words in the common opcode set per 256 bytes)

- Whole stream: 71.29 % of 3,991 256-byte windows pass this test in r6 (73.06 % in r3; 2.12 % in r1, where the byte stream is misaligned).
- Thirds: 82.03 % / 91.43 % / 42.86 %.
- 20-bucket profile (%): 94, 99, 95, 96, 82, 24, 77, 92, 93, 98, 89, 97, 87, 86, 74, 89, 25, 9, 13, 11.
- Per-record map (`code_data_map.tsv`): 60 of 86 blocks of 250 records have 70 % or more code-like records; 20 blocks have fewer than 30 %; 6 are between.
- Code-like text: records 0-17,250 with local dips (blocks 5,501-6,500; 7,003-7,252; 15,254-15,503).
- Data-like text: records 17,255-21,289, plus blocks 5,501-6,500 and 15,254-15,503.

The ETAS banner sits at records 6463-6464, inside the 5,501-6,500 dip (8 % code-like blocks). The part-style strings at records 6552-6553 and 17556 are also in low-code blocks.

## Conclusions (labels)

| Statement | Label | Basis |
|---|---|---|
| The payload bytes decode as PowerPC big-endian 32-bit at 4-byte phase 0 | SUPPORTED | phase sweep, 1,108/1,093 ordered idiom pairs versus 4/4 in control |
| The code is MPC5xx-family code | SUPPORTED | PowerPC instruction set + `MPC555` in the ERCOSEK banner; not proven by the instruction set alone |
| The payload bytes are SH-2 code | REJECTED | all SH-2 idiom counts at or below control |
| A specific variant (MPC555, MPC561, MPC562) is identified | HYPOTHESIS | only the banner text names MPC555 |
| r6 (48 code bytes per record) is the best code layout | SUPPORTED | highest idiom counts and phase-0 alignment of all rules |
| The payload is an instruction stream mixed with data | SUPPORTED | 82-91 % code-like windows in the first two thirds, 9-13 % in the last fifth |

## Address-ordered image r9 (blocks at A = payload[0:3], length L = payload[3])

The image has 1,022,245 covered bytes in a 4,180,452-byte span (24.45 %). Decoding the covered words at the block-aligned phase gives the same architecture answer, slightly stronger than the dense r6 stream:

| Phase | Words | Common opcode % | `stwu`+`mflr` pairs | `addi r1`+`blr` pairs | `blr` |
|---|---|---|---|---|---|
| **0** | 255,535 | **73.64** | **1,123** | **1,119** | 2,168 |
| 1 | 255,511 | 40.61 | 0 | 0 | 0 |
| 2 | 255,514 | 23.56 | 0 | 0 | 0 |
| 3 | 255,505 | 25.72 | 0 | 0 | 0 |

SH-2 on the image: 0 `sts.l pr,@-r15` + `add` pairs, 0 `lds.l`+`rts` pairs.

Block alignment against content: of 14,329 code-like blocks, 13,943 (97.3 %) start at a 4-aligned address; of 6,973 non-code-like blocks, 3,242 (46.5 %) are misaligned. `P(code-like | aligned) = 78.9 %`, `P(code-like | misaligned) = 10.6 %`. The processor's 4-byte instruction alignment holds for the code-like blocks in the address space.

Still not claimed: a full disassembly, a complete memory map, a reset vector, or an application identity.
