# WO90255 — 0x0A272 result consumers FFFF1336 / FFFF120A to next sink boundary (bounded)

## Scope / constraints
- Bounded local trace only; RECORD_ONLY; no XML/ROM/LST/scanner/donor-definition edits.
- Target ROM: `VERSA f501.bin` / FID `8CMCKRN5` / SH7058 / big-endian / 1 MiB.
- ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` (1048576).
- Pinned Stage-16 listing: `C:\Users\Vivian\AppData\Local\Temp\opencode\wo90076\stage16.lst` SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- No runtime evidence / no RAM dump.

## Reuse / no-repeat (per WO + V12 errata)
- WO90228 V12 established: 0x0A272 4x4 UBYTE map result stored at FFFF8567, copied by sub_20DCE to FFFF8507 (not FFFF84D7), and read by `sub_43DA6` / `sub_43E48`. Those first-reader paths are not repeated here.
- This trace starts at the two output stores: `FFFF1336` (word, FFFF1054+0x2E2) written by `sub_43DA6`, and `FFFF120A` (word, FFFF1054+0x1B6 via gbr disp 0xDB*2) written by `sub_43E48` (and also by 0x625F6 in another routine).

## Method / denominator
- Pinned listing search for `FFFF1336/FFFF120A` symbol defs and exact access forms (`@(h'2E2,...)` with base FFFF1054 for 1336; `@((word_FFFF120A-h'FFFF1054),gbr)` / `@(h'1B6,gbr)` for 120A).
- ROM 32-bit BE pattern scan for `FF FF 13 36` and `FF FF 12 0A` (none found) — confirms no literal-pointer table refs.
- Direct context-window reads around each producer/consumer.
- Denominator: pinned-listing symbol/disp/index hits + ROM literal-pattern scan + direct block reads. Not a global computed-pointer/callback/alt-base proof.

## Branch A — FFFF1336 (UWORD, base FFFF1054 + 0x2E2)

### A.producer (already-known first consumer of 0xA272 result)
- `sub_43DA6` (0x00043DA6, pr=0x43DAC): reads 0xA272-derived input path (per V12; not re-traced), computes `r2` result, clamps to 0xFFFF (`cmp/hi 0xFFFF`), stores `mov.w r2,@(r0,r12)` at 0x43E1E with `r0=word_43EA8=h'2E2`, `r12=FFFF1054` => effective address `FFFF1054+0x2E2 = FFFF1336`.
- Width: word. Signedness: treated as unsigned by extu.w/clamp path (0xFFFF sentinel used on zero/alternate path at 0x43E0E-0x43E10).
- Guards: internal branches in sub_43DA6 (e.g. 0x43DDE bt to 0x43E0E sentinel path when `@(h'33,FFFF84D4)` byte is zero).

### A.consumer.1
- `sub_44054` (0x00044054, gbr=FFFF1054 set 0x4405E). Reads `FFFF120A` (gbr disp, 0x44066) and `FFFF1336` (index word `mov.w @(r0,r7),r5` at 0x4407A, r0=0x2E2 r7=FFFF1054).
- Formula/effect (bounded): `r2 = extu.b(FFFF1054+0x412) * extu.w(FFFF120A)` (mul.l 0x4406C). If product == 0 -> `r5 = 0xFFFF` sentinel. Else `r5 = (product / ((extu.b([0x893A]) * 60) * extu.w(FFFF1336)))` via mul/div chain (`sub_21BE4` at 0x44092). Then combines with `extu.b([0x8D03])` and `FFFF859C+0x16` through mul/scale/div (`sub_21BE4`/`sub_2240C`/`sub_21AC0`) to produce `r0` result.
- Result clamp/store: clamps to signed-byte-like range using `0x8D`/`0x7F` bounds (0x440EC..0x440FC) then stores byte `r6` to `FFFF1D12+0x29 = FFFF1D3B` at 0x44102 (`mov.b r6,@(r0,r2)`, r0=0x29, r2=FFFF1D12).
- **Sink (consequential state sink, bounded):** `FFFF1D3B` byte (RAM state). Downstream readers of FFFF1D3B observed: `sub_44E74` (0x44E94 reads 1D3B as term in calc), `sub_59F00`-region (0x59F50), `loc_5AB20` (0x5AB20 reads 1D3B and subtracts 1D4C; used in branch/gating around 0x5AB2A..), `sub_5B1F4` (0x5B21E reads 1D3B minus 1D4C into r13, clamps/uses). These are real downstream state consumers; physical meaning remains unresolved.

### A.other 0x2E2 hits (different bases, NOT FFFF1336)
- `sub_A0630` (0xA0630) stores word 0 to `FFFF2150+0x2E2` (init/clear; different base).
- `sub_A2E12` (0xA2E12) stores word r6 to `FFFF2150+0x2E2` (different base).
- `loc_5DDCE` (0x5DDCE) reads byte `FFFF2F00+0x2E2` and copies it (different base). These are not consumers of `FFFF1054+0x2E2`.

### A.boundary
- FFFF1336 has one direct proven consumer in pinned listing: `sub_44054 @0x4407A` (same FFFF1054 base). No other FFFF1054+0x2E2 read/store found. Next sink for that branch is FFFF1D3B byte state; FFFF1D3B has multiple downstream readers (listed above) but their final physical/control sink is not fully closed here (bounded stop).

## Branch B — FFFF120A (UWORD, base FFFF1054 + 0x1B6, gbr disp 0xDB)

### B.producer.1
- `sub_43E48` (0x00043E48, gbr=FFFF1054 set 0x43E5C): large computation producing clamped u16 `r2` (0..0xFFFF). Stores `mov.w r0,@(h'1B6,gbr)` at 0x44026 => effective `FFFF1054+0x1B6 = FFFF120A`.
- Guards/conditions: early exits/alternate values when `FFFF1054+0x512` < 0x2000 (sets r13=0, branches to 0x43EE2) or >=0x6000 (r13=0xFF) else scaled byte; also clamps/saturates through multiple sub_21BE4/sub_21AC0/sub_2240C steps. Final clamp to 0xFFFF at 0x4401E..0x44024.

### B.producer.2 (additional)
- `sub_625xx` region (store at 0x000625F6, gbr context from routine containing 0x625C8..): computes value and stores `mov.w r0,@(h'1B6,gbr)` at 0x625F6 => also writes FFFF120A. (This is another producer; indicates multi-producer state.)

### B.consumer.1
- `sub_44054` @0x44066: `mov.w @((word_FFFF120A-h'FFFF1054),gbr),r0` reads FFFF120A (u16) as multiplicand with `extu.b(FFFF1054+0x412)`. Feeds same chain as Branch A (see A.consumer.1). **Shared downstream sink:** FFFF1D3B byte @0x44102.

### B.boundary
- Direct listed access sites for FFFF120A in pinned listing: def 444232/444233; read 0x44066 (sub_44054); write 0x44026 (sub_43E48); write 0x625F6 (other routine). No other symbol/disp hits found. ROM literal-pointer scan found no `FF FF 12 0A`.
- Next sink for B.consumer.1 is same as A: FFFF1D3B byte. Because both 1336 and 120A feed sub_44054, branches rejoin at sub_44054 arithmetic and share sink FFFF1D3B.

## Conclusion
- **FFFF1336:** 1 proven producer (sub_43DA6@0x43E1E), 1 proven direct consumer (sub_44054@0x4407A, same FFFF1054 base). Sink = FFFF1D3B byte @sub_44054:0x44102 (consequential RAM state). Downstream FFFF1D3B readers exist (44E94/59F50/5AB20/5B21E) but physical/control meaning unresolved.
- **FFFF120A:** 2 proven producers (sub_43E48@0x44026, sub_625xx@0x625F6), 1 proven direct consumer (sub_44054@0x44066). Sink = same FFFF1D3B byte. Branches rejoin in sub_44054.
- No injector/VSL/rev-limiter/coil-drive/sensor-role claims made. No FFFF84D7 claim reopened.

## Evidence files
- `EVIDENCE/EL19A_WO90255_0A272_RESULT_SINK_FOLLOWTHROUGH_V1.md`
- `EVIDENCE/EL19A_WO90255_0A272_RESULT_CONSUMER_MATRIX_V1.tsv`
