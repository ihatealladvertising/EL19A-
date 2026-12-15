# Phase 4 — External memory and startup reconstruction (JD60B / EL19A-)

Input: `23701JD60B.bin` (SHA-256 `c3157a90658d04e7ca21210155a9dc99b9879a8e53b1fe716b431ceb2b272c14`).
Bases: Phase 2 r9 image blocks and Phase 3 memory map. This phase changes no base file.
All work is read-only. New files are in `out/jd60b_phase4_startup/` only.

Labels used in this report:
CONFIRMED = read directly from image bytes or instruction constants.
SUPPORTED = several coherent facts agree, but one link is indirect.
HYPOTHESIS = plausible, not proven.
OPEN = not enough evidence in the package.
REJECTED = evidence against it.

Manual citation: MPC561/MPC563 Reference Manual, Rev. 1.2, 08/2005, Freescale/NXP,
`https://www.nxp.com/docs/en/data-sheet/MPC561RM.pdf` (called "RM" below).
Phase 3 document references are in `out/jd60b_phase3_memmap/`.

## Short answers

| # | Question | Answer | Label |
|---|----------|--------|-------|
| 1 | Where does execution start? | Reset vector maps by the ETR table to slot 1 at `0x480008`: `ba 0x585468`. Routine `0x585468` sets r1, r13, r2, calls 11 init routines, then loops at `0x5854B4`. | CONFIRMED |
| 2 | Which chip select covers `0x480000–0x5B5EA4`? | No BRx/ORx base value for this range is written in the package. At reset the global CS0 answers all addresses until the first ORx write (RM §10.7). Only bit-level RMW writes exist for BR0–BR3 and OR0–OR2. CS2 is fully programmed: `0x00A60000–0x00A7FFFF`, 16-bit port. | OPEN (global CS0: SUPPORTED; CS2: CONFIRMED) |
| 3 | Is `0x840000–0x87C9E4` another external segment? | Yes. It is a data window: 38 segments, 179,687 bytes, no code branches, 852 pointers, 3,337 constant reads, 2 flag writes. Code copies 256 KB (`0x840000–0x87FFFF`) to `0x00A40000–0x00A7FFFF` and uses CS2 inside that copy. | CONFIRMED (data, copy/alias); OPEN (chip select of `0x840000`) |
| 4 | What are the records? | Addressed write/download blocks of at most 48 data bytes (record ≤ 60 bytes). 21,302 blocks cover 24.45% of the span in 60 segments; 59 gaps stay open. Not a complete application image. | CONFIRMED |
| 5 | Does instruction tracing validate this? | Yes. Trace from reset entry and 17 table handlers reaches 12,367 words (49,468 bytes) in 1,107 blocks. No gap, unaligned or undecodable target. Key register writes match. Indirect calls are not followed (lower bound). | CONFIRMED |

## 1. Reset and startup path

### 1.1 Reset vector and ETR table

Evidence: `reset_table.tsv`, `raw/startup.json`, `raw/validation.json`.

- RM §4.3.1 Table 4-1: an exception relocation table (ETR) entry is 2 words:
  `ba handler; nop`.
- RM Table 4-2: `BBCMCR[OERC]=10` gives offset `0x80000`; the ISB field adds
  `0x400000` for ISB=001. Page base = `0x400000 + 0x080000 = 0x480000`.
- Image `0x480000–0x4800FF` is a 32-slot table with 8 bytes per slot.
  17 slots hold a branch target; 15 are reserved self-loops (`ba` to themselves).
- Slot 1 (`0x480008`, System Reset, vector `0xFFF00100`): `ba 0x585468`.
- Other slots: 2→`0x54A6F8`, 5→`0x4CB76C`, 6→`0x54A7D4`, 7→`0x54A8B0`,
  8→`0x54AC20`, 9→`0x4B68A8`, 12→`0x54ADD8`, 13→`0x54A2AC`, 14→`0x54ACFC`,
  16→`0x54A98C`, 19→`0x54AA68`, 20→`0x54AB44`, 28→`0x54A388`, 29→`0x54A464`,
  30→`0x54A540`, 31→`0x54A61C`. Handlers end with `rfi` where checked.
