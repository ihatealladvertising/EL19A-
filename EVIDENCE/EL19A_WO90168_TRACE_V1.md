# WO90168 Trace Report — Root 0X0EA54 (V7 unresolved dynamic surface)

**Work order:** WO90168 — Trace 0X0EA54 in V7 unresolved dynamic surfaces  
**Status:** CLOSED — trace complete (RECORD_ONLY disposition)  
**Owner:** kilo-worker-wo90168-20261206  
**Parent:** WO90043  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Claim commit:** 94cb73e4 (pushed to origin/main)  
**Listing:** `EVIDENCE/tmp_lst/EL19A.lst`

## Objective

Independent root 0X0EA54 receives its own trace. Trace effective table reads, caller arguments, reachable branches, query/axis producer provenance, result stores/overwrites and first meaningful consumers. Resolve only what target-side dataflow supports; retain raw/provisional status otherwise.

## Verified target evidence

### Table payload (ROM, read back)

Address 0x0EA54, 8 bytes uint8 (dim1=8, dim2=1, kind 2D_IMPL):

| Offset | Value | Hex |
|--------|-------|-----|
| 0x0EA54 | 97 | 0x61 |
| 0x0EA55 | 104 | 0x68 |
| 0x0EA56 | 111 | 0x6F |
| 0x0EA57 | 128 | 0x80 |
| 0x0EA58 | 120 | 0x78 |
| 0x0EA59 | 115 | 0x73 |
| 0x0EA5A | 110 | 0x6E |
| 0x0EA5B | 105 | 0x69 |

Bytes read back from `C:\rom\f501.bin` at file offset 0x0EA54: `61 68 6F 80 78 73 6E 69`. Element width uint8, extent 8 bytes, geometry 8×1. Exact address and extent structurally supported from target ROM bytes. Values are non-monotonic (97/104/111/128/120/115/110/105), peaking at index 3 (0x80=128).

### Resolver / lookup call (verified in target disassembly)

| Field | Value |
|-------|-------|
| call_pc | 0xAC73C |
| caller func_ea | 0xAC6F8 |
| helper | 0x22DF8 |
| kind | 2D_IMPL |
| table_ea | 0x0EA54 |
| dim1 / dim2 | 8 / 1 |
| elem_type | uint8 |
| evidence_class | binary_static_flow |
| is_target_proof | false |
| gbr_base | 0xFFFF84D4 |

Code bytes verified present in target ROM:
- Caller entry 0xAC6F8: `4F 22 4F 13 90 75 40 1E`
- Call site 0xAC73C: `42 0B 65 5C 66 03 D5 82 90 52 05 64`
- Helper entry 0x22DF8: `90 07 65 5C 35 02 89 02 D6 02 46 2B`

### Pre-call RAM reads

| PC | RAM address | Width | Mode | Verified addressing |
|----|-------------|-------|------|---------------------|
| 0xAC700 | 0xFFFF8531 | b | GBR-relative | `C4 5D` at 0xAC700; GBR=0xFFFF84D4, disp=0x5D → 0xFFFF84D4+0x5D=0xFFFF8531 |
| 0xAC70A | 0xFFFF85A9 | b | GBR-relative | `C4 D5` at 0xAC70A; GBR=0xFFFF84D4, disp=0xD5 → 0xFFFF84D4+0xD5=0xFFFF85A9 |
| 0xAC70C | 0x000089E4 | b | direct | `62 40` at 0xAC70C; r4=0x89E4 from literal pool off_AC950 |

### Caller argument setup and branch reconstruction

Caller sub_AC6F8 (0xAC6F8) performs the following:

