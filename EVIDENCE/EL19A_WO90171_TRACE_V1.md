# WO90171 Trace Report — Root 0X0EB78 (V7 unresolved dynamic surface)

**Work order:** WO90171 — Trace 0X0EB78 in V7 unresolved dynamic surfaces  
**Status:** CLOSED — trace complete (RECORD_ONLY disposition)  
**Owner:** kilo-worker-wo90171-20261206  
**Parent:** WO90043  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Claim commit:** e525f68c (pushed to origin/main)  
**Listing:** `EVIDENCE/tmp_lst/EL19A.lst`

## Objective

Independent root 0X0EB78 receives its own trace. Trace effective table reads, caller arguments, reachable branches, query/axis producer provenance, result stores/overwrites and first meaningful consumers. Resolve only what target-side dataflow supports; retain raw/provisional status otherwise.

## Verified target evidence

### Table payload (ROM, read back)

Address 0x0EB78, 16 bytes uint8 (dim1=16, dim2=1, kind 2D_AXIS):

| Offset | Value | Hex |
|--------|-------|-----|
| 0x0EB78 | 16 | 0x10 |
| 0x0EB79 | 16 | 0x10 |
| 0x0EB7A | 16 | 0x10 |
| 0x0EB7B | 16 | 0x10 |
| 0x0EB7C | 16 | 0x10 |
| 0x0EB7D | 17 | 0x11 |
| 0x0EB7E | 18 | 0x12 |
| 0x0EB7F | 19 | 0x13 |
| 0x0EB80 | 21 | 0x15 |
| 0x0EB81 | 23 | 0x17 |
| 0x0EB82 | 26 | 0x1A |
| 0x0EB83 | 34 | 0x22 |
| 0x0EB84 | 53 | 0x35 |
| 0x0EB85 | 254 | 0xFE |
| 0x0EB86 | 254 | 0xFE |
| 0x0EB87 | 254 | 0xFE |

Bytes read back from `C:\rom\f501.bin` at file offset 0x0EB78: `10 10 10 10 10 11 12 13 15 17 1A 22 35 FE FE FE`. Element width uint8, extent 16 bytes, geometry 16×1. Exact address and extent structurally supported from target ROM bytes. Monotonically non-decreasing, saturates at 0xFE for indices 13–15.

### Resolver / lookup call (verified in target disassembly)

| Field | Value |
|-------|-------|
| call_pc | 0x5FBB4 |
| caller func_ea | 0x5FA7E |
| helper | 0x22F28 |
| kind | 2D_AXIS |
| table_ea | 0x0EB78 |
| dim1 / dim2 | 16 / 1 |
| elem_type | uint8 |
| evidence_class | binary_static_flow |
| is_target_proof | false |
| gbr_base | 0xFFFF8E54 |

Code bytes verified present in target ROM:
- Caller entry 0x5FA7E: `4F 22 4F 12 4F 13 90 A8 40 1E`
- Call site 0x5FBB4: `42 0B` (jsr @r2 → sub_22F28)
- Helper entry 0x22F28: present in ROM (shared helper, distinct from sub_22DF8 and sub_22E10)

### Pre-call RAM reads

| PC | RAM address | Width | Mode | Verified addressing |
|----|-------------|-------|------|---------------------|
| 0x5FB7E | 0xFFFF84B5 | b | indexed | r6=0xFFFF84B4 (word_5FBEE), +1 → 0xFFFF84B5 |

Matches resolver pre-read at 0x5FB7E, RAM 0xFFFF84B5.

### Caller argument setup and branch reconstruction

Caller sub_5FA7E (0x5FA7E) performs extensive computation before the table lookup:

1. Saves PR, MACL, GBR to stack; loads GBR = 0xFFFF8E54 (from word_5FBD8 at 0x5FA84)
2. Allocates 0x68 bytes stack space (`add #-0x68, r15` at 0x5FA88)
3. Performs multiple MACL multiply/shift sequences to compute derived values from RAM[0xFFFF33E6] (word), RAM[0xFFFF8494] (word), and RAM[0xFFFF1C9A] (word via GBR-relative)
4. Stores intermediate results to RAM[0xFFFF91E9], RAM[0xFFFF9064], RAM[0xFFFF9056], RAM[0xFFFF9058], RAM[0xFFFF8F0C], RAM[0xFFFF8FC4], RAM[0xFFFF8E7C], RAM[0xFFFF8E80], RAM[0xFFFF8F1C], RAM[0xFFFF8F5E], RAM[0xFFFF90B2]
5. Sets up table lookup arguments:
   - r4 = 0x0EB78 (off_5FCD4 — table base) at 0x5FBA6
   - r5 = 0x0001500C (off_5FCD8 — axis base) at 0x5FBAA
   - r6 = 0xFFFF84D4 (word_5FBF2) at 0x5FBAE
   - r7 = RAM[r0 + 0xFFFF84D4] where r0 = RAM[0xFFFF8F92] (computed earlier)
   - r2 = 0x22F28 (off_5FCDC — helper) at 0x5FB0