- The RCW that sets IP=1, ETRE=1, OERC=10, ISB=001 at reset is not stored in the
  package; the values are deduced from the table location and from startup code
  that never writes IMMR or BBCMCR[OERC] (RM §7.5.2 Table 7-5, Figure 7-7). Label: SUPPORTED.
- Coherence check: the startup routine modifies BBCMCR to the same values
  (ETRE=1, OERC=10, EIR=0) and writes EIBADR=`0x480100`. RM Table 4-9 requires the
  EIBADR page base to be 4K aligned, so the page base is `0x480000`. Label: CONFIRMED.

### 1.2 Startup sequence at `0x585468`

Evidence: `startup_sequence.tsv`, `raw/startup.json`.

First instructions (exact bytes, disassembled at the exact address):

```
585468 li r0, 0
58546C lis r11, 0x7f
585470 ori r1, r11, 0x8800      ; r1  = 0x7F8800 (stack, CALRAM 0x7F8000 + 0x800)
585474 lis r13, 0x7f
585478 ori r13, r13, 0xfff0     ; r13 = 0x7FFFF0 (small data area pointer)
58547C lis r2, 0x84
585480 ori r2, r2, 0x84c4       ; r2  = 0x8484C4 (data pointer in 0x840000 window)
585484 stwu r0, -8(r1)
```

Then 11 `bl` calls, in this order:

| # | Target | Observed action |
|---|--------|-----------------|
| 1 | `0x54AEB4` | reads SIPEND bit 31; branches to `0x5854EC` if set |
| 2 | `0x4A5734` | reads SDA pointers; reads SIPEND |
| 3 | `0x54A20C` | sets MSR[IP]=1; writes EIBADR (SPR 529)=`0x480100`; sets BBCMCR (SPR 560) ETRE=1, OERC=10, EIR=0; clears SIUMCR bit 26 (EICEN) |
| 4 | `0x4A5770` | reads IMMR (SPR 638); conditional write of PLPRCR (`0x6FC284`); calls `0x5B0EA8` |
| 5 | `0x54A2A0` | jumps to `0x54AEE8`: scans a table at `0x4C910C`; reads TPU3 registers at `0x704000` |
| 6 | `0x4A5800` | jumps to `0x4A97C8` |
| 7 | `0x54A160` | copies 120 bytes from `0x4CCABB` to CALRAM `0x7F8B40–0x7F8BB7` |
| 8 | `0x4A5804` | calls `0x4A97C8`; jumps to `0x4A97CC` |
| 9 | `0x54A19C` | init chain; indirect call via pointer `[0x3FFC58]` (r3=0xF, r4=6); PDMCR (`0x6FC03C`) |= `0x027A` |
| 10 | `0x4A5824` | jumps to `0x4B834C` with r3=0x14, r4=0xCCD |
| 11 | `0x5422E8` | timer/flag clear calls (`0x542D20(0x520)`, `0x5430C4`/`0x543004`, `0x5B2668`) |

End: `0x5854B4 b 0x5854B4` (self-loop). No `bl` in the package targets `0x585468`;
it is entered only by the hardware reset vector. Label: CONFIRMED.

Notes:
- r1 `0x7F8800`: top of the internal CALRAM area, stack grows down.
- r13 `0x7FFFF0`: SDA base; all SDA data uses negative offsets from `0x7FFFF0`.
- r2 `0x8484C4`: points into the second data window (section 3).
- SIUMCR bit 26 is EICEN (RM Table 6-7). The clear selects the regular
  (MPC555/MPC556-compatible) interrupt mode. BBCMCR[EIR]=0 means the external
  interrupt vector uses ETR slot +0x028 → `0x4CB76C`. These facts agree. Label: SUPPORTED.
- The indirect call target at `0x3FFC58` is not in the package. Label: OPEN.

## 2. External chip-select configuration