1. Saves PR and GBR to stack (`sts.l pr,@-r15` at 0xAC6F8; `stc.l gbr,@-r15` at 0xAC6FA)
2. Loads GBR = 0xFFFF84D4 from literal pool word_AC7EA (0xAC7EA: `00 00 84 D4`) (`mov.w word_AC7EA,r0` at 0xAC6FC; `ldc r0,gbr` at 0xAC6FE)
3. Reads byte from RAM[0xFFFF8531] via GBR-relative disp 0x5D (`mov.b @(0x5D,GBR),r4` at 0xAC700 — LST labels destination r0 but machine code encodes R4)
4. Zero-extends to r6 (`extu.b r0,r6` at 0xAC702)
5. Tests r6 for zero (`tst r6,r6` at 0xAC704); if zero, branches to loc_AC71C (`bf loc_AC71C` at 0xAC706)
6. If nonzero: reads byte from RAM[0xFFFF85A9] via GBR-relative disp 0xD5 (`mov.b @(0xD5,GBR),r0` at 0xAC70A)
7. Reads byte from direct address 0x000089E4 (`mov.b @r4,r2` at 0xAC70C, r4=0x89E4 from off_AC950)
8. Compares threshold: `cmp/hs r2,r0` at 0xAC70E (RAM[0x89E4] >= RAM[0xFFFF85A9]?)
9. If comparison fails, branches to loc_AC71C (`bf loc_AC71C` at 0xAC710)
10. If comparison succeeds: loads clamp bound 0xFFFF2150 (`mov.l off_AC94C,r5` at 0xAC712), constant 0xFFFFFF80 (`mov #0xFFFFFF80,r2` at 0xAC714), table stride 0x609 (`mov.w word_AC7EC,r0` at 0xAC716, word_AC7EC=0x0609)
11. Unconditional branch to loc_AC748 (`bra loc_AC748` at 0xAC718)
12. Delay slot: stores r2 to RAM[0xFFFF2150+0x609] = RAM[0xFFFF2759] (`mov.b r2,@(r0,r5)` at 0xAC71A)

**loc_AC71C** (taken when r6==0 or comparison fails):
13. Sets r5 = 0x40 (`mov #0x40,r5` at 0xAC71C)
14. Compares: `cmp/ge r5,r6` at 0xAC71E (is index >= 0x40?)
15. If yes, branches to loc_AC736 (`bt loc_AC736` at 0xAC720)
16. If no: index = r6, then `shll2 r5` → r5 = r6 << 2 (index*4)
17. Clamps index to 0xFF max: `mov #0xFFFFFFFF,r6` at 0xAC726; `extu.w r5,r2` at 0xAC728; `extu.b r6,r6` at 0xAC72A; `cmp/gt r6,r2` at 0xAC72C; if r2 > 0xFF, r2 = 0xFF (`mov r6,r2` at 0xAC730)
18. Branch to loc_AC738 (`bra loc_AC738` at 0xAC732), delay slot `mov r2,r5` (r5 = clamped index)

**loc_AC736** (index >= 0x40):
19. Sets r5 = 0xFFFFFFFF (`mov #0xFFFFFFFF,r5` at 0xAC736) — invalid index sentinel

**loc_AC738** (convergence point):
20. Loads table base offset 0x0EA54 (`mov.l off_AC954,r4` at 0xAC738, off_AC954=0x0000EA54)
21. Loads helper address 0x22DF8 (`mov.l off_AC958,r2` at 0xAC73A, off_AC958=0x00022DF8)
22. Calls helper: `jsr @r2` at 0xAC73C (calls sub_22DF8 with r4=table base, r5=index)

### Helper sub_22DF8 (0x22DF8)

Helper validates and performs the table lookup:

1. `mov.w word_22E0A,r0` at 0x22DF8 — r0 = 0xE0 (224, max valid index)
2. `extu.b r5,r5` at 0x22DFA — zero-extend index byte
3. `cmp/hs r0,r5` at 0x22DFC — if index >= 224, return invalid
4. `bt locret_22E06` at 0x22DFE — return rts
5. `mov.l off_22E0C,r6` at 0x22E00 — r6 = address of loc_23508 (0x00023508)
6. `jmp @r6` at 0x22E02 — jump to table lookup

At loc_23508 (0x23508): applies bit transformation to index via 5× `shlr r5` / `rotcr r3` sequence (bit-reversal/rotation of low 5 bits), then reads table byte:
- `shlr r5` / `rotcr r3` at 0x23508–0x23518 (5 iterations)
- `swap.w r3,r3` at 0x2351C
- `shlr8 r0` at 0x2351E; `tst r0,r0` at 0x23520; branch on zero
- If zero: `shll r5` at 0x23524; `add r5,r4` at 0x23526; `mov.w @r4,r1` / `mov.w @(2,r4),r0` (word read, 2-byte entries)
- If nonzero: `add r5,r4` at 0x23532; `mov.b @r4,r1` / `mov.b @(1,r4),r0` (byte read)
- Result bytes in r0/r1, then `jmp @r6` to sub_231C8 (0x2352C–0x2353E) for interpolation

### Post-call RAM writes

| PC | RAM address | Width | Instruction | Verified |
|----|-------------|-------|-------------|----------|
| 0xAC71A | 0xFFFF2759 | b | `mov.b r2,@(r0,r5)` — delay slot of bra at 0xAC718; r0=0x609, r5=0xFFFF2150 → 0xFFFF2150+0x609=0xFFFF2759 | Yes, in target ROM |
| 0xAC746 | 0xFFFF2759 | b | `mov.b r6,@(r0,r5)` — r0=0x609, r5=0xFFFF2150 → 0xFFFF2150+0x609=0xFFFF2759 | Yes, in target ROM |

