# JD60B — Phase 3: MPC5xx memory-map identification

Read-only investigation. The input was not modified. No tracked repository file was changed.
Phase 0, Phase 1 and Phase 2 outputs were not modified. Nothing was committed or pushed.

- Date: 2026-12-15
- Repository HEAD before and after: `e429f5fb7bea4f97871b1e051158f742992eb8fe`
- Input: `E:\Nissan Consult\ReproProgramming\23701JD60B.bin`
- Size: 1,277,906 bytes
- SHA-256: `c3157a90658d04e7ca21210155a9dc99b9879a8e53b1fe716b431ceb2b272c14`
  (checked on every run by `p3_lib.load_rom`)
- Phase 2 manifest: 116 of 116 files OK, before and after the run
- New output tree: `out/jd60b_phase3_memmap/`

All labels in this report are one of: CONFIRMED, SUPPORTED, HYPOTHESIS, REJECTED, OPEN.

## 0. Answers to the four questions

| # | Question | Answer | Label |
|---|---|---|---|
| 1 | What is the base address `0x480000`? | `0x480000` = `0x00400000` + `0x080000`. It is not the start of any implemented internal region in the MPC555 or MPC561/MPC562 map. It is the lowest block address of the image, inside the flash-allocated window (offset `0x080000`–`0x1B5EA4`, below 2 MB). That window is defined to map to external memory when on-chip flash is disabled (FLEN=0, the reset default). The rest of the image (`0x840000`–`0x87C9E4`) is outside the 4-Mbyte internal block and can only be external memory. So the image is linked to run from external memory. | arithmetic CONFIRMED; external-memory reading SUPPORTED; why the image starts at offset `0x080000` and which chip select: OPEN |
| 2 | Which MPC5xx variant? | The code's own RAM accesses require the CALRAM map (32 KB at `0x3F8000`–`0x3FFFFF`): 7 references from valid code blocks write/clear/limit in `0x3F8800`–`0x3F8BB8`, which is **reserved** on the MPC555 (its SRAM starts at `0x3F9800`). Therefore MPC555 is rejected as the physical memory map. The map is the MPC561/MPC562 (also MPC563/MPC564) map. MPC561 versus MPC562 cannot be separated: their maps are the same, and no reference points to the MPC562-only BBC/DECRAM regions (`0x2F8000`, `0x2FA000`). The banner `MPC555` is the declared build target, not the silicon map. | MPC555 map REJECTED; MPC561/MPC562 map SUPPORTED; MPC561 vs MPC562 OPEN |
| 3 | Do the absolute references match documented internal regions? | Yes. With the internal block at `0x00400000` (IMMR[ISB]=001), 259 of 2,341 references land in regions the MPC561/MPC562 map marks implemented (241 from valid code blocks): USIU 63, MIOS14 90, CALRAM 43, TPU3 33, QSMCM 8, PPM 13, DPTRAM 6, TouCAN 2, QADC64E 1. Register offsets match the manuals exactly (for example base `0x6FC000` + offset `0xE` = SWSR `0x2FC00E`; also SIPEND, TBSCR, PISCR). The other eight IMMR base options score 0. 1,999 references point into covered image blocks (code/data self-references), 269 into the internal block outside covered blocks, 46 are outside 24 bits. | SUPPORTED (strong) |
| 4 | Do the 535 out-of-span branch targets need documented memory regions? | No. 533 of the 535 come from source blocks that are not 4-aligned or are not code (mostly data read as instructions). The other 2 come from one 48-byte block whose content is a 16-bit table, not a procedure. After a source-quality filter, no branch from a code block leaves the span. The same holds for the 49 targets in gaps (47 invalid sources, 2 from the same table block). So these targets are decode artefacts, not addresses in documented memory. | SUPPORTED |

## 1. Phase 2 baseline — preserved

- Phase 2 tree `out/jd60b_phase2_revised/` was read only. `sha256sum -c MANIFEST.sha256`:
  116 entries, all OK, before and after the Phase 3 run.