Evidence: `mc_register_access.tsv`, `chipselect_config.tsv`,
`mapping_mode_logic.tsv`, `raw/chipselect.json`.

Scan result: 42 access rows to `0x6FC100–0x6FC144` from valid code
(22 from constant propagation, 20 through SDA pointer `-0x2CE8(r13)`
assumed to hold `0x6FC000`; the offsets `0x100–0x118` match the memory-controller
registers, so this base is SUPPORTED).
Registers changed: BR0, BR1, BR2, BR3, OR0, OR1, OR2 (and SIUMCR).
No access exists to DMBR/DMOR (`0x6FC140/144`).
No full base write exists to BR0, OR0, BR1, OR1, OR3, BR3.

Confirmed programming (function `0x54B370`, block `0x54B390`):

| Register | Value | Decode |
|----------|-------|--------|
| BR2 (`0x6FC110`) | `0x00A60823` | BA=`0x00A60000`, PS=10 (16-bit port), WEBS=1, BI=1, V=1 |
| OR2 (`0x6FC114`) | `0xFFFE0440` | AM=`0x1FFFC` (A[0:14] compared, A[15:16] masked), ACS=10, SCY=4, BSCY=0 |

Coverage: CS2 serves `0x00A60000–0x00A7FFFF` (128 Kbytes).
Label: CONFIRMED (constants at `0x54B398–0x54B3B0`).
BR2/OR2 are written only in mode 1 (when memory at `0x00A40000` passes the
pattern test in `0x541E1C`).

Other writes (all read-modify-write, no base change):

- `0x5B22E4–0x5B2378`: BR0, BR1, BR2, BR3 |= `0x40` (BL); OR0 clears SCY bits
  24:27 and reloads them; BR0 clears bit 30 (BI); SIUMCR bit 8 (DSHW) set; then
  `isync`. Else path (`0x5B2384–0x5B23A0`): BR0 |= `0x2` (BI), SIUMCR bit 28 cleared.
  Label: SUPPORTED (base pointer from SDA slot; no direct caller found).
- `0x4C0280/0x4C02C4/0x4C02F4`: OR0 bit 8 (AM[8] = address bit A8, value `0x00800000`)
  set or cleared. Helper `0x4C0314` returns `0x00A40000` when flag `-0x7644(r13)=0`,
  else `0x00840000`. Label: SUPPORTED.
- `0x58525C`: copies `0x840000–0x87FFFF` → `0xA40000–0xA7FFFF`; then ANDs OR1 and OR2
  with `0xFFDFFFFF` (clears AM[10] = address bit A10, value `0x00200000`); then
  sets OR0 bit 8. Label: CONFIRMED.
- `0x54B3F0` (mode 2, memory found at `0x00E40000`): ANDs OR2 with mask keeping
  bits 11..31, 0..8 (clears AM[9:10]); sets OR0 bit 8; writes halfword 0 to
  `0x87C840`. Label: CONFIRMED.

### Answer to "which CS covers 0x480000–0x5B5EA4?"

The package has **no write of the base address or mask** of the bank that
contains `0x480000–0x5B5EA4`. It only changes timing/burst bits of BR0–BR3 and
OR0–OR2. Therefore:

- At reset, RM §10.7 says CS0 is the global boot chip select and answers all
  addresses until the first write to any ORx. This can explain execution from
  `0x480000` right after reset without any BRx/ORx setup. Label: SUPPORTED.
- After the first ORx write, a BRx/ORx range is needed. Which bank covers
  `0x480000` then (bank 0, 1, 2 or 3) is **OPEN**, because the boot code that
  writes the base value is not in the package.

### Relation of `0x400000`, `0x480000` and the external window

- `0x400000` is the internal base from IMMR[ISB]=001 (Phase 3; RM Table 6-12).
- `0x480000 = 0x400000 + 0x080000`. The addend `0x080000` is the
  BBCMCR[OERC]=10 offset for the exception relocation table (RM Table 4-2), not a
  chip-select base. Label: CONFIRMED.
