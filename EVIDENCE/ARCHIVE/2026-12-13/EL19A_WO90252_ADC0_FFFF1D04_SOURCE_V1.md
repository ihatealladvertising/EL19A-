# WO90252 — ADC0 input path to FFFF1D04 source and unit boundary (bounded)

## Scope / constraints
- Bounded local trace only; RECORD_ONLY; no XML/ROM/LST/scanner/donor-definition edits.
- Target ROM: `VERSA f501.bin` / FID `8CMCKRN5` / SH7058 / big-endian / 1 MiB.
- ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` (1048576).
- Pinned Stage-16 listing: `C:\Users\Vivian\AppData\Local\Temp\opencode\wo90076\stage16.lst` SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- Reuse: WO90228 V12 (`EVIDENCE/EL19A_WO90228_V12_MIRROR_AND_SENSOR_ERRATA.md`) states ADC0-derived producer chain `FFFFF800 -> FFFF17BA -> FFFF858A -> snapshot FFFF852A -> callback loc_50088 -> FFFF1D6E -> 0x6A-byte structure copy -> FFFF1D04` and warns ADC0 board signal identity is unresolved. This WO verifies the verifiable links in pinned listing/ROM bytes and bounds the rest.

## Method / denominator
- Pinned listing string/def search for `FFFF1D04, FFFF1D6E, FFFF852A, FFFF858A, FFFF17BA, FFFFF800, loc_50088, sub_28794, sub_4D33C, sub_20DCE`.
- Direct block reads around each hit; GBR/base resolution from literal loads (`ldc`/`mov.l off_*`).
- ROM-byte spot check for 0x8578/0x8E64 constants used by loc_50088.
- Denominator: pinned-listing symbol/literal hits + direct context windows above. Not a global computed-pointer/callback/alt-base proof.

## Verified link-by-link chain (pinned listing)

### L1. loc_50088 (0x00050088) — producer of FFFF1D6E
- GBR not set in this snippet (uses literal base loads). Reads byte `@(h'56,r2)` where `r2 = word_500D4 = h'FFFF84D4` => `FFFF84D4+0x56 = FFFF852A` (unsigned byte, extu.b).
- Formula (from disasm): `r2 = 0xAF - extu.b([FFFF852A])` (byte sub; 0xAF is immediate); `r6 = extu.b([ROM 0x00008578])` (off_500D8 -> dword_8574+4 = 0x00008578, byte value 0x5C per listing); `macl = r2*r6`; `r0 = macl / extu.b([ROM 0x00008E64]) + extu.b([ROM 0x00008E64])` via `jsr sub_223FC` (div helper; exact div contract not re-derived here) with `r14=extu.b([0x8E64])=0x4B` (from 0x8E64 word 0x4B64, low byte loaded as @r5). Result clamped: if <0 => 0; if >0xFFFF => 0xFFFF.
- Stores word `r6` to `@(h'5C,r2)` where `r2 = off_500E4 = h'FFFF1D12` => `FFFF1D12+0x5C = FFFF1D6E`. (word store `mov.w r6,@(r0,r2)` at 0x500CA).
- Classification: software-computed RAM word snapshot/compensation term. No board-signal/unit identity proven.

### L2. FFFF1D6E (RAM word) — storage
- Defined at listing line 447252/447253 as `word_FFFF1D6E .res.b 2`.
- Direct reads (pinned listing): `sub_478D4` path at 0x47946 uses `mov.w @((word_FFFF1D6E - h'FFFF1C6C),gbr),r0` with GBR=`FFFF1C6C` (set 0x478DA) => reads FFFF1D6E. `sub_47988` at 0x479B6 uses same GBR/base (set 0x47992 = FFFF1C6C) => reads FFFF1D6E.
- Both consumers use FFFF1D6E as an addend/scaling input in timer/compare-related arithmetic (exact downstream physical meaning not established here).

### L3. sub_20DCE 0x6A-byte structure copy (0x00021222..0x21236) — propagates 1D12 block to 1CA8 block
- At 0x21222: loads `r4=FFFF1CA5`, `r6=FFFF1CA4`, `r1=FFFF1CA8`, `r2=FFFF1D12`, `r0=0x6A`, `r11=sub_2245C` (copy routine, reused throughout 20DCE).
- Copies byte `@FFFF1CA5 -> @FFFF1CA4` and `@FFFF1CA5 -> @FFFF1CA6`; then `jsr @r11` with (src=r2=FFFF1D12, dst=r1=FFFF1CA8, len=r0=0x6A) => copies 0x6A bytes from `FFFF1D12..FFFF1D12+0x69` to `FFFF1CA8..FFFF1CA8+0x69`.
- This maps `FFFF1D12+0x5C (FFFF1D6E)` to `FFFF1CA8+0x5C (FFFF1D04)`. Copy direction is RAM->RAM (1D12 source block to 1CA8 dest block).
- sub_20DCE is a periodic/state-update routine (per existing annotation at 21883: called from INT_TRAPA62; copies/rearranges RAM blocks; invokes callback table at 0x2187C etc.).

### L4. FFFF1D04 (RAM word) — destination/consumed field
- Defined at listing line 447138/447139 as `word_FFFF1D04 .res.b 2`.
- Read at 0x287E2 (sub_28794, gbr=FFFF1CA8 set 0x287A8): `mov.w @((word_FFFF1D04 - h'FFFF1CA8),gbr),r0` (disp 0x2E*2=0x5C). Used as `r4` candidate / compared against `r5` (extu.w) to select/limit value; also conditionally ORs bitmask into `FFFF1054+0x55B`.
- Read at 0x287F8 (same function/path family): compared against `r5` (current value) with `cmp/ge`; selects min-like bounded result (`r5 = r5-r7` or 0 path).
- Read at 0x4D3CC (sub_4D33C, gbr=FFFF1CA8 set 0x4D344): `mov.w @((word_FFFF1D04 - h'FFFF1CA8),gbr),r0` used in formula `r5 = extu.w(r0) + ((extu.w([0x9796])*100) scaled by sub_223FC path)` then clamped to 0xFFFF and written into 4-word block at `FFFF1990+0x220`.
- Read at 0x4D44E (sub_4D33C alternate path): loaded as fallback value and copied into 4-word block at `FFFF1990+0x220`.
- Role (software): compensation/limit term consumed by ATUII/timer-compare related sub_28794 and by sub_4D33C output staging into FFFF1990+0x220 block. Physical unit/sensor identity NOT proven.

### L5. Upstream of FFFF852A (partially verified / bounded)
- FFFF852A is defined as `unk_FFFF852A` (byte/undef) at 475212/475213. V12 states chain `FFFFF800 -> FFFF17BA -> FFFF858A -> snapshot FFFF852A`.
- Pinned listing evidence: FFFF852A has a data pointer literal at 0x16F70 (`.data.l unk_FFFF852A`) and def line only; FFFF858A/FFFF17BA/FFFFF800 have definition lines only (475309/445689/506951) with no code xref hits in this pinned listing search.
- Many reads of `FFFF84D4+0x56` (FFFF852A) exist across the ROM (see matrix rows / grep evidence) — confirming it is a widely-read RAM byte snapshot. Producer/write path for FFFF852A was NOT located by symbol/literal search in this pinned listing.
- Therefore ADC0/F800/17BA/858A linkages are **NOT re-verified here** beyond V12 citation; they remain bounded/unresolved in this WO.

## Boundaries / non-claims
- ADC0 is NOT assumed to be MAF, airflow, fuel mass, injector K/dead-time, AFR/lambda, or battery voltage (no target proof).
- 0x8578 and 0x8E64 are ROM constants used by loc_50088 formula; their physical meaning is not asserted.
- sub_223FC scaling contract not fully re-derived; only call-site usage recorded.
- FFFF852A producer chain above 852A is not verified in this listing pass (no code refs found for 858A/17BA/F800 symbols).

## Evidence files
- `EVIDENCE/EL19A_WO90252_ADC0_FFFF1D04_SOURCE_V1.md` (this report)
- `EVIDENCE/EL19A_WO90252_ADC0_FFFF1D04_PATH_MATRIX_V1.tsv`
