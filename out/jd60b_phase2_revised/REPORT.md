# JD60B Phase 2 (revised) — architecture, record reconstruction and firmware analysis

Read-only investigation. The input was not modified. No tracked repository file was changed. Nothing was committed or pushed. Phase 0 and Phase 1 outputs were not modified.

- Date: 2026-12-15
- Repository HEAD before and after: `e429f5fb7bea4f97871b1e051158f742992eb8fe`
- Input: `E:\Nissan Consult\ReproProgramming\23701JD60B.bin`
- Size: 1,277,906 bytes
- SHA-256: `c3157a90658d04e7ca21210155a9dc99b9879a8e53b1fe716b431ceb2b272c14`
- MD5: `c9998f6d39ca1e40ec9e76209d0986b4`
- Both hashes were checked before the run and after the run. They match.

## 0. Answer to the final question

**`23701JD60B.bin` is a container that holds executable firmware, mixed with data.** It is not a plain flat image and not a calibration-only package.

- The payload of each record is a block of PowerPC big-endian code or data, with a 24-bit load address and a block length in its own header.
- The code is MPC5xx-family PowerPC code (SUPPORTED). The file contains an ETAS ERCOSEK V4Y runtime banner that names `MPC555` and the build date 21 Nov 2001 (CONFIRMED bytes, SUPPORTED reading).
- About two thirds of the blocks are code-like and the last fifth is data-like. So the file is a mixed code-and-data package, not pure code.
- The container is a set of addressed, checksummed blocks. That is the shape of a programming/download data set, but no download protocol was observed, so "programming package" stays a HYPOTHESIS.

The strongest defensible sentence: **a checksummed record container that carries an address-mapped PowerPC firmware image for an MPC5xx-family target, built with ETAS ERCOSEK V4Y, with code and data blocks in one address space.**

## 1. What changed against Phase 1

Phase 1 read the first 4 payload bytes as one 32-bit word `v` with a constant low byte `0x30`. Phase 2 shows that this word is two fields:

```
payload[0:3]  24-bit address A          (0x480000 .. 0x87C990)
payload[3]    block length L            (= record length - 12; 48 for 60-byte records)
payload[4:4+L]  block data (code or data)
payload[4+L:4+L+2]  2-byte block tail (role unknown)
```

Evidence (CONFIRMED):

- `payload[3] == record_length - 12` in 21,302 of 21,303 records. The only exception is record 0, the identifier record.
- `A[i+1] == A[i] + L[i]` in 21,242 of 21,302 steps (99.72 %). The other 60 steps are small padding or jumps to a new region.
- The 13 short records follow the same rule with their own lengths (17 to 44).
- 97.14 % of the code's own absolute addresses (2,274 of 2,341) fall inside the A span; 85.22 % fall inside a covered block.
- In the address image, 97.91 % of direct branch targets land in a covered, 4-aligned block.
- 97.3 % of code-like blocks start at a 4-aligned address; only 10.6 % of misaligned blocks are code-like.

So the Phase 1 "0x3000 step" is `48 << 8`: the address advances by the block length (48 bytes), and the low byte of the 32-bit word is that length.

## 2. Priority A — string provenance

All 13 requested strings are present in the ROM as exact ASCII bytes. No UTF-16 copy exists. Full table: `string_provenance.md`, `string_occurrences.tsv`.

| String | Offset | Record | Note |
|---|---|---|---|
| `ERCOSEK` | `0x5EADA` | 6463 | payload +40 |
| `V4Y` | `0x5EAE4` | 6463 | payload +50 |
| `0.1.16` | `0x5EAF1` | 6464 | payload +3 |
| `MPC555` | `0x5EAF8` | 6464 | payload +10 |
| `JD60B` | `0x3`, `0x137056`, `0x1378F5` | 0, 21236, 21273 | identifier + payloads |
| `4BEJD500` | `0x9`, `0x13703B` | 0, 21236 | identifier + payload |
| `23701JD60B` | `0x1378F0` | 21273 | payload +21 |
| `JD59C` | `0x137048` | 21236 | payload +25 |
| `26013` | `0x1B`, `0x137043` | 0, 21236 | identifier + payload |
| `3M0450103M04` | `0x5FF88` | 6552 | payload +40 |
| `10122581AA` | `0x5FFA4` | 6553 | payload +8 |
| `0CA3M04503M04500` | `0x10124F` | 17556 | payload +3 |
| `10160891AA` | `0x101260` | 17556 | payload +20 |