- So the image start `0x480000` is the ETR page, which sits at the low end of the
  window `0x480000–0x5FFFFF` inside the internal block `0x400000–0x7FFFFF`.
  The code fills `0x480000–0x5B5EA4` (842,558 bytes). Label: CONFIRMED.
- The address `0x480000` is both the first byte of the package image and the
  ETR table base. That is why the image starts with 32 branch slots.

## 3. Image segmentation and the `0x840000–0x87C9E4` region

Evidence: `image_segments_p4.tsv`, `image_gaps_p4.tsv`,
`ext_region_access.tsv`, `raw/segments.json`.

- Span `0x480000–0x87C9E4`: 4,180,452 bytes. Covered: 1,022,245 bytes (24.45%).
- 60 contiguous segments; 59 gaps stay open (3,158,207 bytes).
- Two groups of segments:
  - flash-window group `0x480000–0x5B5EA4`: 22 segments, 842,558 bytes, 17,555 records.
  - `0x840000–0x87C9E4`: 38 segments, 179,687 bytes, 3,747 records.
- Larger gaps: `0x5B5EA4` (2,662,748 bytes), `0x54C48C` (211,828),
  `0x4CCB51` (210,099), `0x86C97E` (65,218). 37 gaps are ≤16 bytes; 22 are larger.

Evidence that `0x840000–0x87C9E4` is a separate data window:
- It lies in a different 4 MB block than `0x480000` (`0x840000` vs `0x480000`).
- No branch target from valid code enters it: 0 of 30,758.
  (204 branch-like words from non-code blocks point there; those are data words.)
- 852 pointer references from valid code point into it. r2=`0x8484C4` points into it.
- 3,337 constant-address reads from valid code target it, mostly pages
  `0x840000`, `0x842000`, `0x843000`, `0x846000`, `0x849000`, `0x86B000`, `0x86C000`.
  This is table/calibration access.
- 2 halfword writes target it: `0x87C840` (from `0x54B428`) and `0x87D080`
  (from `0x585F78`; `0x87D080` is outside the package end `0x87C9E4`).
- Code at `0x585284–0x5852B8` copies the 256 KB window `0x840000–0x87FFFF` to
  `0x00A40000–0x00A7FFFF`. Four code references to `0x00A40000` exist.
- The copy source window and the destination window are 256 KB each. The package
  holds only 179,687 bytes of the source window; the rest is a gap.
- After the copy, OR1/OR2 clear AM[10] and OR0 toggles AM[8] (section 2), and the
  helper `0x4C0314` switches software pointers between `0x840000` and `0x00A40000`.
  This is alias/copy logic. Label: SUPPORTED.
- CS2 (`0x00A60000–0x00A7FFFF`) sits inside the copy destination.

Conclusion: `0x840000–0x87C9E4` is a data/calibration window. It is not executable
code. The device type and the chip select that covers `0x840000` are OPEN,
because no BRx/ORx base value for this window is in the package.

## 4. Programming-package interpretation

Evidence: `short_records.tsv`, `record_address_jumps.tsv`, `raw/package.json`.

- Records: 1 header/identifier record plus 21,302 block records.
- Block data length: max 48 bytes; 21,289 blocks have exactly 48 bytes; 13 are short
  (17–44 bytes). Record length = data + 12 bytes (max 60).
- The 13 short blocks are all the last block of a segment. They trim a segment to
  its end address. Label: CONFIRMED.
- Addresses strictly increase. Step from block k to k+1 equals the block length in
  21,242 cases; 59 steps are jumps that equal the 59 gaps. No overlaps.
- The package is not a complete application:
  - covered 1,022,245 bytes of the 4,180,452-byte span (24.45%);
  - 3,158,207 bytes of the span are gaps, plus all addresses below `0x480000`
    (the internal area `0x400000–0x47FFFF`) and above `0x87C9E4`;
  - valid code has 1,999 pointer references to covered bytes, 275 to gaps in the
    span, and 67 outside the span;
  - 30,754 of 30,758 valid-source branch targets land on covered bytes; 4 land
    outside (2 in gaps at `0x57DAEC`, `0x57DC68`, 2 outside span at `0x1D8E238`,
    `0xFF58E4BC`, both from blocks that disassemble poorly). These 4 are OPEN but
    look like heuristic artefacts.
