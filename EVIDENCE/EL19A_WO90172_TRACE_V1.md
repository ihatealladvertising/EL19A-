# WO90172 Trace Report — Root 0X0EBC0 (V7 unresolved dynamic surface)

**Work order:** WO90172 — Trace 0X0EBC0 in V7 unresolved dynamic surfaces  
**Status:** CLOSED — trace complete (RECORD_ONLY disposition)  
**Owner:** kilo-worker-wo90172-20261206  
**Parent:** WO90043  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Claim commit:** 8eb2a802 (origin/main)  
**Listing:** `EVIDENCE/tmp_lst/EL19A.lst`

## Objective

Independent root 0X0EBC0 receives its own trace. Trace effective table reads, caller arguments, reachable branches, query/axis producer provenance, result stores/overwrites and first meaningful consumers. Resolve only what target-side dataflow supports; retain raw/provisional status otherwise.

## Verified target evidence

### Table payload (ROM, read back)

Address 0x0EBC0, 8 bytes uint8 (dim1=8, dim2=1, kind 2D_AXIS):

| Offset | Value | Hex |
|--------|-------|-----|
| 0x0EBC0 | 0 | 0x00 |
| 0x0EBC1 | 4 | 0x04 |
| 0x0EBC2 | 12 | 0x0C |
| 0x0EBC3 | 22 | 0x16 |
| 0x0EBC4 | 30 | 0x1E |
| 0x0EBC5 | 36 | 0x24 |
| 0x0EBC6 | 38 | 0x26 |
| 0x0EBC7 | 40 | 0x28 |

Bytes read back from `C:\rom\f501.bin` at file offset 0x0EBC0: `00 04 0C 16 1E 24 26 28`. Element width uint8, extent 8 bytes, geometry 8×1. Exact address and extent structurally supported from target ROM bytes. Monotonically increasing.

### Resolver / lookup call (verified in target disassembly)

| Field | Value |
|-------|-------|
| call_pc | 0xA960A |
| caller func_ea | 0xA95EC |
| helper | 0x22EFC |
| kind | 2D_AXIS |
| table_ea | 0x0EBC0 |
| dim1 / dim2 | 8 / 1 |
| elem_type | uint8 |
| evidence_class | binary_static_flow |
| is_target_proof | false |
| gbr_base | N/A (no GBR-relative addressing in caller) |

Code bytes verified present in target ROM:
- Caller entry 0xA95EC: `4F 22` (sts.l pr, @-r15)
- Call site 0xA960A: `42 0B` (jsr @r2 → sub_22EFC)
- Helper entry 0x22EFC: present in ROM

### Pre-call RAM reads

Resolver pre-reads: [] (none verified). No RAM reads of query/axis values occur before the helper call in sub_A95EC.

### Caller argument setup (sub_A95EC, 0xA95EC)

1. `sts.l pr, @-r15` at 0xA95EC — save return address
2. `extu.b r4, r2` at 0xA95EE — zero-extend byte from r4 into r2
3. `exts.w r2, r2` at 0xA95F0 — sign-extend word
4. `neg r2, r6` at 0xA95F2 — negate → r6
5. `mov.w word_A9668, r2` at 0xA95F4 — r2 = h'FFFFFF42
6. `exts.w r6, r6` at 0xA95F6 — sign-extend r6
7. `cmp/ge r2, r6` at 0xA95F8 — compare r6 >= h'FFFFFF42 (-190)
8. `bt loc_A9600` at 0xA95FA — branch if r6 >= -190
   - loc_A9600: `mov #unk_FFFFFFBE, r2` (-66), `add r2, r6` → r6 += -66
9. `bra loc_A9604` (fall through)
   - loc_A9604: table/axis/helper setup
10. `mov.l off_A977C, r4` at 0xA9604 — r4 = h'EBC0 (table base 0x0EBC0)
11. `mov.l off_A9780, r5` at 0xA9606 — r5 = h'E11C (axis base, RAM-resident)
12. `mov.l off_A9784, r2` at 0xA9608 — r2 = h'22EFC (helper sub_22EFC)
13. `jsr @r2` at 0xA960A — call sub_22EFC with r4=table base, r5=axis base

### Helper sub_22EFC (0x22EFC)

Same helper family as WO90170's sub_22E10 but distinct address. 2D_AXIS helper performing axis lookup with interpolation.

### Post-call RAM write (verified in target ROM, delay slot of rts)