The banner ` ERCOSEK   V4Y ... 0.1.16 MPC555 (c)ETAS Nov 21 2001` runs across records 6463 and 6464. The bytes are in the binary; this is not external information. The reading "ETAS ERCOSEK V4Y runtime, MPC555 build target, 21 Nov 2001" is SUPPORTED.

Cross-file: only `23710BB45D.dat` contains `ERCOSEK` (1 hit at `0x130E0`). The other 18 DAT files contain none of the 13 strings.

## 3. Priority B — architecture

Tested with capstone 5.0.7 as an independent decoder, two candidates, plus a shuffled control with the same bytes.

| Metric | PowerPC (r9 image, phase 0) | PowerPC (r6 dense, phase 0) | SH-2 (r6) | Control (r1 words shuffled) |
|---|---|---|---|---|
| Common opcode % | 73.64 | 73.63 | n/a | 49.67 |
| `stwu r1` then `mflr r0` pairs | 1,123 | 1,108 | 0 | 4 |
| `addi r1,r1` then `blr` pairs | 1,119 | 1,093 | 0 | 4 |
| `blr` / `rts` count | 2,168 | 2,122 | 83 | 1,086 / 83 |
| Capstone rejected % | — | 14.25 | 27.66 | 37.94 |

- PowerPC phase test: phase 0 gives 73.6 % common opcodes and 1,123 prologue pairs; phases 1-3 give 40.6 / 23.6 / 25.7 % and 0 / 0 / 0 pairs.
- SH-2 gives 0 procedure-register save/restore pairs in every stream and matches the control on every count. SH-2 is REJECTED.
- The PowerPC instruction set is SUPPORTED. The MPC5xx family is SUPPORTED by the instruction set plus the `MPC555` banner. A specific variant (MPC555 versus MPC561/562) is HYPOTHESIS: only the banner text names it.

Details: `architecture_comparison.md`, `architecture_scorecard.tsv`, `architecture_disassembly/`.

## 4. Priority C — the ascending field

Full analysis: `address_mapping_hypotheses.md`, `ascending_field_analysis.tsv`, `addr24_examples.tsv`.

| Test | Result | Label |
|---|---|---|
| 32-bit word as a file offset | range 1.21 GB, file 1.28 MB | REJECTED |
| 32-bit word as a size | monotone increasing in 100 % of steps | REJECTED |
| 32-bit word as a 4 KiB page number | low 12 bits constant `0x030` | REJECTED |
| 32-bit word as one value with fixed low byte | low byte = record length − 12, 13 different values | REJECTED |
| Split into 24-bit address + 8-bit length | 21,302 of 21,303 records | CONFIRMED |
| Next address = address + length | 21,242 of 21,302 steps | CONFIRMED |
| Address is the block's load address | code references, alignment, branch targets | SUPPORTED |
| Address space base `0x480000` | no memory map found | OPEN |

## 5. Priority D — reconstruction

Eight candidates plus the address image. Full table: `reconstruction_comparison.tsv`, `reconstruction_methods.md`.

| ID | Rule | Size | Code score (prologue pairs) |
|---|---|---|---|
| r1 | payload as-is, 54 bytes | 1,149,606 | 497 |
| r2 | drop 4 address bytes, 50 bytes | 1,064,450 | 497 |
| r3 | 52 bytes (13 words) | 1,107,028 | 1,007 |
| r4 | remove the length byte, 53 bytes | 1,128,317 | 260 |
| r5 | all records, natural length | 1,150,088 | 6 |
| r6 | 48 bytes (drop address and tail) | 1,021,872 | 1,108 |
| r7 | field + payload, 58 bytes | 1,234,762 | 497 |
| r8 | sparse map at `v - min(v)` | map only | not decoded |
| **r9** | **address image at A, length L** | **4,180,452 span, 1,022,245 covered** | **1,123** |