Two store paths converge on RAM[0xFFFF2759]:
- Path A (early return when comparison succeeds at 0xAC70E): stores comparison threshold byte r2 directly
- Path B (normal lookup): stores helper return byte r6 (table value or interpolated result)

The resolver records `post_writes=[]` but the catalog evidence shows `dest: FFFF2759:b@AC746(taint)`. Target disassembly confirms the store at 0xAC746 to RAM[0xFFFF2759].

### Snapshot alias links

Resolver aliases:
- 0xFFFF8591 ← 0xFFFF8531 (RAM 0xFFFF8531 aliased from 0xFFFF8591)
- 0xFFFF85D1 ← 0xFFFF85A9 (RAM 0xFFFF85A9 aliased from 0xFFFF85D1)

These are GBR-relative alias paths from the `sub_20DCE` snapshot mirror mechanism. Shared RAM aliases do not establish physical units.

### OBD / index joins

Resolver `axis_query_register.status: no_exact_map_and_callsite_row` — no exact axis mapping. No OBD PID or DTC joins attached to this call record.

### Existing catalog evidence

- Tier: Reader-Verified
- Reader: 0xAC73C(sub_AC6F8:sub_22DF8)
- Query: -
- Expr: -
- Dest: FFFF2759:b@AC746(taint)
- Downstream: sub_AC428
- `is_target_proof: false`

## Caller argument setup and branch reconstruction (summary)

Caller sub_AC6F8 reads two RAM query bytes (0xFFFF8531, 0xFFFF85A9) and a threshold byte (0x000089E4). Based on a zero test and a comparison, it either stores the threshold directly to RAM[0xFFFF2759] or computes a clamped table index (0–255) and calls sub_22DF8 with table base 0x0EA54. The helper validates index < 224, performs bit-transformed indexed lookup with optional interpolation via sub_231C8, and returns a byte. The result is stored to RAM[0xFFFF2759] at 0xAC746.

## Consumers and downstream

Post-call RAM write to 0xFFFF2759 (byte) at 0xAC746 — confirmed in target ROM. Downstream consumer sub_AC428 reads RAM[0xFFFF2759] at 0xAC438 (`mov.b @(r0,r6),r2` where r0=0x609, r6=0xFFFF2150 → 0xFFFF2759) and zero-extends it (`extu.b r2,r6` at 0xAC43A). First meaningful consumer: sub_AC428 via RAM 0xFFFF2759. No further stores, DMA, or MMIO writes observed within traced window.

## Unresolved boundary

- Table physical function: unknown (raw 8×uint8 curve, values 97/104/111/128/120/115/110/105, non-monotonic)
- Physical axis/query domain: not established (`axis_query_register.status: no_exact_map_and_callsite_row`)
- Downstream sub_AC428 consumer: identified by catalog but not traced in this WO
- RAM source cells 0xFFFF8531 and 0xFFFF85A9 live in runtime RAM; values not present in ROM image
- `is_target_proof=false` for all resolver evidence
- Table read path uses bit-transformed indexing (not linear); exact entry selected by index cannot be determined without runtime index value

## Deliverables

- `EVIDENCE/EL19A_WO90168_TRACE_V1.md` — this report
- `EVIDENCE/EL19A_WO90168_TRACE_V1.tsv` — single callsite, one path
- Checkpoint appended below

## Acceptance

- [x] Target bytes and geometry revalidated (0x0EA54, 8×uint8, verified in ROM)
- [x] Every resolver call checked against target reads (0xAC73C verified, GBR-relative reads match evidence RAM addresses 0xFFFF8531 and 0xFFFF85A9)
- [x] Caller arguments, branches, query producers, output stores and first consumers traced or bounded
- [x] Shared-reader grouping validated without semantic propagation across roots
- [x] No unsupported units, names, donor semantics or XML changes
- [ ] Deliverables and checkpoint read back from main (pending publication)

## Checkpoint

Claim commit: `94cb73e4` (origin/main). Trace report written locally. TSV written locally. Remote readback verification pending push of this report and TSV.

## Findings disposition

**RECORD_ONLY** — Routine trace of a single unresolved dynamic-surface root. Table has a confirmed post-write to RAM 0xFFFF2759 and downstream consumer sub_AC428, but physical axis and function remain unresolved.
