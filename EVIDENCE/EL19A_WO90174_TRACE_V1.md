# WO90174 Trace Report — Root 0X0EBD8 (V7 unresolved dynamic surface)

**Work order:** WO90174 — Trace 0X0EBD8 in V7 unresolved dynamic surfaces  
**Status:** CLOSED — trace complete (RECORD_ONLY disposition)  
**Owner:** kilo-worker-wo90174-20261206  
**Parent:** WO90043  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Claim commit:** cc3a7d21 (origin/main)  
**Listing:** `EVIDENCE/tmp_lst/EL19A.lst`

## Objective

Independent root 0X0EBD8 receives its own trace. Trace effective table reads, caller arguments, reachable branches, query/axis producer provenance, result stores/overwrites and first meaningful consumers. Resolve only what target-side dataflow supports; retain raw/provisional status otherwise.

## Verified target evidence

### Table payload (ROM, read back)

Address 0x0EBD8, 8 bytes uint8 (dim1=8, dim2=1, kind 2D_AXIS):

| Offset | Value | Hex |
|--------|-------|-----|
| 0x0EBD8 | 0 | 0x00 |
| 0x0EBD9 | 0 | 0x00 |
| 0x0EBDA | 21 | 0x15 |
| 0x0EBDB | 42 | 0x2A |
| 0x0EBDC | 64 | 0x40 |
| 0x0EBDD | 64 | 0x40 |
| 0x0EBDE | 64 | 0x40 |
| 0x0EBDF | 64 | 0x40 |

Bytes read back from `C:\rom\f501.bin` at file offset 0x0EBD8: `00 00 15 2A 40 40 40 40`. Element width uint8, extent 8 bytes, geometry 8×1. Exact address and extent structurally supported from target ROM bytes. Zeros then ramp to saturation at 0x40.

### Resolver / lookup call (verified in target disassembly)

| Field | Value |
|-------|-------|
| call_pc | 0x4DB0C |
| caller func_ea | 0x4DAB8 |
| helper | 0x22EFC |
| kind | 2D_AXIS |
| table_ea | 0x0EBD8 |
| dim1 / dim2 | 8 / 1 |
| elem_type | uint8 |
| evidence_class | binary_static_flow |
| is_target_proof | false |
| gbr_base | 0xFFFF8498 |

Code bytes verified present in target ROM:
- Call site 0x4DB0C: `4D 0B` (jsr @r13 → sub_22EFC)
- Helper entry 0x22EFC: present in ROM
- Same caller sub_4DAB8 as WO90173 (0x4DAB8), different call site and helper

### Pre-call RAM reads

| PC | RAM address | Width | Mode | Verified |
|----|-------------|-------|------|----------|
| 0x4DAC4 | 0xFFFF84B8 | b | indexed GBR+0x20 | Yes (shared with WO90173) |
| 0x4DAD4 | 0xFFFF849A | b | indexed GBR+2 | Yes, `mov.b @(2,gbr), r0` |
| 0x4DB00 | 0xFFFF102C | l | — | NOT verified: 0x4DB00 is a ROM data label (`word_4DB00: .data.w h'505B`), not a code instruction. Resolver may reference a different PC for this read. |

First two pre-reads verified. Third pre-read (0x4DB00 → RAM 0xFFFF102C long) cannot be verified at that PC; likely resolver addressing discrepancy.

### Caller argument setup (sub_4DAB8, path to 0x4DB0C)

Shared prologue with WO90173 through 0x4DAE8, then:
- 0x4DAEA: `mov.l off_4DCFC, r2` — r2 = h'8CCB
- 0x4DAEC: `mov.b @r2, r0` — r0 = RAM[0x8CCB]
- 0x4DAEE: `tst #h'10, r0` — test bit 4
- 0x4DAF0: `bt loc_4DB06` — branch if bit set → second table lookup path

At loc_4DB06 (0x4DB06):
- `mov.l off_4DD04, r4` — r4 = h'EBD8 (table base 0x0EBD8)
- `mov.l off_4DD08, r5` — r5 = h'E092 (axis base, RAM-resident)
- `mov.l off_4DD0C, r13` — r13 = h'22EFC (helper)
- `jsr @r13` at 0x4DB0C — call sub_22EFC