- Phase 2 numbers were reproduced by the Phase 3 scripts and checked by `p3_summarize.py`
  (`raw/summary.json`, `baseline_checks`, all true):
  blocks 21,302; references 2,341; direct branches 40,248; in-block 39,664; gap 49; outside 535.
- Input hash checked in `p3_lib.load_rom()` on every script run: size 1,277,906,
  SHA-256 `c3157a90658d04e7ca21210155a9dc99b9879a8e53b1fe716b431ceb2b272c14`.

## 2. Files found, files missing

Found and used (no priority artifact missing):

| Artifact | Status |
|---|---|
| `out/jd60b_phase2_revised/reconstructed/traceability/r9_addr24_trace.tsv` | found, 21,302 block rows |
| `out/jd60b_phase2_revised/reconstructed/r9_addr24_image.bin` | found, 4,180,452 bytes |
| `out/jd60b_phase2_revised/raw/absolute_refs.json` | found; contains summary and 20 sample refs only |
| `out/jd60b_phase2_revised/raw/image24.json`, `addr24.json`, `branch.json`, `addr_model_branch.json` | found |
| `out/jd60b_phase2_revised/reconstructed/r6_no_addr_no_tail48.bin` | found, used to recompute references |
| `out/jd60b_phase2_revised/p2_lib.py`, `p2_image24.py`, `p2_absolute_refs.py`, `p2_addr24.py`, `p2_codemap.py` | found, read, not changed |
| `out/jd60b_phase2_revised/code_data_map.tsv` | found, used for the code/data zone boundary |
| `out/jd60b_phase2_revised/MANIFEST.sha256` | found, 116 OK |
| `dat - Copy.zip` (Phase 2 cross-file baseline) | found, not needed in Phase 3 |

Missing: none from the priority list.

Because `raw/absolute_refs.json` stores only summary values and 20 samples, the Phase 3
scripts recompute the full reference list from `r6_no_addr_no_tail48.bin` with the same
rule as `p2_absolute_refs.py` (`lis` + `addi` on the same register within 3 instructions;
`b`/`bl` with AA=1). The recomputed total is 2,341, the same as Phase 2, and the script
asserts this. The branch list is recomputed from the r9 blocks with the `p2_image24.py`
rule (blocks only, words aligned on block start) and reproduces 40,248 / 39,664 / 49 / 535.

## 3. Documents and method

Sources (full details and sections in `memory_map_sources.md`):

- **MPC555 / MPC556 User's Manual**, Rev. 15 October 2000 (MPC555UM), NXP:
  https://www.nxp.com/docs/en/data-sheet/MPC555UM.pdf — Section 1.3 Figure 1-3;
  Table 5-1 (USIU); Table 6-11 (IMMR ISB, FLEN); Appendix A Tables A-2, A-13, A-14.
- **MPC561 / MPC563 Reference Manual**, Rev. 1.2, 08/2005 (MPC561RM), NXP; also covers
  MPC562 and MPC564: https://www.nxp.com/docs/en/data-sheet/MPC561RM.pdf —
  Section 1.8 Figures 1-3 and 1-4; Table 5-1; Section 6.2.2.1.2; Table 10-6 and
  Section 10.9 (BR0–BR3); Table 15-1 (QSMCM); Section 18.2 and Table 18-1 (PPM);
  Section 22.3 (CALRAM); Appendix B Tables B-1 to B-17.
- **Motorola MPC5xx Memory Maps**, Rev. C, March 2003: cross-variant comparison table,
  https://www.nxp.com/docs/en/supporting-information/MPC500_MEMORY_MAP.pdf
- **AN2109, MPC555 Interrupts**, Rev. 0, 26 July 2001: exception vector base and 8-byte
  vector relocation, https://www.nxp.com/docs/en/application-note/AN2109.pdf

Method:

1. Build `memory_map_normalized.tsv`: one row per region per variant, with the manual
   offset (block at `0x00000000`), the same region with the block at `0x00400000`,
   size, implemented flag, and document/section/URL per row. The table partitions
   `0x000000`–`0x3FFFFF` without holes (asserted in `p3_blocks.py`).