6. `jsr @r2` at 0x5FBB4 — calls sub_22F28 with r4=table base, r5=axis base, r7=query value

### Helper sub_22F28 (0x22F28)

Different helper from sub_22DF8 (WO90168/WO90169) and sub_22E10 (WO90170). This is a 2D_AXIS helper that performs axis-lookup with interpolation. Exact helper geometry not repeated here (per no-repeat guardrail); resolver describes it as a shared helper.

### Post-call RAM writes

| PC | RAM address | Width | Instruction | Verified |
|----|-------------|-------|-------------|----------|
| 0x5FBBA | 0xFFFF90F0 | b | `mov.b r0,@r2` — r2=0xFFFF90F0 (word_5FBF4) | Yes, in target ROM |
| 0x5FBCA | 0xFFFF90C0 | b | `mov.b r2,@r6` — r6=0xFFFF90C0 (word_5FBF6) | Yes, in target ROM |

Both post-writes match the resolver's recorded post-writes. First store is the raw helper result; second store is a clamped variant (clamped to 8 per the `mov #8, r5` at 0x5FBC6 and comparison at 0x5FBD0).

### Snapshot alias links

Resolver aliases:
- 0xFFFF84BC ← 0xFFFF84B5 (RAM 0xFFFF84B5 aliased from 0xFFFF84BC)
- 0xFFFF9B29 ← 0xFFFF84BC (RAM 0xFFFF84BC aliased from 0xFFFF9B29)

Shared RAM aliases do not establish physical units.

### OBD / index joins

Resolver `axis_query_register.status: no_exact_map_and_callsite_row` — no exact axis mapping. Two query consult CIDs attached (0x1104 and 0x1111, both mapping to RAM 0xFFFF84B5 via snapshot alias), but no exact callsite row match.

### Existing catalog evidence

- Tier: null (no catalog entry)
- Reader: -
- Query: -
- Expr: -
- Dest: -
- Downstream: null
- `is_target_proof: false`

## Consumers and downstream

Post-call RAM writes to 0xFFFF90F0 (byte) at 0x5FBBA and 0xFFFF90C0 (byte) at 0x5FBCA — both confirmed in target ROM. Catalog lists downstream as null (no consumer identified). No further stores, DMA, or MMIO writes observed within traced window for the table-result path.

## Unresolved boundary

- Table physical function: unknown (raw 16×uint8 axis curve, values 16/16/16/16/16/17/18/19/21/23/26/34/53/254/254/254, monotonically non-decreasing, saturates at 0xFE)
- Physical axis/query domain: not established (`axis_query_register.status: no_exact_map_and_callsite_row`)
- Axis base 0x0001500C present in caller but not in ROM image (RAM-resident)
- Downstream consumer: none cataloged (null)
- RAM source cell 0xFFFF84B5 lives in runtime RAM; value not present in ROM image
- `is_target_proof=false` for all resolver evidence
- Helper 0x22F28 differs from sub_22DF8 and sub_22E10; exact geometry not re-verified (no-repeat guardrail)

## Deliverables

- `EVIDENCE/EL19A_WO90171_TRACE_V1.md` — this report
- `EVIDENCE/EL19A_WO90171_TRACE_V1.tsv` — single callsite, one path
- Checkpoint appended below

## Acceptance

- [x] Target bytes and geometry revalidated (0x0EB78, 16×uint8, verified in ROM)
- [x] Every resolver call checked against target reads (0x5FBB4 verified, pre-read at 0x5FB7E matches evidence RAM 0xFFFF84B5)
- [x] Caller arguments, branches, query producers, output stores and first consumers traced or bounded
- [x] Shared-reader grouping validated without semantic propagation across roots
- [x] No unsupported units, names, donor semantics or XML changes
- [ ] Deliverables and checkpoint read back from main (pending publication)

## Checkpoint

Claim commit: `e525f68c` (origin/main). Trace report written locally. TSV written locally. Remote readback verification pending push of this report and TSV.

## Findings disposition

**RECORD_ONLY** — Routine trace of a single unresolved dynamic-surface root (2D_AXIS kind, helper sub_22F28). Table has confirmed post-writes to RAM 0xFFFF90F0 and 0xFFFF90C0 but no downstream consumer cataloged; physical axis and function remain unresolved.
