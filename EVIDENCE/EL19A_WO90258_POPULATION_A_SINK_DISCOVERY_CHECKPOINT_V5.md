# WO90258 Population A — sink-first discovery checkpoint V5

**Status:** PARTIAL / IN_PROGRESS. Population B (158-axis census) completed separately in V3; Population A sink envelope still incomplete. No whole-ECU completeness claim. WO90258 and parent WO90232 remain IN_PROGRESS. No XML/ROM/LST/reader-source/manifest changes.

## Pins (unchanged)

- Target `VERSA f501.bin` / FID `8CMCKRN5` / SH7058 / big-endian / 1 MiB; ROM SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Pinned LST SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`; working copy `EVIDENCE\tmp_lst\EL19A.lst` (509,428 lines).

## Tranche V5 additions

### 1. Fetch core `loc_231F8` read — X/Y index convention CONFIRMED for the read helpers

`loc_231F8` (lines 27011–27062):

```
000231FE  sts     macl, r7
000231FC..23206  mulu r5, r0        ; macl = r0 * r5
00023200  add     r2, r4            ; r4 = table_base + r2
00023206  add     r0, r4            ; r4 += macl   -> cell = base + r2 + r0*dim
00023208  add     r4, r5            ; r5 = base + dim (next row)
```

followed by interpolation via `sub_231C8` over cell pairs `@r4/@(1,r4)` and `@r5/@(1,r5)` (gated by `tst r3,r3` @`0x2320E` → `loc_23238` single-cell path, and `tst r8,r8` where r8 = copy of r1 @`0x2320A`).

Entry-register derivation at the core (from the three helpers read in full):

- `sub_22B44` (lines 25949–25973): jsr1 query = **r5** (`mov r5,r0` @`0x22B4A`), result pushed; jsr2 query = **r6** (`mov r6,r0` @`0x22B58`); pops r1 then r0 ⇒ core **r0 = r5-query result (row)**, core r2/r1 derived from r6-query result (column); tail-jmp `loc_231F8` with delay `mov #4,r5` (dim=4) @`0x22B72`.
- `sub_22B7C` (lines 25981–26018): same dual-search prologue; inline core-equivalent: `mulu` by 4 (`off_22BB8`) on the r5-query result, column result added unscaled, table base in r4; final `mov.b @r4,r0` in rts delay @`0x22BB6`.
- `sub_22BC0` (lines 26020–26055): jsr1 via `sub_2344C` (UWORD axis variant) with r5 query @`0x22BC6`, result pushed last (@`0x22BD2`); jsr2 via `sub_233CC` with r6 query @`0x22BD4`; pops r0 (top = r5-query result) then r1; tail-jmp `loc_231F8`, delay `mov #4,r5` @`0x22BF0`.

**CONFIRMED for sub_22B44/sub_22B7C/sub_22BC0:** `table[row * dimX + col]` with **row index from the r5-argument search, column index from the r6-argument search** (i.e. Y=r5-arg, X=r6-arg in WO90258 query terms); dimX=4 in all three. Corroborating listing annotation at `sub_22C00` (line 26058, V32): "8x8 UBYTE lookup entry; two raw UBYTE axes searched by sub_233CC; max index 7; row stride 8; tail loc_231F8" — consistent with row-major stride = dimX. **Bounded:** the remaining 23 helper entries (sub_22C38..sub_22FD8) share the named entry pattern by family but were not read instruction-by-instruction this tranche; per-helper X/Y naming for them remains not-yet-searched, not assumed.

### 2. PID staging-block continuation (V3 gap #2, second half) — BOUNDED

Staging blocks for PIDs 0x14–0x1A (lines 415252–415369) write `@(7,r15)` = PID byte and `@r15` = `r15+0x10` (index-pointer arg), set r4 = option byte, r5 = snapshot value, r6 = `U16[FFFF1C6C]`-derived (PID 0x14/0x18) or 0, then `bsr sub_B89FE` (head append chunk). After return, control falls through to the next PID `cmp/eq` block — the staged frame slots are **arguments to the head chunk**, not a deferred buffer write inside the dispatcher. Dispatcher exit `loc_B9E1E` (lines 417060–417088): `jsr sub_B49BE` (r6=`FFFF3BA0`, r5=0x12, r4=`U8[FFFF3BA0]`), then `loc_B9E2A`: `jsr sub_B512A` (r5 = final index `@(0x10,r15)`, r4=`U8[FFFF3BA0]`), epilogue `rts` @`0xB9E4A`. **CONFIRMED:** no separate downstream freeze-frame handler inside the dispatcher consumes `@(7,r15)`/`@r15` after the head-chunk call. **Bounded stop:** whether the diagnostic caller re-reads the staged slots after the dispatcher returns (freeze-frame capture) was not traced beyond the dispatcher epilogue.

### 3. Producers of the six V4 frame-resolved EAs — bounded negative

Literal-reference scan of the pinned LST for `FFFF33E2/FFFF33FA/FFFF33FC/FFFF3404/FFFF3420/FFFF3438` in CODE lines: **0 hits each**. These EAs live in the `FFFF33DC`-based diagnostic state block (GBR frame) and are written GBR-relative or by block copy, not by absolute literal — producer attribution remains UNRESOLVED by stated method (literal scan), not proven absent.

### 4. ATU-II remaining-channel sink scan — bounded negative

Load-then-store scan (constant load `; h'FFFFF5xx/FFFFF6xx` followed within 8 lines by `mov.x @(r0,rN)` store): **0 candidates**. ATU register stores in this listing use pool-word loads / computed bases not matching the idiom (PA-SINK-0001/0002 sites were found by call-graph tracing, not this scan). No PA-SINK-0005 confirmed this tranche; sink roots remain **4**.

## Updated totals (unchanged counts; provenance improved)

- Sink roots: 4. Input rows: 80 (no new sink-linked rows this tranche). ROM sources: 24. A/B join unchanged (1 matched `0x093DA`; 23 absent; 158/158 B axes unconsumed within the 4-sink envelope).

## Remaining gaps and next action

1. Read remaining helper entries sub_22C00..sub_22FD8 instruction-by-instruction (sub_22C00 annotation already indicates 8×8/dim=8 variant) and `sub_231C8` interpolation semantics before naming X/Y per helper globally.
2. Trace diagnostic caller post-return use of staged frame slots (freeze-frame capture boundary) and producers of `FFFF33DC`-block bytes via GBR-relative writer scan.
3. Continue sink discovery: SCI TX by struct-field method, remaining ATU-II GR/TIER sites by call-graph method, port outputs, DTC/freeze storage; re-run A/B join per tranche.

No XML, ROM, LST, reader-source JSON, manifest or scanner files were changed. WO90258 and parent WO90232 remain IN_PROGRESS.