2. Test the eight documented internal-block bases (IMMR[ISB], `raw/base_sweep.tsv`).
3. Classify every block address, every absolute reference and every branch target
   against both variant maps at base `0x00400000`.
4. Label each reference and branch by source-block quality: 4-aligned address,
   opcode code-like (Phase 2 heuristic, >= 80 % common opcodes), and code zone
   (record < 17556) versus data zone (record >= 17556, starting at `0x840000`).

Limits of the sources: the manuals were read as text extracted from PDF; the figure
text of Figure 1-3 / 1-4 is partly broken in extraction, so rows cite the section or
appendix table where possible. The table is a region map, not a full register list.
Chip-select bases are programmable and are therefore not fixed rows.

## 4. Result 1 — base and the `0x480000` question

**Test 1: which internal-block base do the references select?** (`base_sweep.tsv`)

From the 2,341 references, count the ones inside each candidate 4-Mbyte block that
land in an implemented control, peripheral or RAM region:

| Base (ISB) | Refs in block | Refs in implemented control/peripheral/RAM, MPC561/MPC562 map | Same, MPC555 map |
|---|---|---|---|
| `0x00000000` (000) | 8 | 0 | 0 |
| **`0x00400000` (001)** | **1,416** | **259** | 255 |
| `0x00800000` (010) | 869 | 0 | 0 |
| `0x00C00000` (011) | 2 | 0 | 0 |
| `0x01000000` (100) | 3 | 0 | 0 |
| `0x01400000` (101) | 4 | 0 | 0 |
| `0x01800000` (110) | 4 | 0 | 0 |
| `0x01C00000` (111) | 3 | 0 | 0 |

Only `0x00400000` works. This is **SUPPORTED (strong)** for IMMR[ISB]=001.

Exact-offset proof that the map is the MPC5xx map (not a coincidence):

- Value `0x006FC000` (51 references) is the USIU base; the code uses it as a base pointer
  and writes at `+0xE`: `sth r30,0xe(r31)` with `r31 = 0x006FC000` -> `0x006FC00E`
  = SWSR (software service register) at offset `0x2FC00E`, MPC561RM/MPC555UM Table 5-1.
- `0x006FC010` = SIPEND (`0x2FC010`), `0x006FC200` = TBSCR (`0x2FC200`),
  `0x006FC240` = PISCR (`0x2FC240`).
- `0x00700000` = DPTRAM control (`0x300000`), `0x00702000` = DPTRAM (`0x302000`),
  `0x00704000` = TPU3_A (`0x304000`), `0x00704800` = QADC (`0x304800`),
  `0x00705000` = QSMCM (`0x305000`, with `0x705140`, `0x705180` inside the QSPI RAM
  range), `0x00706000` = MIOS1/MIOS14 (`0x306000`), `0x00707080` = TouCAN_A (`0x307000`).

**Test 2: where do the image blocks fall?**

- Block addresses: 21,302 blocks, from `0x480000` to the end of the last block at
  `0x87C9E4`, span 4,180,452 bytes, 60 contiguous segments (`image_segments.tsv`).
- 17,555 blocks (842,558 bytes) are inside the internal block: offset range
  `0x080000`–`0x1B5EA4`. Both maps call this range "Reserved for flash (pre-allocated)"
  (MPC555: `0x070000`–`0x2F7FFF`; MPC561/MPC562: `0x080000`–`0x2F7FFF`). It is not an
  implemented memory region on either map.
- 3,747 blocks (179,687 bytes) are outside the internal block: `0x840000`–`0x87C9E4`.
  No documented internal region exists there for any MPC5xx variant. Only the memory
  controller chip selects (BR0–BR3, programmable base, MPC561RM Table 10-6) can hold it.
- No block exists in `0x400000`–`0x47FFFF` (first 512 KB of the flash window) or in
  `0x5B5EA4`–`0x83FFFF`.

**Reading (`0x480000`):**

- CONFIRMED: `0x480000` = internal block base `0x400000` + `0x080000`. It is not the
  start of any implemented internal region; it is simply the lowest recorded block.
