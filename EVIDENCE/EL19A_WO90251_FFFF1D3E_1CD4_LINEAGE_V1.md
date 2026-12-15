# WO90251 — FFFF1D3E producer and FFFF1CD4 snapshot/consumer lineage (bounded)

## Scope / constraints
- Bounded local trace only; RECORD_ONLY; no XML/ROM/LST/scanner/donor-definition edits.
- Target ROM: `VERSA f501.bin` / FID `8CMCKRN5` / SH7058 / big-endian / 1 MiB.
- ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` (size 1048576).
- Pinned Stage-16 listing: `C:\Users\Vivian\AppData\Local\Temp\opencode\wo90076\stage16.lst`
  - SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549` (size 27045080).
- No runtime evidence; no RAM dump. Static listing/ROM-byte evidence only.

## Target slots (RAM definitions in pinned Stage-16 listing)
- `FFFF1CD4` defined at listing line 447079: `FFFF1CD4  FF                       UNDEFINED .res.b 1` (standalone byte slot; neighboring defined symbols: `word_FFFF1CCC` at 0xFFFF1CCC, `word_FFFF1CD6` at 0xFFFF1CD6; bytes 0x1CCE-0x1CD5 are unlabeled/reserved in listing).
- `FFFF1D3E` defined at listing line 447207: `FFFF1D3E  FF                       UNDEFINED .res.b 1` (standalone byte slot; neighboring defined symbols: `dword_FFFF1D3C` at 0xFFFF1D3C covers bytes 0x1D3C-0x1D3F in definition, `byte_FFFF1D40` at 0xFFFF1D40).

## Static search results (evidence of absence / bounded negative)
1. **32-bit literal address refs in pinned listing:** regex search for `FFFF1D3E|FFFF1CD4` returned only the two RAM definition lines (447079, 447207). No code/data literal-pool reference to these exact addresses.
2. **Displacement/base neighborhood (listing):** scanned for `FFFF1C78` / `FFFF1D12` base loads and inspected following displacement uses. Found indexed/disp accesses to other offsets (e.g. `1C78+0x18`, `+0x1E`, `+0x04`, `+0x16`; `1D12+0x0E`, `+0x10`, `+0x16`, `+0x18/+0x19/+0x1A` etc.) but **no direct `@(h'5C,Reg)` from a 1C78 base and no direct `@(h'2C,Reg)` from a 1D12 base** in the scanned windows.
3. **GBR-relative hypothesis checked:** searched `@(h'5C,gbr)` and `@(h'2C,gbr)`. `h'5C,gbr` hits exist (e.g. 0x3521E line 73342, 0x3AB5A line 87818, 0x3D232 line 94391 store / 0x3D250 line 94410 load) but their GBR base is not FFFF1C78 (e.g. 0x3D1F4 routine sets GBR from `word_3B32E` = `h'FFFF8734` at 0x3B2C0-0x3B2C2, line 89010-89011). `h'2C,gbr` hits similarly map to other GBR bases (e.g. 0xFFFF1054 at 0x0E1A, 0xFFFF8000 at 0x1407A). No GBR set to `FFFF1C78` or `FFFF1D12` found.
4. **ROM byte-pattern scan (raw .bin):** 32-bit big-endian patterns `FF FF 1C D4` occur at file offsets 0x03B2C4, 0x03B2F0, 0x07651C; `FF FF 1D 3E` occur at 0x02A09C, 0x02A0D8, 0x02A140. Listing inspection shows these offsets fall inside code instruction bytes (not literal pools / pointer tables): 0x3B2C4 is `add #unk_FFFFFFB8,r15` inside `loc_39AEA` region (line ~89012 context), 0x3B2F0 is `bt loc_3B2F8` (line 89038), 0x7651C is `lds.l @r15+,pr` (line 243866), and 0x2A09C/0x2A0D8/0x2A140 are code bytes in 0x2802A/0x2A13x regions. Therefore these are **disassembly-byte coincidences, not address literals/pointer refs**.

## Candidate indexed accessors (plausible but NOT proven for 0x5C/0x2C index)
These routines use `FFFF1C78` / `FFFF1D12` as indexed bases with `@(r0,Rn)` (runtime index in r0). They could reach `+0x5C` (1CD4 from 1C78 / 1D6E from 1D12) or `+0x2C` (1CA4 from 1C78 / 1D3E from 1D12) **only if r0 == that offset at runtime**; static listing does not prove the index value.
- `0x28CF4` (line 41697): loads `r1 = FFFF1D12` (`off_28E6C`) and `r5 = FFFF1C78` (`off_28E70`); reads `mov.b @(r0,r1),r0` then stores `mov.b r6,@(r0,r5)` (copy/indexed transfer between 1D12+index and 1C78+index). Also uses `r5` with fixed disp `@(h'18,r5)` / `@(h'1E,r5)` later.
- `0x290E8` (line 42356): loads `r3 = FFFF1C78` (`off_29214`); stores `mov.b r2,@(r0,r3)` at 0x290F6 (r0 was `#h'1A` immediately before -> writes 1C92), later stores `mov.w r10,@(r0,r3)` at 0x29150 and reads `mov.b @(4,r3),r0` / `mov.w @(h'16,r3),r0` (fixed offsets shown).
- `0x28F8A` (line 42101): loads `r3 = FFFF1D12` (`off_291E8`); indexed accesses `@(r0,r3)` for byte/word read/write (index runtime-dependent).

## Lineage conclusion (bounded)
- **FFFF1D3E producer:** NO ROM producer/write site identified in pinned Stage-16 listing or raw ROM literal scan. Slot exists as RAM-resident byte in definition table; only plausible static access family is indexed `FFFF1D12 + r0` (e.g. 0x28CF4/0x28F8A class) but index==0x2C is unproven.
- **FFFF1CD4 snapshot/consumer lineage:** NO ROM producer/consumer/read-write site identified in pinned Stage-16 listing or raw ROM literal scan. Slot exists as RAM-resident byte in definition table; only plausible static access family is indexed `FFFF1C78 + r0` (e.g. 0x28CF4/0x290E8 class) but index==0x5C is unproven.
- **RAM-vs-ROM / confidence:** classification is RAM-slot-only with no proven ROM-side writer/reader; confidence LIMITED (static negative evidence). No physical meaning inferred.

## Evidence files
- This report: `EVIDENCE/EL19A_WO90251_FFFF1D3E_1CD4_LINEAGE_V1.md`
- Matrix: `EVIDENCE/EL19A_WO90251_FFFF1D3E_1CD4_PATH_MATRIX_V1.tsv`
