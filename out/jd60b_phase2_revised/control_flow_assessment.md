# Control-flow assessment — JD60B

Read-only. Data: `branch_target_analysis.tsv` (570 branch rows from sampled windows), `raw/branch.json`, `raw/address_model_branch.json`, `disassembly_samples/` (24 files), `architecture_disassembly/`. Scripts: `p2_disasm.py`, `p2_addr_model.py`. Decoder: capstone 5.0.7; branch targets computed from the instruction encoding in `p2_disasm.py`.

## Disassembly samples

24 text files: `r3_words52`, `r6_no_addr_no_tail48`, `r1_payload54`, each in PowerPC and SH-2, each at four positions (start, quarter, middle, three-quarter), 512 bytes each.

Every file header gives the stream offset, the record index and the file offset at the start and at the end of the sample, from the traceability map. Example (`r6_no_addr_no_tail48`, PowerPC, stream 510,936, source record 10647 at file offset 638784):

```
0007CBEC  4e800020  blr
0007CBF0  9421fff8  stwu      r1, -8(r1)
0007CBF4  7c0802a6  mflr      r0
0007CBF8  9001000c  stw       r0, 0xc(r1)
0007CBFC  898d9c3a  lbz       r12, -0x63c6(r13)
0007CC00  2c0c0000  cmpwi     r12, 0
0007CC04  4182005c  beq       0x7cc60
...
0007CC14  3c60004c  lis       r3, 0x4c
0007CC18  386365ec  addi      r3, r3, 0x65ec
0007CC20  4bfd1801  bl        0x4e420
```

The sequence is a normal PowerPC function prologue, conditional branch, literal load with `lis`/`addi` and a `bl` call. The SH-2 samples of the same bytes decode to no matching idioms (`architecture_comparison.md`: 0 procedure-register pairs).

## Branch target analysis, whole stream

| Stream | Arch | Direct branches | Target inside stream | Inside % | Inside 4-aligned % | Target word not opcode 0 % |
|---|---|---|---|---|---|---|
| r6 | PPC | 40,247 | 38,950 | 96.78 | 100.00 | 96.54 |
| r3 | PPC | 45,709 | 39,193 | 85.74 | 100.00 | 85.32 |
| r1 | PPC | 24,940 | 20,920 | 83.88 | 100.00 | — |
| r6 | SH-2 | 45,772 | 45,749 | 99.95 | 20.73 (2-aligned: 99.95) | — |
| control (r1 words shuffled) | PPC | 24,940 | 20,368 | 81.68 | — | — |
| r9 address image | PPC | 40,248 | 39,664 in a covered block (39,407 of them 4-aligned) | 98.55 | 97.91 | — |

Interpretation and limits:

- PowerPC direct branches are word-aligned by construction (`LI` and `BD` carry the low 2 bits as zero, or the target is absolute). So "inside and 4-aligned" is expected for both real and random words; it is not a discriminator.
- "Inside %" of PPC is 83.9-96.8 % on the reconstructions and 81.7 % on the shuffled control. It is NOT a discriminator either: in a dense stream most nearby displacements land inside the buffer.
- SH-2 gives 99.95 % inside for real data and 99.90 % for control: the 12-bit displacement is always short. Not a discriminator.
- The decoded instructions in the samples do support the PowerPC reading (ordered prologue/epilogue idioms, `bl` call followed by return). The control has 4 such pairs, r6 has 1,108.

## Targets outside the stream

- r6 PPC: 1,297 of 40,247 direct branches (3.22 %) point outside the 1,021,872-byte stream.
- r3 PPC: 6,516 of 45,709 (14.26 %).
- These cannot be resolved in a dense reconstruction: an absolute target (`AA` = 1) must be compared with an address map, and there is no accepted map.
- No target lands in a "gap" of a reconstruction, because the dense reconstructions have no gaps. That is a property of the method, not of the data. The real placement (if `v` is an address) has 12 KiB slots with 48 used bytes; a dense stream cannot test that.

## Target against the address model of `v`

Tested in `address_mapping_hypotheses.md` (H-A9). Branch targets fall in the 48-byte blocks 37.23 % of the time; the shuffled-displacement control gives 37.30 %. Result: **NOT SUPPORTED as evidence** for `v` as load address. The 0.39 % chance rate of a uniform displacement is also not the right null, because displacements are local.

## Per-branch rows in `branch_target_analysis.tsv`

570 rows: the direct branches inside four 512-byte windows (start, quarter, middle, three-quarter) of each of the three decoded streams and both architectures. Columns: reconstruction, arch, branch stream offset and hex, instruction hex, kind (`b`, `bl`, `bc`, `bcl`, `bra`, `bsr`, `bt/bf`), target stream offset and hex, target in stream, target aligned, target record index, target file offset, source record index.

## Verdict

| Statement | Label |
|---|---|
| The payload decodes to coherent PowerPC instruction sequences with normal function prologues, epilogues and calls | SUPPORTED |
| Branch target addresses can be validated against a real memory map | NOT DONE — no accepted map; dense branch-inside tests are not discriminative |
| An instruction stream is present with 4-byte alignment at phase 0 | SUPPORTED |
| The stream is one contiguous executable image | REJECTED — code and data are mixed; the record set is a set of blocks at named addresses, not one flat stream |
| The record set forms an address-ordered image (r9) | SUPPORTED — 39,664 of 40,248 branch targets land in covered blocks, 39,407 of them 4-aligned; 49 land in a gap, 535 outside the span |
| `v` is the load address of the payloads | REJECTED — long-range branch targets land in `v`-blocks at the chance rate (0.33 % versus 0.39 %); the code's own absolute pointers are in `0x00xxxxxx` |
| The code uses its own small address space near `0x00000000` | SUPPORTED — 98.04 % of 2,341 absolute references are below 16 MiB |
