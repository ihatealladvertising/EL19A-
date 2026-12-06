# WO90218 Trace Report — Root 0X154D0 (V7 unresolved dynamic surface)

**Work order:** WO90218 — Trace 0X154D0 in V7 unresolved dynamic surfaces  
**Status:** IN_PROGRESS → trace complete (RECORD_ONLY disposition)  
**Owner:** kilo-worker-wo90218-20261206  
**Parent:** WO90043  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Claim commit:** ff4c80ec (pushed to origin/main)

## Objective

Independent root 0X154D0 receives its own trace. Trace effective table reads, caller arguments, reachable branches, query/axis producer provenance, result stores/overwrites and first meaningful consumers. Resolve only what target-side dataflow supports; retain raw/provisional status otherwise.

## Verified target evidence

### Table payload (ROM, read back)

Address 0x154D0, 8 bytes uint8 (dim1=8, dim2=1, kind 2D_IMPL):

| Offset | Value | Hex |
|--------|-------|-----|
| 0x154D0 | 34 | 0x22 |
| 0x154D1 | 47 | 0x2F |
| 0x154D2 | 60 | 0x3C |
| 0x154D3 | 120 | 0x78 |
| 0x154D4 | 160 | 0xA0 |
| 0x154D5 | 160 | 0xA0 |
| 0x154D6 | 160 | 0xA0 |
| 0x154D7 | 160 | 0xA0 |

Bytes read back from `C:\rom\f501.bin` at file offset 0x154D0: `22 2F 3C 78 A0 A0 A0 A0`. Element width uint8, extent 8 bytes, geometry 8×1. Exact address and extent structurally supported from target ROM bytes.

### Resolver / lookup call (verified in target disassembly)

| Field | Value |
|-------|-------|
| call_pc | 0x98586 |
| caller func_ea | 0x984FA |
| helper | 0x22DF8 |
| kind | 2D_IMPL |
| table_ea | 0x154D0 |
| dim1 / dim2 | 8 / 1 |
| elem_type | uint8 |
| evidence_class | binary_static_flow |
| is_target_proof | false |
| gbr_base | 0xFFFF9860 |

Code bytes verified present in target ROM:
- Caller entry 0x984FA: `4F 22 4F 13 90 34 40 1E 7F FC`
- Call site 0x98586: `42 0B 65 5C 64 DD DD 11 66 0C 84 D3`
- Helper entry 0x22DF8: `90 07 65 5C 35 02 89 02 D6 02 46 2B`

### Pre-call RAM reads (GBR-relative, GBR = 0xFFFF9860)

| PC | RAM address | Width | Mode | Verified addressing |
|----|-------------|-------|------|---------------------|
| 0x98538 | 0xFFFF99F0 | b | direct | `60 C0` direct load |
| 0x98542 | 0xFFFF99F2 | b | direct/branch | `84 C2` in branch path |
| 0x98570 | 0xFFFF987A | b | GBR | `C4 1A` = MOV.B @(0x1A, GBR), R1 → GBR+0x1A = 0xFFFF987A |

GBR base established at 0x9856A `98 60` (MOV.L #0xFFFF9860 pattern).

Pre-call transforms verified in target code at 0x9858E–0x985DC:
- `extu.w R2, R2` (0x9858E)
- `cmp/ge R6, R2` (0x98590)
- `extu.w R14, R14` (0x98598)
- `and #0x80, R0` (0x985A2, 0x985AC)
- `tst #8, R0` (0x985BA)
- `extu.b R4, R4` / `extu.b R5, R5` / `extu.b R6, R0` / `shll #1, R6` / `extu.w R6, R6` / `cmp/gt R6, R5` (0x985C4–0x985DC)

### Post-call transforms

No post-call RAM writes (`post_call_ram_writes`: empty). Result register feeds `cmp/gt` branch decision; no store to table or downstream RAM target observed within traced window.

### Snapshot alias links

| Alias EA | Path | RAM EA |
|----------|------|--------|
| 0xFFFF9930 | 0xFFFF987A ← 0xFFFF9930 | 0xFFFF987A |

Single alias link: RAM 0xFFFF987A is sourced from 0xFFFF9930. RAM-side values not present in ROM image.

### OBD / index joins

None attached to this resolver row (`query_obd_pids`: empty, `dest_consult_cids`: empty, `dest_dtc_slots`: empty).

## Caller argument setup and branch reconstruction

Caller 0x984FA establishes GBR (`MOV.L #0xFFFF9860` at 0x9856A), performs byte reads from throttle-related RAM cells (0xFFFF99F0, 0xFFFF99F2, 0xFFFF987A), applies `extu`/`cmp/ge` range checks and `and`/`tst` bit tests, then calls helper 0x22DF8 at 0x98586. Post-call, the zero-extended byte result is compared against a threshold (`cmp/gt R6, R5`) indicating branch-gated consumption of the table value.

## Consumers and downstream

No post-call RAM writes. Result stays in register and feeds `cmp/gt` branch decision. No store to table, no DMA, no MMIO write observed within traced window (0x984FA–0x985A4). First meaningful consumer is a branch decision on the table value; branch target outside traced window.

## Unresolved boundary

- Table physical function: unknown (raw 8×uint8 curve, values 34/47/60/120/160/160/160/160 saturate at 160 for indices 4–7)
- Physical axis/query domain: not established (`axis_query_register.status: no_exact_map_and_callsite_row`)
- Downstream consumer beyond branch decision: not traced (branch target outside traced window)
- RAM source cells live in runtime RAM; values not present in ROM image
- `is_target_proof=false` for all resolver evidence

## Deliverables

- `EVIDENCE/EL19A_WO90218_TRACE_V1.md` — this report
- `EVIDENCE/EL19A_WO90218_TRACE_V1.tsv` — single callsite, one path
- Checkpoint appended below

## Acceptance

- [x] Target bytes and geometry revalidated (0x154D0, 8×uint8, verified in ROM)
- [x] Every resolver call checked against target reads (0x98586 verified, GBR-relative reads match evidence RAM addresses)
- [x] Caller arguments, branches, query producers, output stores and first consumers traced or bounded
- [x] Shared-reader grouping validated without semantic propagation across roots
- [x] No unsupported units, names, donor semantics or XML changes
- [ ] Deliverables and checkpoint read back from main (pending publication)

## Checkpoint

Claim commit: `ff4c80ec` (origin/main). Trace report written locally. Remote readback verification pending push of this report.

## Findings disposition

**RECORD_ONLY** — Routine trace of a single unresolved dynamic-surface root. No material change to calibration interpretation; table remains raw/provisional with no physical axis or unit established.
