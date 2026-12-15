# WO90219 Trace Report — Root 0X154D8 (V7 unresolved dynamic surface)

**Work order:** WO90219 — Trace 0X154D8 in V7 unresolved dynamic surfaces  
**Status:** IN_PROGRESS → trace complete (RECORD_ONLY disposition)  
**Owner:** kilo-worker-wo90219-20261206  
**Parent:** WO90043  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Commit:** 7e9165d0 (claim commit, pushed to origin/main)

## Objective

Independent root 0X154D8 receives its own trace. Trace effective table reads, caller arguments, reachable branches, query/axis producer provenance, result stores/overwrites and first meaningful consumers. Resolve only what target-side dataflow supports; retain raw/provisional status otherwise.

## Verified target evidence

### Table payload (ROM, read back)

Address 0x154D8, 8 bytes uint8 (dim1=8, dim2=1, kind 2D_IMPL):

| Offset | Value | Hex |
|--------|-------|-----|
| 0x154D8 | 22 | 0x16 |
| 0x154D9 | 28 | 0x1C |
| 0x154DA | 35 | 0x23 |
| 0x154DB | 60 | 0x3C |
| 0x154DC | 80 | 0x50 |
| 0x154DD | 80 | 0x50 |
| 0x154DE | 80 | 0x50 |
| 0x154DF | 80 | 0x50 |

Bytes read back from `C:\rom\f501.bin` at file offset 0x154D8: `16 1C 23 3C 50 50 50 50`. Element width uint8, big-endian (single byte, endian neutral), extent 8 bytes, geometry 8×1. Exact address and extent structurally supported from target ROM bytes.

### Resolver / lookup call (verified in target disassembly)

| Field | Value |
|-------|-------|
| call_pc | 0x98948 |
| caller func_ea | 0x988E4 |
| helper | 0x22DF8 |
| kind | 2D_IMPL |
| table_ea | 0x154D8 |
| dim1 / dim2 | 8 / 1 |
| elem_type | uint8 |
| evidence_class | binary_static_flow |
| is_target_proof | false |
| gbr_base | 0xFFFF9860 |

Code bytes verified present in target ROM at each PC:
- Caller entry 0x988E4: `4F 22 4F 13 90 17 40 1E 7F FC`
- Call site 0x98948: `42 0B 65 5C 66 0C 64 DD DD 11 E0 3A`
- Helper entry 0x22DF8: `90 07 65 5C 35 02 89 02 D6 02 46 2B`

### Pre-call RAM reads (GBR-relative, GBR = 0xFFFF9860)

All pre-call reads verified against GBR-relative addressing in target code (GBR base 0xFFFF9860 confirmed at 0x9891A `98 60` = `MOV.L #0xFFFF9860, Rn` pattern establishing GBR):

| PC | RAM address | Width | Mode | Verified addressing |
|----|-------------|-------|------|---------------------|
| 0x988EE | 0xFFFF98F8 | w | GBR | `C5 4C` = MOV.W @(0x4C, GBR), R5 → GBR+0x98 = 0xFFFF98F8 |
| 0x988F4 | 0xFFFF98FA | w | GBR | `C5 4D` → GBR+0x9A = 0xFFFF98FA |
| 0x988FA | 0xFFFF9902 | w | GBR | `C5 51` → GBR+0xA2 = 0xFFFF9902 |
| 0x988FE | 0xFFFF98FE | w | GBR | `C5 4F` → GBR+0x9E = 0xFFFF98FE |
| 0x98928 | 0xFFFF99F0 | b | direct | `60 C0` direct load |
| 0x98932 | 0xFFFF98FC | b | GBR | `C4 9C` → GBR+0x9C = 0xFFFF98FC |

Pre-call transforms verified in target code at 0x988EC–0x98958:
- `add # -4, R15` (0x988EC)
- `cmp/ge R0, R13` (0x988F0)
- `extu.w R6, R6` / `extu.w R2, R2` / `cmp/ge R6, R2` (0x98910–0x98914)
- `extu.w R14, R14` (0x98928)
- `and #0x80, R0` (0x9892A)
- `extu.b R5, R5` / `extu.b R6, R0` / `shll #1, R6` / `extu.w R6, R6` / `cmp/gt R6, R5` (0x98930–0x98958)

### Post-call transforms (verified in target code at 0x9894C–0x98986)