- Conclusion: records are addressed download/write blocks for selected regions
  (code + calibration data), not a full memory dump. The boot code that writes
  BR0/OR0/BR1/OR1 bases is not in the package, which agrees with a partial
  programming image. Label: CONFIRMED.

## 5. Independent validation

Evidence: `reachability_by_block.tsv`, `raw/validation.json`.

Method: start at the reset entry `0x585468` and the 17 ETR targets (18 entries).
Follow direct branches (`b/ba/bl/bla/bc*`) only through covered bytes. Do not
follow `blr`, `bctr`, `rfi`, or indirect calls. Stop at gaps.

Results:
- 12,367 instructions (words), 49,468 bytes, 1,107 blocks reached.
- All reached blocks are in the flash window (`0x480000–0x5B5EA4`); 0 in `0x840000`.
- 0 anomalies: no reached address is in a gap, unaligned, or undecodable.
- 157 reached blocks fail the Phase 3 `valid_source` heuristic (nop-heavy handlers).
  This shows that the heuristic under-counts code. The reach set uses the actual
  instruction stream, so it includes such blocks.
- The reach set is a lower bound: indirect calls (`blrl` via `0x3FFC58`, function
  pointers, OS dispatch) are not followed.
- Key writes were checked at their exact addresses: EIBADR/BBCMCR/SIUMCR sequence
  at `0x54A20C`; BR2/OR2 constants at `0x54B390`; copy and OR1/OR2/OR0 masks at
  `0x58525C`; BR/OR timing writes at `0x5B22E4`; OR0 helper at `0x4C0280`.
- All assertions in `raw/validation.json` checks pass.

## Open items

1. Which chip select covers `0x480000–0x5B5EA4` after boot: BR0/OR0 (or BR1/OR1)
   base values are not in the package.
2. Which chip select covers `0x840000–0x87C9E4`: same reason.
3. The indirect call through pointer `[0x3FFC58]` (r3=0xF, r4=6) has no value in
   the package.
4. The exact reset configuration word (RCW) is not in the package; the deduced
   values (IP=1, ETRE=1, OERC=10, ISB=001) are SUPPORTED, not read.
5. The caller of function `0x5B2234` (BR/OR timing) and of `0x54B370` was not
   found by direct `bl` references in the package.
6. The 4 valid-source branch targets outside covered bytes in blocks
   `0x5858E0`/`0x585910` are not explained.

## Files

Scripts: `p4_lib.py`, `p4_startup.py`, `p4_chipselect.py`, `p4_segments.py`,
`p4_package.py`, `p4_validate.py`, `p4_summarize.py`, `run_all.sh`.

Tables: `reset_table.tsv`, `startup_sequence.tsv`, `mc_register_access.tsv`,
`chipselect_config.tsv`, `mapping_mode_logic.tsv`, `image_segments_p4.tsv`,
`image_gaps_p4.tsv`, `ext_region_access.tsv`, `short_records.tsv`,
`record_address_jumps.tsv`, `reachability_by_block.tsv`, `answers.tsv`.

Raw: `raw/summary.json`, `raw/startup.json`, `raw/chipselect.json`,
`raw/segments.json`, `raw/package.json`, `raw/validation.json`,
`raw/logs/*.log`, `raw/timings.tsv`, `raw/environment.txt`, `MANIFEST.sha256`.

## Reproduce

```
cd EL19A-
bash out/jd60b_phase4_startup/run_all.sh
cd out/jd60b_phase4_startup && sha256sum -c MANIFEST.sha256
```

`run_all.sh` runs all scripts, writes logs and timings, checks the Phase 2 and
Phase 3 manifests, and writes `MANIFEST.sha256`. See `raw/timings.tsv` for
measured run times.