- Every reconstructed byte is traceable: `reconstructed/traceability/*.tsv`; 4,000 random samples per rule match the input at 100.00 %.
- `r9_addr24_image.bin` gap bytes are `0x00` fill, not input bytes; `r9_addr24_gaps.tsv` lists all 59 gaps.
- The 2-byte block tail is not a CRC-16 or a 16-bit sum: 0 of 21,289 for CRC-16/CCITT (both seeds) and 16-bit sum over the block.

## 6. Priority E — disassembly and control flow

- 24 disassembly samples in `disassembly_samples/`, each with record index and file offset for its start and end.
- Sample content is normal PowerPC: `stwu r1,-8(r1)` / `mflr r0` / `stw r0,0xc(r1)` prologues, `beq`, `lis`+`addi` literal loads, `bl` calls, `addi r1,r1,8` / `blr` epilogues.
- Branch targets in the address image: 39,664 of 40,248 land in a covered block (98.55 %), 39,407 of those 4-aligned (97.91 %); 49 land in a gap; 535 outside the span.
- Control with shuffled displacements: 91.84 % in a block. The margin is modest because blocks are clustered; the field split and the address agreement are the stronger evidence.
- Branch targets cannot be fully validated without a memory map: 535 targets leave the span.

Details: `control_flow_assessment.md`, `branch_target_analysis.tsv`.

## 7. Priority F — cross-file

Full analysis: `family_relationship_assessment.md`, `cross_file_correlations.tsv`, `bb45d_overlap_runs.tsv`.

- All 19 DAT files are readable. 18 of them share the 37-byte identifier record and two 15-byte ASCII records (67 bytes), then stop matching the length/checksum rule at record 3.
- `23710BB45D.dat` differs: 1 valid record (37 bytes), then a 4-byte record. It contains `ERCOSEK` and shares 910 bytes of verbatim PowerPC code with JD60B (23 JD60B records with 32 or more matched bytes; 6 with the full 48-byte block; longest shared run 48 bytes).
- The other 18 DAT files share 0 of 69,905 sampled 16-byte windows each.
- Categories: same container family for the identifier block (SUPPORTED); same software family with BB45D (SUPPORTED); same processor architecture with BB45D (SUPPORTED); same application code or calibration (NOT ESTABLISHED); same revision (NO).

## 8. Exact commands, tool versions, exit codes

Run from the repository root `EL19A-`:

```
bash out/jd60b_phase2_revised/run_all.sh
```

The script runs these 14 commands in this order, each as `python out/jd60b_phase2_revised/<script>.py`:

| Script | Purpose | Exit | Seconds |
|---|---|---|---|
| `p2_strings.py` | string provenance, ROM and DAT | 0 | 0 |
| `p2_ascending.py` | ascending field, one row per record | 0 | 1 |
| `p2_reconstruct.py` | r1-r8 reconstructions and traceability | 0 | 3 |
| `p2_payload_tail.py` | block tail and length-byte tests | 0 | 1 |
| `p2_arch.py` | capstone scoring, PPC and SH-2 | 0 | 58 |
| `p2_disasm.py` | samples and branch rows | 0 | 3 |
| `p2_crossfile.py` | 19 DAT files | 0 | 1 |
| `p2_bb45d_overlap.py` | byte overlap with BB45D | 0 | 11 |
| `p2_summarize.py` | merge arch and branch into the comparison | 0 | 1 |
| `p2_addr_model.py` | branch targets against the 32-bit word model | 0 | 2 |
| `p2_codemap.py` | code/data map per 250 records | 0 | 0 |
| `p2_absolute_refs.py` | absolute addresses used by the code | 0 | 1 |
| `p2_addr24.py` | 24-bit address hypothesis A = v >> 8 | 0 | 0 |
| `p2_image24.py` | field split test and r9 address image | 0 | 7 |