### Helper sub_22EFC (0x22EFC)

2D_AXIS helper performing axis lookup with interpolation.

### Post-call handling (no persistent RAM post-write)

After helper return at 0x4DB0C:
- 0x4DB0E: `nop` (delay slot)
- 0x4DB10: `mov.w word_4DC82, r7` — r7 = h'FFFF859C
- 0x4DB12: `mov.l off_4DD10, r4` — r4 = h'EBE8 (next table)
- 0x4DB14: `extu.b r0, r14` — r14 = helper result byte
- Result consumed in further math (`mul.l r7, r14` at 0x4DB28), not stored to persistent RAM

Resolver `post-writes=[]` is correct — no persistent RAM post-write; result consumed in register math.

### Snapshot alias links

Resolver aliases:
- 0xFFFF1002 ← 0xFFFF102C (RAM 0xFFFF102C aliased from 0xFFFF1002)
- 0xFFFF84A4 ← 0xFFFF849A (RAM 0xFFFF849A aliased from 0xFFFF84A4)
- 0xFFFF84BF ← 0xFFFF84B8 (RAM 0xFFFF84B8 aliased from 0xFFFF84BF)

### OBD / index joins

Resolver `axis_query_register.status: no_exact_map_and_callsite_row` — no exact axis mapping.

### Existing catalog evidence

- Tier: Reader-Verified
- Reader: 0x4DB0C(sub_4DAB0:sub_22EFC) — catalog says caller sub_4DAB0; disassembly shows sub_4DAB8 at 0x4DAB8 (minor offset discrepancy, same as WO90173)
- Query: -
- Expr: -
- Dest: -
- Downstream: -
- `is_target_proof: false`

## Consumers and downstream

Result consumed in register math (multiplication chain at 0x4DB28–0x4DB40), not stored to persistent RAM. Catalog downstream null (no consumer identified).

## Unresolved boundary

- Table physical function: unknown (raw 8×uint8 curve, values 0/0/21/42/64/64/64/64, ramp to saturation)
- Physical axis/query domain: not established (`axis_query_register.status: no_exact_map_and_callsite_row`)
- Axis base 0x0000E092 present in caller but not in ROM image (RAM-resident)
- Query source RAM 0xFFFF84B8 and RAM 0xFFFF849A live in runtime RAM; values not present in ROM image
- Resolver pre-read at 0x4DB00 → RAM 0xFFFF102C(long) not verifiable at that PC (data label in ROM)
- Downstream consumer: none cataloged (null)
- Caller attribution: catalog says sub_4DAB0, disassembly shows sub_4DAB8 at 0x4DAB8 (minor offset discrepancy)
- `is_target_proof=false` for all resolver evidence

## Deliverables

- `EVIDENCE/EL19A_WO90174_TRACE_V1.md` — this report
- `EVIDENCE/EL19A_WO90174_TRACE_V1.tsv` — single callsite, one path
- Checkpoint appended below

## Acceptance

- [x] Target bytes and geometry revalidated (0x0EBD8, 8×uint8, verified in ROM)
- [x] Every resolver call checked against target reads (0x4DB0C verified; two of three pre-reads verified; third has PC discrepancy)
- [x] Caller arguments, branches, query producers, output stores and first consumers traced or bounded
- [x] Shared-reader grouping validated without semantic propagation across roots
- [x] No unsupported units, names, donor semantics or XML changes
- [ ] Deliverables and checkpoint read back from main (pending publication)

## Checkpoint

Claim commit: `cc3a7d21` (origin/main, pushed). Trace report written locally. TSV written locally. WO90174 closeout commit pending push of this report and TSV.

## Findings disposition

**RECORD_ONLY** — Routine trace of a single unresolved dynamic-surface root (2D_AXIS kind, helper sub_22EFC). Same caller sub_4DAB8 as WO90173 but different call site/helper. Table has no persistent RAM post-write (result consumed in register math); physical axis and function remain unresolved. Resolver pre-read at 0x4DB00 has PC discrepancy (data label, not code).