| PC | RAM address | Width | Instruction | Verified |
|----|-------------|-------|-------------|----------|
| 0xA961E | 0xFFFF2150 + 0x7EA = 0xFFFF28CE | w | `mov.w r5, @(r0,r2)` — delay slot of `rts` at 0xA961C | Yes, in target ROM |

Flow after helper return:
- `extu.b r6, r6` at 0xA960C — zero-extend r6 (pre-call value)
- `mov #unk_FFFFFFC8, r6` at 0xA960E — r6 = -56
- `mov.l off_A975C, r2` at 0xA9610 — r2 = h'FFFF2150 (RAM base)
- `extu.b r0, r5` at 0xA9612 — r5 = helper result byte (zero-extended)
- `mov.w word_A966A, r0` at 0xA9614 — r0 = h'7EA (offset 2026)
- `extu.b r6, r6` at 0xA9616 — r6 = -56 (still)
- `add r6, r5` at 0xA9618 — r5 = result + (-56)
- `lds.l @r15+, pr` at 0xA961A — restore return address
- `rts` at 0xA961C — return
- `mov.w r5, @(r0,r2)` at 0xA961E — **DELAY SLOT**: store (result - 56) as word to RAM[0xFFFF2150 + 0x7EA] = RAM[0xFFFF28CE]

This post-write was NOT captured by the resolver (post-writes=[]). It is a word-width store of the helper result clamped by adding -56, targeting RAM 0xFFFF28CE.

### Resolver mismatches / corrections

- Resolver `post-writes=[]` is incomplete: a verified word post-write exists at 0xA961E targeting RAM 0xFFFF28CE.
- Resolver `pre-reads=[]` is correct: no RAM pre-reads in caller.
- Catalog dest is `"-"` — should reflect RAM 0xFFFF28CE post-write.

### Snapshot alias links

Resolver aliases: [] (none).

### OBD / index joins

Resolver `axis_query_register.status: no_exact_map_and_callsite_row` — no exact axis mapping.

### Existing catalog evidence

- Tier: Reader-Verified
- Reader: 0xA960A(sub_A95EC:sub_22EFC)
- Query: -
- Expr: -
- Dest: -
- Downstream: -
- `is_target_proof: false`

## Consumers and downstream

Post-call RAM write to 0xFFFF28CE (word) at 0xA961E (delay slot of rts) — confirmed in target ROM. Catalog lists downstream as null (no consumer identified). No further stores, DMA, or MMIO writes observed within traced window for the table-result path.

## Unresolved boundary

- Table physical function: unknown (raw 8×uint8 axis curve, values 0/4/12/22/30/36/38/40, monotonically increasing)
- Physical axis/query domain: not established (`axis_query_register.status: no_exact_map_and_callsite_row`)
- Axis base 0x0000E11C present in caller but not in ROM image (RAM-resident)
- Downstream consumer: none cataloged (null)
- RAM base cell 0xFFFF2150 lives in runtime RAM; value not present in ROM image
- `is_target_proof=false` for all resolver evidence
- Resolver post-writes=[] missed the verified word write at 0xA961E

## Deliverables

- `EVIDENCE/EL19A_WO90172_TRACE_V1.md` — this report
- `EVIDENCE/EL19A_WO90172_TRACE_V1.tsv` — single callsite, one path
- Checkpoint appended below

## Acceptance

- [x] Target bytes and geometry revalidated (0x0EBC0, 8×uint8, verified in ROM)
- [x] Every resolver call checked against target reads (0xA960A verified; pre-reads=[] confirmed; post-write at 0xA961E added)
- [x] Caller arguments, branches, query producers, output stores and first consumers traced or bounded
- [x] Shared-reader grouping validated without semantic propagation across roots
- [x] No unsupported units, names, donor semantics or XML changes
- [ ] Deliverables and checkpoint read back from main (pending publication)

## Checkpoint

Claim commit: `8eb2a802` (origin/main, pushed). Trace report written locally. TSV written locally. WO90172 closeout commit pending push of this report and TSV.

## Findings disposition

**RECORD_ONLY** — Routine trace of a single unresolved dynamic-surface root (2D_AXIS kind, helper sub_22EFC). Table has a confirmed post-write to RAM 0xFFFF28CE but no downstream consumer cataloged; physical axis and function remain unresolved. Resolver post-writes=[] corrected to include the delay-slot store at 0xA961E.
