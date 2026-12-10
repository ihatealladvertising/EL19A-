# WO90258 Population A — sink-first discovery checkpoint V4

**Status:** PARTIAL / IN_PROGRESS. Population B (158-axis census) completed separately in V3; Population A sink envelope still incomplete. No whole-ECU completeness claim. WO90258 and parent WO90232 remain IN_PROGRESS. No XML/ROM/LST/reader-source/manifest changes; this WO does not close on Population B alone.

## Target and source pins (unchanged)

- Target: `VERSA f501.bin` / FID `8CMCKRN5` / SH7058 / big-endian / 1 MiB.
- ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Pinned annotated LST: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- Working copy read for this tranche: `EVIDENCE\tmp_lst\EL19A.lst` (509,428 lines).

## Tranche V4 additions

### 1. `sub_B89FE` GBR frame resolved (V3 gap #2, first half) — CONFIRMED

The dispatcher entry chunk `loc_B8A8C` (pinned LST lines 414068–414080) pushes r8–r14/pr/macl/gbr, then:

```
000B8AA0  mov.l  off_B8BBC, r0 ; h'FFFF33DC
000B8AA2  ldc    r0, gbr
```

A full-range scan of `0xB8A00–0xB9E70` found no other `ldc _,gbr` except the epilogue restore `ldc.l @r15+,gbr` @`0xB9E38` (line 417078). **GBR = `FFFF33DC` for every PID block in the dispatch**, including blocks reached via `bsr sub_B89FE` from the staging blocks (PIDs 0x14–0x1A call sites `0xB925E, 0xB927E, 0xB929E, 0xB92CA, 0xB92F2, 0xB931A`, lines 415264–415368). Frame slots established at `0xB8AA4–0xB8ABE`: index `U16@[r15+0x10]` init 0, arg slots `@(0x14,r15)`/`@(0x18,r15)`, buffer pointer `@(0x1C,r15)`; requested PID in r9 (`extu.w r5,r9` @`0xB8AAA`); dispatch exits via `jmp loc_B9E1E` when PID ≤ 6 path taken (`0xB8AC2–0xB8AD0`).

Seven superseding input rows appended to `EL19A_WO90258_CONSUMER_INPUT_DEPENDENCY_MATRIX_V1.tsv` (**A4-IN-029..035**, status `READ_CONFIRMED_FRAME_RESOLVED`), naming the previously frame-unresolved `@(disp,gbr)` EAs:

| input_id | PC | PID | resolved EA |
|---|---|---|---|
| A4-IN-029 | 0xB9356 | 0x1F | U16[FFFF3420] = @(0x44,gbr) |
| A4-IN-030 | 0xB944C | 0x24 | U16[FFFF33FA] = @(0x1E,gbr) |
| A4-IN-031 | 0xB94E2 | 0x28 | U16[FFFF33FC] = @(0x20,gbr) |
| A4-IN-032 | 0xB9576 | 0x2C | U16[FFFF3404] = @(0x28,gbr) |
| A4-IN-033 | 0xB95CA | 0x2D | U16[FFFF3404] = @(0x28,gbr) (shared with A4-IN-032) |
| A4-IN-034 | 0xB9896 | 0x3C/0x3D | U8[FFFF3438] = @(0x5C,gbr) |
| A4-IN-035 | 0xB9CD8 | 0x4C | U16[FFFF33E2] = @(6,gbr) |

Producers of `FFFF3420/FFFF33FA/FFFF33FC/FFFF3404/FFFF3438/FFFF33E2` remain **UNRESOLVED** (snapshot-bank neighborhood; not traced in this tranche). Original V3 rows A4-IN-011/013/014/015/016/022/027 retained unchanged (additive supersession, per WO rule against rewriting historical checkpoints).

**Entry-head clarification (bounded erratum, not a re-scope):** the `sub_B89FE` head at `0xB89FE` (lines 413987–414058) is an append-bytes chunk — it writes the PID byte plus arg bytes through the buffer pointer `@(0x1C,r15)`-derived r13 with running index `@r12`, gated by `ROM[0x8A7D]` bitmask in r14 — and `rts` at `loc_B8A80`. PID cmp/eq blocks live in the dispatcher body entered at `loc_B8A8C`. PA-SINK-0004's consumer attribution ("Mode 01 PID dispatch, sub_B89FE 0xB89FE–0xB9E70") is retained as the listing's function envelope; the head-vs-body split is recorded here for future traces. Staging-block downstream handlers (PIDs 0x14–0x1A) remain unresolved.

### 2. 3D-helper index-register verification (0x22B44..0x230E8) — PARTIAL