- SUPPORTED: the first segment is inside the flash-allocated window (offset < 2 MB).
  MPC555UM Table 6-11 (IMMR FLEN) and MPC561RM 6.2.2.1.2 say: with FLEN = 0 the
  on-chip flash is disabled and "all internal cycles to the allocated Flash address
  space are mapped to external memory". FLEN = 0 is the reset default.
- SUPPORTED: the second group (`0x840000`–`0x87C9E4`) is outside the internal block,
  so the program also uses at least one external chip-select bank.
- OPEN: why the recorded image starts at offset `0x080000` (the boot 512 KB is absent
  from this file); which BRx bank and base are programmed; whether the bytes in the
  gaps and below `0x480000` exist in the ECU and are just not recorded here.
- The whole mechanism is consistent with a flashless MPC561/MPC562 booting from
  external memory (MPC561RM Figure 1-4 note: the UC3F flash array is only on
  MPC563/MPC564). This is a HYPOTHESIS; the flash/pin evidence is not in the file.

## 5. Result 2 — likely variant

Compare the two maps at base `0x00400000`:

| Evidence | MPC555 map | MPC561/MPC562 map | Label |
|---|---|---|---|
| 7 refs from valid code blocks at `0x7F8800`, `0x7F8940`, `0x7F8A20`, `0x7F8B40` (x3), `0x7F8BB8` = offsets `0x3F8800`–`0x3F8BB8`. Uses: 512-byte `memset`-style copy to `0x3F8B40`, pointer range bounds, compare against a limit. | `0x3F8000`–`0x3F97FF` = **Reserved** (Table A-14) | `0x3F8000`–`0x3FFFFF` = **CALRAM 32 KB** (Section 22.3) | MPC555 REJECTED; MPC561/MPC562 SUPPORTED |
| 36 refs at `0x7FD6D0`–`0x7FFB00` = offsets `0x3FD6D0`–`0x3FFB00` | SRAM_B (valid) | CALRAM (valid) | no separation |
| 3 base constants at `0x705AEE` (x2), `0x705D38` (x1) = offsets `0x305AEE`, `0x305D38` | inside QSMCM 4 KB block (beyond the documented register map) | Reserved | no separation: these are base constants of indexed accesses; one code site bounds the index to `0xA3 <= index < 0x100` and uses `0x705AEE + 8*index`, effective address `0x706006`–`0x7062E6`, inside MIOS14 on both maps; the bound for `0x705D38` is not proven (OPEN) |
| 13 refs at `0x705C5E` (= offset `0x305C5E`) used as an indexed table base | inside QSMCM 4 KB block | inside PPM (100 bytes, `0x305C00`–`0x305C63`) | both implemented; the same code site uses it with `0x80 <= index < 0xA3`, effective address `0x70605E`–`0x70616E`, inside MIOS14 on both maps |
| references to DECRAM `0x6F8000` or BBC control `0x6FA000` | none | none | MPC562 compression not seen |
| references to flash control `0x6FC800` or SRAM/CALRAM control `0x780000` | none | none | no separation |

Result:

- **MPC555 map: REJECTED** as the physical memory map of the code. The seven CALRAM
  references are from valid code blocks and include a store of 0x200 bytes at
  `0x3F8B40`. On an MPC555 that address is reserved.
- **MPC561/MPC562 map: SUPPORTED.** The rest of the reference set is consistent with it:
  all other internal references hit implemented regions of this map too.
- **MPC561 versus MPC562: OPEN.** Both have the same map. MPC562 adds the BBC code
  decompression; the DECRAM (`0x2F8000`) and BBC control (`0x2FA000`) regions get
  zero references out of 2,341, so no compressed code is observed. MPC563/MPC564 share
  the same map and add the on-chip flash; the file cannot separate them from MPC561/562
  because the flash window in this file is reached as external memory or is unused.
- The `MPC555` banner (ETAS ERCOSEK, Nov 21 2001) stays what Phase 2 called it: exact
  bytes and a SUPPORTED reading as the declared build target. It is not the silicon map.