Total 90 s. All exit codes 0. Console logs: `raw/logs/*.log`. Timings: `raw/timings.txt`. Environment: `raw/environment.txt` (Python 3.12.10, capstone 5.0.7, Windows-10-10.0.19045-SP0).

## 9. Deliverables

| Path | Content |
|---|---|
| `REPORT.md` | this report |
| `string_occurrences.tsv` | 17 rows: every hit with offset, record, payload position, context |
| `string_provenance.md` | per-string result, including absence |
| `string_cross_file_comparison.tsv` | 13 strings × 19 DAT files × 2 encodings |
| `architecture_comparison.md` | method, scorecard, phase test, idioms, verdicts |
| `architecture_scorecard.tsv` | 16 rows: 7 reconstructions + control × 2 architectures |
| `architecture_disassembly/` | per-reconstruction opcode and idiom summaries |
| `ascending_field_analysis.tsv` | 21,303 rows, one per record |
| `address_mapping_hypotheses.md` | field split, image, hypothesis status |
| `addr24_examples.tsv` | record, v, A, step |
| `reconstruction_comparison.tsv` | 8 rows with provenance, entropy, arch and branch columns |
| `reconstruction_methods.md` | rules, traceability, comparison |
| `reconstructed/` | r1-r7 binaries, r9 image, r8 map, `traceability/` |
| `r9_addr24_gaps.tsv` | 59 gap ranges |
| `code_data_map.tsv` | 86 blocks of 250 records |
| `disassembly_samples/` | 24 annotated capstone samples |
| `branch_target_analysis.tsv` | 570 branch rows from sampled windows |
| `control_flow_assessment.md` | branch statistics, limits, verdict |
| `cross_file_correlations.tsv` | 19 DAT files |
| `bb45d_overlap_runs.tsv` | 4,857 shared runs with content |
| `family_relationship_assessment.md` | six categories kept separate |
| `p2_*.py` | 14 reproducible scripts |
| `run_all.sh` | one-command reproduction |
| `raw/` | JSON results, logs, timings, environment |
| `MANIFEST.sha256` | SHA-256 of every deliverable |

## 10. What remains unknown

1. The meaning of the address base `0x480000` and of the 59 gaps (75.55 % of the span). The gap bytes are not in the file.
2. The 2-byte block tail. It is not a CRC-16 or a sum.
3. The 3,628 blocks that are not 4-aligned; 3,242 of them are not code-like.
4. The small padding residuals between some blocks.
5. The role of record 0 and of the 13 short records in the address scheme.
6. No reset vector, vector table, memory map or symbol table was identified.
7. Whether the container is used as a programming download. No protocol was observed.

## 11. Single most valuable next experiment

**Test the address image against a known MPC5xx memory map.** The image now has 21,302 blocks at named addresses in `0x480000`-`0x87C990`. The next step is to check the block addresses against the documented internal regions of the MPC555/561/562 (flash, internal SRAM, internal peripheral space) and against the absolute references the code makes. If the code's `lis`/`addi` addresses cluster in the internal RAM and peripheral ranges of one variant, the variant is identified and the base is explained. If they do not, the image is an external-memory layout and the base stays open.

This experiment is small: the address list already exists (`reconstructed/traceability/r9_addr24_trace.tsv`, `raw/absolute_refs.json`), and it needs only a documented memory map for comparison.

## 12. Acceptance check

| Criterion | Result |
|---|---|
| Every proposed string has an exact provenance result, including absence | yes, 13 of 13 |
| MPC5xx/PowerPC and SH-2 tested fairly | yes, same decoder, same streams, shuffled control |
| Scoring uses instruction and control-flow evidence | yes: ordered idiom pairs, phase sweep, branch targets |
| Ascending field exhaustively characterised | yes, 21,303 rows and a field split |
| At least five reconstruction methods compared | yes, eight plus the address image |
| Every reconstructed byte traceable | yes, 100.00 % on 4,000 samples per rule |
| Branch targets checked against reconstructed regions | yes, in the dense streams and in the address image |
| Cross-file categories kept separate | yes, six categories |
| Unknowns stated | yes, section 10 |
| Phase 3 not started | yes |