Helper entry inventory (pinned LST): sub_22B44, sub_22B7C, sub_22BC0, sub_22C00, sub_22C38, sub_22C78, sub_22CB8, sub_22CF8, sub_22D30, sub_22D68, sub_22DA8, sub_22DE0, sub_22DF8, sub_22E10, sub_22E28, sub_22E44, sub_22E60, sub_22E7C, sub_22E98, sub_22EB4, sub_22EFC, sub_22F28, sub_22F54, sub_22F80, sub_22FAC, sub_22FD8. (No `sub_230xx` entries in this family range; the fetch core lives at `loc_231F8`.)

Two helpers read instruction-by-instruction this tranche (lines 25949–26023):

- **`sub_22B44`** (`0x22B44–0x22B72`): searches axis-1 with query reg **r5** (`mov r5,r0` @`0x22B4A`, axis ptr `extu.b r7` → r5, `jsr sub_233CC` with delay `mov #3,r4`), then axis-2 with query reg **r6** (`mov r6,r0` @`0x22B58`, axis ptr from stack arg `@(0x10+arg_0,r15)`), pops both results, tail-jumps to fetch core `loc_231F8` with `mov #4,r5` in the jmp delay slot @`0x22B72`.
- **`sub_22B7C`** (`0x22B7C–0x22BB8`): identical dual-search prologue (r5 query first, r6 query second, `r4=3` axis-type constant in both delay slots); then computes the table address inline: `mulu #4`-equivalent via `off_22BB8` (=4) on one search result, adds the other result and the table base r4, final `mov.b @r4,r0` in the `rts` delay slot @`0x22BB6`.

**Confirmed:** in both helpers the first-searched query register is **r5** and the second is **r6**; the ×4 (dim=4) scaling is applied inside the helper (22B7C) or fetch core (22B44 via `loc_231F8`, core not read this tranche). Mapping these to X/Y names per-helper beyond this is **bounded**: the remaining 24 helper entries are inventoried but their index arithmetic was not read instruction-by-instruction this tranche (a regex scan for `@(r0,rN)` first-hits returned no hits in the annotated-listing format and is recorded as a method negative, not evidence of absence). No helper result is claimed for PIDs/axes beyond sub_22B44/sub_22B7C.

### 3. New-sink search this tranche — bounded negative for SCI

Searched for a fifth sink root via the pinned listing: `SCI` register-comment stores and TDR-named stores return **zero CODE-line hits** (70 SCI-mention CODE lines are `SCI_SMR1_B`/`SCI_SMR3_B` ROM-struct loads, e.g. lines 2461, 6350, 31909; SCI access is struct-pointer indexed, so a TX-data sink cannot be named by comment scan). Absolute `FFFFF6xx/FFFFF7xx` comment-target store scan: 0 hits (stores are register-indirect). **Sink count unchanged at 4**; SCI TX remains not-yet-searched by a struct-field method (recorded as searched-and-not-found within the stated method, per WO §A.7 distinction).

## Updated Population A totals (partial inventories, not percentages)

- Sink roots: **4** (unchanged; no new root confirmed this tranche).
- Input/dependency rows: **80** (73 V3 + 7 frame-resolved V4 supersessions).
- Reachable ROM/literal sources: **24** (unchanged; frame resolution names RAM EAs, adds no ROM object).
- GBR-frame-unresolved A4-IN rows for PA-SINK-0004: **0** (all seven resolved; producers of the six named EAs remain unresolved).

## A/B join impact

Unchanged numerically: 1 A ROM source matched to B (`0x093DA`), 23 A sources absent from B, 158/158 B axes without a consumer in the current 4-sink envelope. Frame resolution affects only RAM-input naming inside PA-SINK-0004 and does not create ROM-source matches; the exact-address join method is retained.

## Remaining gaps and next action

1. Trace producers of `FFFF3420/FFFF33FA/FFFF33FC/FFFF3404/FFFF3438/FFFF33E2` only as they feed PA-SINK-0004 consequential paths; do not dispatch address-specific WOs before the join exposes a concrete dependency.
2. Trace staging-block downstream handlers for PIDs 0x14–0x1A (freeze-frame/active-test continuation past `loc_B931E`).
3. Continue sink discovery with a struct-field method for SCI TX, remaining ATU-II GR/TIER write sites beyond PA-SINK-0001/0002 channels, port output writes, and DTC/freeze storage sinks.
4. Read the remaining 24 helper entries (sub_22BC0..sub_22FD8) and fetch core `loc_231F8` instruction-by-instruction before naming X/Y index registers per helper; re-run A/B join per tranche.

No XML, ROM, LST, reader-source JSON, manifest or scanner files were changed. WO90258 and parent WO90232 remain IN_PROGRESS.