So the likely answer to question 2 is: **an MPC561/MPC562-class part (CALRAM map,
flashless), not an MPC555.** The exact member (561 vs 562, or 563/564) is open.

## 6. Result 3 — absolute references against the documented regions

Full table: `absolute_ref_regions.tsv` (1,678 unique targets), `refs_not_covered_by_region.tsv`.

All 2,341 references (same rule as Phase 2):

| Category | Refs | From valid source blocks |
|---|---|---|
| Inside the internal block, in a covered image block | 1,147 | — |
| Inside the internal block, not in a covered block | 269 | 241 |
| Above the internal block (`>= 0x800000`), in a covered image block (`0x840000`–`0x87C9E4`) | 852 | — |
| Above the internal block, not in a covered block | 27 | 15 |
| Outside 24 bits (negative / > 0xFFFFFF) | 46 | 0 |
| **Total** | **2,341** | **2,094 (89.46 %)** |

"Valid source block" = block start 4-aligned, block code-like (>= 80 % common opcodes),
record in the code zone (< 17556). 247 references come from other blocks (data or
misaligned), so they are weaker evidence.

The 269 internal-block references that are not in covered blocks (the register and RAM
references):

| MPC561/MPC562 region | Refs | Valid source | Unique targets | Note |
|---|---|---|---|---|
| MIOS14 (`0x306000`–`0x306FFF`) | 90 | 84 | 11 | `0x706000`, `0x706006`, `0x706058` ... `0x706C44` |
| USIU control (`0x2FC000`–`0x2FC7FF`) | 63 | 56 | 4 | `0x6FC000`, `0x6FC010`, `0x6FC200`, `0x6FC240` |
| CALRAM (`0x3F8000`–`0x3FFFFF`) | 43 | 36 | 19 | 36 in `0x3FD6D0`–`0x3FFB00`; 7 in `0x3F8800`–`0x3F8BB8` |
| TPU3_A (`0x304000`) | 32 | 31 | 2 | `0x704000`, `0x704100` |
| QSMCM (`0x305000`–`0x3053FF`) | 8 | 7 | 3 | `0x705000`, `0x705140`, `0x705180` |
| PPM (`0x305C00`–`0x305C63`) | 13 | 12 | 1 | base constant `0x705C5E`, indexed into MIOS14 |
| DPTRAM (`0x302000`) | 5 | 5 | 1 | `0x702000` |
| TouCAN_A (`0x307000`) | 2 | 2 | 2 | `0x707080`, `0x707084` |
| DPTRAM control (`0x300000`) | 1 | 1 | 1 | `0x700000` |
| TPU3_B (`0x304400`) | 1 | 1 | 1 | `0x704400` |
| QADC64E_A (`0x304800`) | 1 | 1 | 1 | `0x704800` |
| **Sum, implemented on MPC561/MPC562** | **259** | **241** | | |
| Reserved on MPC561/MPC562: QSMCM 4 KB only (`0x705AEE` x2, `0x705D38` x1) | 3 | 2 | 2 | base constants of indexed accesses (see section 5) |
| Reserved on MPC561/MPC562: flash window gaps (`0x500280`, `0x5B0D20` x2) | 3 | 3 | 2 | addresses inside image-span gaps |
| Reserved on MPC561/MPC562: L-bus memory (`0x7B4EA0` x4) | 4 | 0 | 1 | all from invalid source blocks |
| **Total not covered** | **269** | **241** | | |

The 27 "above internal block, not covered" references (16 unique targets, 15 from valid sources): 0x840064 (x2),
0x87D080 (x3), 0x87FFC4 (x1), 0x880000 (x1) are inside/just after the image span (gaps
or just past the last recorded block); 0x0003FC58 (x3), 0x00200000 (x2), 0x00A40000 (x4)
are other 24-bit constants; the rest come from invalid source blocks. None lies in a
documented MPC5xx region; they stay OPEN (probably data or pointer constants, or
addresses of data that the file does not record).