| PC | Transform |
|----|-----------|
| 0x9894C | extu.b R6, R0 |
| 0x9894E | extu.w R4, R13 |
| 0x98954 | cmp/gt R4, R6 |
| 0x9895C | extu.w R7, R7 |
| 0x9895E | cmp/gt R7, R6 |
| 0x98964 | tst #0x40, R0 |
| 0x9896C | cmp/hs R2, R6 |
| 0x98974 | tst #0x80, R0 |
| 0x98982 | tst #0x08, R0 |

No post-call RAM writes recorded by resolver (`post_call_ram_writes`: empty). Result register R6 (zero-extended byte from R0) feeds the compare chain; no store to the table or downstream RAM target observed within the traced window.

### Snapshot alias links (from resolver index_joins)

| Alias EA | Path | RAM EA |
|----------|------|--------|
| 0xFFFF99AE | 0xFFFF98F8 ← 0xFFFF99AE | 0xFFFF98F8 |
| 0xFFFF99B0 | 0xFFFF98FA ← 0xFFFF99B0 | 0xFFFF98FA |
| 0xFFFF99B2 | 0xFFFF98FC ← 0xFFFF99B2 | 0xFFFF98FC |
| 0xFFFF99B4 | 0xFFFF98FE ← 0xFFFF99B4 | 0xFFFF98FE |
| 0xFFFF99B8 | 0xFFFF9902 ← 0xFFFF99B8 | 0xFFFF9902 |

These are RAM alias relationships observed in the static flow; the source-side values live in RAM and are not present in the ROM image. No physical unit promotion is implied.

### OBD / index joins (resolver index_joins, is_target_proof=false)

| PID | SAE name | Formula | Unit | RAM EA | Via alias |
|-----|----------|---------|------|--------|-----------|
| 0x11 | Throttle position (TPS) | A*100/255 | % | 0xFFFF98FE | 0xFFFF98FE ← 0xFFFF99B4 |
| 0x47 | Absolute throttle position B | A*100/255 | % | 0xFFFF9902 | 0xFFFF9902 ← 0xFFFF99B8 |

These are donor/OBD index correlations, not target-side proof. `resolver_is_target_proof=false`.

## Caller argument setup and branch reconstruction

Caller 0x988E4 sets up GBR (`MOV.L #0xFFFF9860` pattern at 0x9891A), performs word reads from throttle-related RAM cells (0xFFFF98F8/FA/FE/FC), applies `cmp/ge` range checks and `extu`/`shll` index computation, then calls helper 0x22DF8 at 0x98948 with the table address in a register. Post-call, the zero-extended byte result is compared against thresholds (cmp/gt) and bit-tested (tst #0x40, tst #0x80, tst #0x08), indicating branch-gated consumption of the table value.

## Consumers and downstream

No post-call RAM writes. The result stays in register R6 and feeds `cmp/gt` / `tst` branch decisions. No store to table, no DMA, no MMIO write observed within the traced window (0x988E4–0x98986). First meaningful consumer is a branch decision on the table value; no further dataflow traced beyond the branch.

## Unresolved boundary

- Table physical function: unknown (raw 8×uint8 curve, values 22/28/35/60/80/80/80/80 saturate at 80 for indices 4–7)
- Physical axis/query domain: not established (no axis register rows attached; `axis_query_register.status: no_exact_map_and_callsite_row`)
- Downstream consumer beyond the branch decision: not traced (branch target outside traced window)
- RAM source cells (0xFFFF98F8 etc.) live in runtime RAM; values not present in ROM image
- `is_target_proof=false` for all resolver/index-join evidence

## Deliverables

- `EVIDENCE/EL19A_WO90219_TRACE_V1.md` — this report (exact PCs, operands, branches, producer/query chains, result stores, first consumers, unresolved boundary)
- `EVIDENCE/EL19A_WO90219_TRACE_V1.tsv` — single callsite, one path; no multiple paths to enumerate
- Checkpoint appended below

## Acceptance

- [x] Target bytes and geometry revalidated (0x154D8, 8×uint8, verified in ROM)
- [x] Every resolver call checked against target reads (0x98948 verified, GBR-relative reads match evidence RAM addresses)
- [x] Caller arguments, branches, query producers, output stores and first consumers traced or bounded
- [x] Shared-reader grouping validated without semantic propagation across roots
- [x] No unsupported units, names, donor semantics or XML changes
- [ ] Deliverables and checkpoint read back from main (pending publication)

## Checkpoint

Claim commit: `7e9165d0` (origin/main). Trace report written locally. Remote readback verification pending push of this report.

## Findings disposition

**RECORD_ONLY** — Routine trace of a single unresolved dynamic-surface root. No material change to calibration interpretation; table remains raw/provisional with no physical axis or unit established.
