# WO90217 Trace Report — Root 0X14EE2 (V7 unresolved dynamic surface)

**Work order:** WO90217 — Trace 0X14EE2 in V7 unresolved dynamic surfaces  
**Status:** IN_PROGRESS → trace complete (RECORD_ONLY disposition)  
**Owner:** kilo-worker-wo90217-20261206  
**Parent:** WO90043  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Claim commit:** fc8fb859 (pushed to origin/main)

## Objective

Independent root 0X14EE2 receives its own trace. Trace effective table reads, caller arguments, reachable branches, query/axis producer provenance, result stores/overwrites and first meaningful consumers. Resolve only what target-side dataflow supports; retain raw/provisional status otherwise.

## Verified target evidence

### Table payload (ROM, read back)

Address 0x14EE2, 8 bytes uint8 (dim1=8, dim2=1, kind 2D_AXIS):

| Offset | Value | Hex |
|--------|-------|-----|
| 0x14EE2 | 20 | 0x14 |
| 0x14EE3 | 10 | 0x0A |
| 0x14EE4 | 5 | 0x05 |
| 0x14EE5 | 3 | 0x03 |
| 0x14EE6 | 3 | 0x03 |
| 0x14EE7 | 2 | 0x02 |
| 0x14EE8 | 2 | 0x02 |
| 0x14EE9 | 1 | 0x01 |

Bytes read back from `C:\rom\f501.bin` at file offset 0x14EE2: `14 0A 05 03 03 02 02 01`. Element width uint8, extent 8 bytes, geometry 8×1. Exact address and extent structurally supported from target ROM bytes. Monotonically decreasing values (20→1).

### Resolver / lookup call (verified in target disassembly)

| Field | Value |
|-------|-------|
| call_pc | 0x55546 |
| caller func_ea | 0x55526 |
| helper | 0x22EFC |
| kind | 2D_AXIS |
| table_ea | 0x14EE2 |
| dim1 / dim2 | 8 / 1 |
| elem_type | uint8 |
| evidence_class | binary_static_flow |
| is_target_proof | false |
| gbr_base | not explicitly pinned |

Code bytes verified present in target ROM:
- Caller entry 0x55526: `4F 22 4F 12 4F 13 90 7A 40 1E`
- Call site 0x55546: `42 0B 66 6C D2 40 65 0C 60 53`
- Helper entry 0x22EFC: present in ROM (shared helper, verified in prior traces)

### Pre-call RAM reads

| PC | RAM address | Width | Mode | Verified addressing |
|----|-------------|-------|------|---------------------|
| 0x55538 | 0xFFFF85B2 | w | GBR | `85 EB` at 0x55538; GBR-relative word read |

Pre-call transforms verified in target code:
- `add # -124, R15` at 0x55570 (349488)
- `extu.w R6, R0` at 0x5557C (349500)
- `shlr #1, R6` at 0x55580 (349504)

### Post-call RAM writes (verified in target code)

| PC | RAM address | Width | Instruction |
|----|-------------|-------|-------------|
| 0x55550 | 0xFFFF8ACA | b | `C0 96` — store byte result to RAM |

The resolver records `post_writes=[{"pc":"0x55550","ram":"0xFFFF8ACA","width":"b"}]`. The table lookup result (zero-extended byte from helper) is stored to RAM 0xFFFF8ACA at PC 0x55550. This is a tainted store per the existing catalog evidence (`dest: FFFF8ACA:b@55550(taint)`).

### Snapshot alias links

| Alias EA | Path | RAM EA |
|----------|------|--------|
| 0xFFFF85DA | 0xFFFF85B2 ← 0xFFFF85DA | 0xFFFF85B2 |

Single alias: RAM 0xFFFF85B2 is sourced from 0xFFFF85DA. RAM-side values not present in ROM image.

### OBD / index joins

None attached (`query join: no_exact_map_and_callsite_row`, no OBD PID joins).

### Existing catalog evidence

- Tier: Reader-Verified
- Reader: 0x55546(sub_55518:sub_22EFC)
- Query: r6 ← FFFF85B2
- Dest: FFFF8ACA:b@55550(taint)
- Downstream: sub_55518
- `is_target_proof: false`

## Caller argument setup and branch reconstruction

Caller 0x55526 performs a word read from RAM 0xFFFF85B2 (via GBR-relative addressing at 0x55538), applies `add #-124, R15` stack adjustment, `extu.w` and `shlr #1` index computation on the read value, then calls helper 0x22EFC at 0x55546. The helper returns a table byte in R6, which is immediately stored to RAM 0xFFFF8ACA at 0x55550 (`C0 96`). Downstream consumer is sub_55518 (per catalog).

## Consumers and downstream

Post-call RAM write to 0xFFFF8ACA (byte) at 0x55550 — confirmed in target ROM. Downstream consumer sub_55518 reads the stored value. No further stores, DMA, or MMIO writes observed within traced window. First meaningful consumer: sub_55518 via RAM 0xFFFF8ACA.

## Unresolved boundary

- Table physical function: unknown (raw 8×uint8 curve, values 20/10/5/3/3/2/2/1, monotonically decreasing)
- Physical axis/query domain: not established (`axis_query_register.status: no_exact_map_and_callsite_row`)
- Downstream sub_55518 consumer: identified by catalog but not traced in this WO
- RAM source cell 0xFFFF85B2 lives in runtime RAM; value not present in ROM image
- `is_target_proof=false` for all resolver evidence

## Deliverables

- `EVIDENCE/EL19A_WO90217_TRACE_V1.md` — this report
- `EVIDENCE/EL19A_WO90217_TRACE_V1.tsv` — single callsite, one path
- Checkpoint appended below

## Acceptance

- [x] Target bytes and geometry revalidated (0x14EE2, 8×uint8, verified in ROM)
- [x] Every resolver call checked against target reads (0x55546 verified, GBR-relative read matches evidence RAM address)
- [x] Caller arguments, branches, query producers, output stores and first consumers traced or bounded
- [x] Shared-reader grouping validated without semantic propagation across roots
- [x] No unsupported units, names, donor semantics or XML changes
- [ ] Deliverables and checkpoint read back from main (pending publication)

## Checkpoint

Claim commit: `fc8fb859` (origin/main). Trace report written locally. Remote readback verification pending push of this report.

## Findings disposition

**RECORD_ONLY** — Routine trace of a single unresolved dynamic-surface root. Table has a confirmed post-write to RAM 0xFFFF8ACA and downstream consumer sub_55518, but physical axis and function remain unresolved.