The 46 outside-24-bit references all come from invalid source blocks (40 unique
targets; mostly `b` with AA=1 and data words, sign-extended values such as
`0xFE0A52B4`). They are data read as instructions, not real addresses (REJECTED as
addresses).

Note on the variant differences: 39 unique internal targets get different region labels
between the two maps (for example QADC_A vs QADC64E_A, DPTRAM 6 KB vs 8 KB, QSMCM 4 KB
vs QSMCM 1 KB). Only the two groups in the table change between "implemented" and
"not implemented": the 7 CALRAM references and the 3 QSMCM-4 KB-only constants.

## 7. Result 4 — the 535 branch targets outside the span

Full list: `branch_targets_unresolved.tsv` (584 rows: 535 outside + 49 gap).
Script: `p3_branches.py`.

| Source block class | Branches | In a covered block | In a span gap | Outside the span |
|---|---|---|---|---|
| Valid: 4-aligned + code-like + code zone | 30,758 | 30,754 | 2 | 2 |
| Other (misaligned or data or data zone) | 9,490 | 8,910 | 47 | 533 |
| **Total** | **40,248** | **39,664** | **49** | **535** |

- 533 of the 535 outside targets come from blocks that are not 4-aligned or not code
  (mostly data read as instructions; targets include odd addresses). They are decode
  artefacts, not addresses. The same source filter removes 47 of the 49 gap targets.
- Two blocks pass the heuristic but are a table: block `0x5858E0` (record 13429) and
  block `0x585910` (record 13430). Their words are 16-bit pairs, for example
  `9B815B40 990159C0 58809841 880148C0 49808941 4B008BC1 ...`; the "branches" have
  displacements of -16 MB and +24 MB. They give 2 outside targets (`0x01D8E238`,
  `0xFF58E4BC`) and 2 gap targets (`0x57DC68`, `0x57DAEC`). HYPOTHESIS: these are
  table data, not code.
- After this filter, no branch from a code block leaves the image span or lands in a
  gap. There is no remaining out-of-span target that a documented memory region would
  explain.

## 8. Other observations (not needed for the answers)

- The block at `0x480000` (record 1) starts with three `b <absolute>` + `nop` pairs
  (`b 0x480000`, `b 0x585468`, `b 0x54A6F8`, `b 0x480018`, `b 0x480020`, `b 0x4CB76C`),
  i.e. an 8-byte-stride table at the image base. AN2109 describes 8-byte exception
  vector spacing, but the documented vector bases are `0x00000000`, `0xFFF00000` or
  internal base + `0x8000`, not `0x480000`. The role of this table is OPEN.
- The two components of the image match Phase 2: code and tables at `0x480000`–`0x5B5EA4`
  and mostly data at `0x840000`–`0x87C9E4` (record 17556 onward is the Phase 2 data
  zone; the first block at `0x840000` is the ASCII string `CA3M04503M04500`).

## 9. What remains unknown

1. Why the recorded image starts at internal offset `0x080000` (`0x480000`), and what
   the file does not include below and between the segments (59 gaps; 0x400000-0x47FFFF
   and 0x5B5EA5-0x840080 absent).
2. Which chip-select banks and bases (BR0–BR3) are programmed, and how 128 KB/256 KB
   external devices are split at `0x480000` and `0x840000`. No reference to
   `0x6FC100`–`0x6FC11C` (BR0–BR3) appears in the 2,341 references, so the setup code
   is not in this file or uses another addressing form.
3. MPC561 vs MPC562 vs MPC563/MPC564. No evidence of BBC/DECRAM use.
4. The exact part that the ERCOSEK banner's `MPC555` configuration targeted. The bytes
   are exact; the reason the banner names MPC555 while the RAM map is CALRAM is OPEN.
5. The 27 non-covered 24-bit references above the internal block (see section 6),
   the role of `0x0003FC58`, `0x00200000`, `0x00A40000`, the 3 references to
   addresses inside image-span gaps (`0x500280`, `0x5B0D20` x2), and the 4 references to the
   L-bus reserved area `0x7B4EA0` (invalid source).
6. The role of the 2-byte block tail, the small padding steps and record 0 — unchanged
   from Phase 2, not examined in Phase 3.

## 10. Commands, versions, timings

Run from the repository root `EL19A-`:

```
bash out/jd60b_phase3_memmap/run_all.sh
```

The script runs 4 commands in this order, each as `python out/jd60b_phase3_memmap/<script>.py`:

| Script | Purpose | Exit | Seconds |
|---|---|---|---|
| `p3_blocks.py` | segments; blocks against regions; map partition check | 0 | 1 |
| `p3_refs.py` | reference classification, base sweep, variant differences | 0 | 0-1 |
| `p3_branches.py` | branch targets against span and map, by source quality | 0 | 1 |
| `p3_summarize.py` | merge and Phase 2 consistency asserts | 0 | 0 |

Total 3 s. Console logs: `raw/logs/*.log`. Timings: `raw/timings.txt`.
Environment: `raw/environment.txt` (Python 3.12.10, capstone 5.0.7,
Windows-10-10.0.19045-SP0).
`run_all.sh` also verifies the Phase 2 manifest and writes `MANIFEST.sha256`.

## 11. Deliverables

| Path | Content |
|---|---|
| `REPORT.md` | this report |
| `memory_map_normalized.tsv` | 62 rows (31 per variant): variant, region, kind, offset start/end, size, absolute start/end at base `0x400000`, implemented, document/revision/section/URL |
| `memory_map_sources.md` | documents used, what they say, limits, URLs |
| `address_anchors.tsv` | fixed anchors: 8 ISB bases, 2 vector bases, BR/OR/DMBR/DMOR register addresses |
| `blocks_by_region.tsv` | block count and bytes per region per variant |
| `image_segments.tsv` | 60 contiguous segments with record ranges |
| `absolute_ref_regions.tsv` | 1,678 unique reference targets with region per variant and source quality |
| `refs_not_covered_by_region.tsv` | 15 region pairs for the 269 internal non-covered references |
| `base_sweep.tsv` | 8 bases x 2 variants: references in implemented regions |
| `branch_targets_unresolved.tsv` | 584 rows: 535 outside + 49 gap targets with source quality and target class |
| `p3_lib.py`, `p3_blocks.py`, `p3_refs.py`, `p3_branches.py`, `p3_summarize.py` | reproducible scripts |
| `run_all.sh` | one-command reproduction and manifest |
| `raw/blocks.json`, `raw/refs.json`, `raw/branches.json`, `raw/summary.json` | machine-readable results |
| `raw/logs/`, `raw/timings.txt`, `raw/environment.txt` | logs, timings, environment |
| `MANIFEST.sha256` | SHA-256 of every Phase 3 deliverable |

Phase 2 files referenced but not changed: `out/jd60b_phase2_revised/`.

## 12. Acceptance check

| Criterion | Result |
|---|---|
| Phase 2 outputs preserved and verified | yes, 116/116 manifest OK before and after; Phase 2 counts reproduced and asserted |
| Input and repository state preserved | yes, input hash checked in every run; HEAD unchanged; no tracked file changed |
| Priority artifacts found and reported | yes, all found; no missing file |
| Manufacturer documents used, exact title/revision/section/URL | yes, `memory_map_sources.md` and per-row columns |
| Normalized memory-map table with the four required columns plus source | yes, `memory_map_normalized.tsv` (Variant, Region, Start, End, Size) |
| Base `0x480000` addressed | yes: arithmetic CONFIRMED, mechanism SUPPORTED, remaining OPEN items listed |
| Variant decision with evidence | yes: MPC555 map REJECTED, MPC561/MPC562 SUPPORTED, 561 vs 562 OPEN |
| References classified against documented regions | yes: 2,341 refs, 1,678 targets |
| 535 branch targets addressed | yes: 533 invalid sources, 2 from a data table; no code branch leaves the span |
| Evidence labels kept separate | yes: CONFIRMED / SUPPORTED / HYPOTHESIS / REJECTED / OPEN used per claim |
| Unknowns stated | yes, section 9 |
| Phase 4 not started | yes |
