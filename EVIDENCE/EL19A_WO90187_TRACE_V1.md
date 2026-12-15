# WO90187 Trace Report — Roots 0X0F8BE / 0X14FDC / 0X14FFC (V7 unresolved dynamic surfaces)

**Work order:** WO90187 — Trace 0X0F8BE / 0X14FDC / 0X14FFC in V7 unresolved dynamic surfaces  
**Status:** CLOSED — trace complete (RECORD_ONLY disposition)  
**Owner:** kilo-worker-wo90187-20261206  
**Parent:** WO90043  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Claim commit:** a5325548 (origin/main)  
**Listing:** `EVIDENCE/tmp_lst/EL19A.lst`

## Objective

Grouped roots 0X0F8BE, 0X14FDC, 0X14FFC share an exact resolver helper + caller-function pair (caller sub_5FA7E, helper sub_22F54). Verify every callsite and branch independently. Trace effective table reads, caller arguments, reachable branches, query/axis producer provenance, result stores/overwrites and first meaningful consumers.

## Verified target evidence

### Table payloads (ROM, read back)

**Root 1 — 0X0F8BE, 8×uint16 BE, 16 bytes:**

| Offset | Value (BE) | Hex | Bytes |
|--------|------------|-----|-------|
| 0x0F8BE | 770 | 0x0302 | 03 02 |
| 0x0F8C0 | 770 | 0x0302 | 03 02 |
| 0x0F8C2 | 500 | 0x01F4 | 01 F4 |
| 0x0F8C4 | 500 | 0x01F4 | 01 F4 |
| 0x0F8C6 | 300 | 0x012C | 01 2C |
| 0x0F8C8 | 300 | 0x012C | 01 2C |
| 0x0F8CA | 300 | 0x012C | 01 2C |
| 0x0F8CC | 300 | 0x012C | 01 2C |

**Root 2 — 0X14FDC, 8×uint16 BE, 16 bytes:**

| Offset | Value (BE) | Hex | Bytes |
|--------|------------|-----|-------|
| 0x14FDC | 2 | 0x0002 | 00 02 |
| 0x14FDE | 4 | 0x0004 | 00 04 |
| 0x14FE0 | 8 | 0x0008 | 00 08 |
| 0x14FE2 | 16 | 0x0010 | 00 10 |
| 0x14FE4 | 32 | 0x0020 | 00 20 |
| 0x14FE6 | 64 | 0x0040 | 00 40 |
| 0x14FE8 | 128 | 0x0080 | 00 80 |
| 0x14FEA | 256 | 0x0100 | 01 00 |

**Root 3 — 0X14FFC, 8×uint16 BE, 16 bytes:**

| Offset | Value (BE) | Hex | Bytes |
|--------|------------|-----|-------|
| 0x14FFC | 2 | 0x0002 | 00 02 |
| 0x14FFE | 4 | 0x0004 | 00 04 |
| 0x15000 | 8 | 0x0008 | 00 08 |
| 0x15002 | 16 | 0x0010 | 00 10 |
| 0x15004 | 32 | 0x0020 | 00 20 |
| 0x15006 | 64 | 0x0040 | 00 40 |
| 0x15008 | 128 | 0x0080 | 00 80 |
| 0x1500A | 256 | 0x0100 | 01 00 |

Roots 2 and 3 have identical table payloads (powers of 2, 2→256). Root 1 has a step curve (770/770/500/500/300×4).

### Resolver / lookup calls (all three verified in target disassembly)

| # | Root | call_pc | caller | helper | kind | table_ea | dim1×dim2 | elem_type |
|---|------|---------|--------|--------|------|----------|-----------|-----------|
| 1 | 0X0F8BE | 0x63F3E | sub_5FA7E | sub_22F54 | 2D_AXIS | 0x0F8BE | 8×1 | uint16 |
| 2 | 0X14FDC | 0x5FC0C | sub_5FA7E | sub_22F54 | 2D_AXIS | 0x14FDC | 8×1 | uint16 |
| 3 | 0X14FFC | 0x5FD18 | sub_5FA7E | sub_22F54 | 2D_AXIS | 0x14FFC | 8×1 | uint16 |

All `jsr @rN ; sub_22F54` confirmed in target ROM.

### Callsite 1 — 0X0F8BE, call 0x63F3E (sub_5FA7E path)

Pre-reads verified:
- 0x63EFE: `mov.l @(h'314,gbr), r0` — GBR-relative long load (resolver: RAM 0xFFFF9168)
- 0x63F2C: `mov.l @(h'2AC,gbr), r0` — GBR-relative long load (resolver: RAM 0xFFFF9100)

Caller argument setup:
- 0x63F32: `mov.l off_641D0, r3` — r3 = h'FFFF2150 (RAM base)
- 0x63F34: `mov.w word_63FDA, r0` — r0 = h'784
- 0x63F36: `mov.l off_641D4, r4` — r4 = h'F8BE (table base 0x0F8BE)
- 0x63F38: `mov.w @(r0,r3), r7` — r7 = RAM[0xFFFF28D4] (query value; matches catalog query "r6<-FFFF28D4")
- 0x63F3A: `mov.l off_641D8, r5` — r5 = h'F9C2
- 0x63F3C: `mov.l off_641DC, r2` — r2 = h'22F54 (helper sub_22F54)
- 0x63F3E: `jsr @r2` — call sub_22F54

Post-call flow:
- 0x63F40: `extu.w r7, r6` — r6 = query (zero-extended)
- 0x63F42: `mov r0, r6` — r6 = helper result (uint16)
- 0x63F44: `mov.l off_641E0, r1` — r1 = h'FFFF1054
- 0x63F46: `mov #h'47, r0` — r0 = 0x47
- 0x63F48: `shll2 r0` — r0 = 0x11C
- 0x63F4A: `bra loc_63F5A`
- 0x63F4C: `mov.w r6, @(r0,r1)` — **DELAY SLOT**: RAM[0xFFFF1054 + 0x11C] = RAM[0xFFFF1170] ← result (word)

**Post-write confirmed: RAM 0xFFFF1170 (word) at 0x63F4C — matches catalog dest FFFF1170:w@63F4C(taint).** Resolver `post-writes=[]` is INCORRECT.

### Callsite 2 — 0X14FDC, call 0x5FC0C (sub_5FA7E path)

Pre-reads: none verified (resolver pre-reads=[] correct).

Caller argument setup:
- 0x5FC00: `mov.w word_5FCA0, r5` — r5 = h'FFFF90F2
- 0x5FC02: `mov.l off_5FCE4, r4` — r4 = h'14FDC (table base)
- 0x5FC04: `mov.b r6, @r5` — RAM[0xFFFF90F2] ← r6 (query value staged to RAM)
- 0x5FC06: `mov.l off_5FCE8, r5` — r5 = h'14FCC
- 0x5FC08: `mov.l off_5FCEC, r7` — r7 = h'22F54 (helper sub_22F54)
- 0x5FC0A: `mov.l off_5FCF0, r11` — r11 = h'21AC0
- 0x5FC0C: `jsr @r7` — call sub_22F54

Post-call flow:
- 0x5FC0E: `extu.b r6, r6`
- 0x5FC10: `mov #1, r6`
- 0x5FC12: `mov.l off_5FCF4, r14` — r14 = h'FFFF1C6C
- 0x5FC14: `extu.w r0, r0` — r0 = helper result (zero-extended)
- 0x5FC16: `shll8 r6` — r6 = 0x100
- 0x5FC18: `jsr @r11` — sub_21AC0
- 0x5FC1A: `mov r6, r1`
- 0x5FC1C: `mov.w word_5FCA2, r2` — r2 = h'FFFF90F3
- 0x5FC1E: `mov #h'1C, r6` — r6 = 0x1C
- 0x5FC20: `shll8 r6` — r6 = 0x1C00
- 0x5FC22: `mov.b r0, @r2` — **POST WRITE**: RAM[0xFFFF90F3] ← result byte

**Post-write confirmed: RAM 0xFFFF90F3 (byte) at 0x5FC22 — matches catalog dest FFFF90F3:b@5FC22(taint).** Resolver `post-writes=[]` is INCORRECT.

### Callsite 3 — 0X14FFC, call 0x5FD18 (sub_5FA7E path)

Pre-reads: none verified (resolver pre-reads=[] correct).

Caller argument setup:
- 0x5FD0E: `mov.w word_5FE3C, r5` — r5 = h'FFFF9174
- 0x5FD10: `mov.l off_5FF74, r4` — r4 = h'14FFC (table base)
- 0x5FD12: `mov.b r6, @r5` — RAM[0xFFFF9174] ← r6 (query value staged to RAM)
- 0x5FD14: `mov.l off_5FF78, r5` — r5 = h'14FEC
- 0x5FD16: `mov.l off_5FF7C, r7` — r7 = h'22F54 (helper sub_22F54)
- 0x5FD18: `jsr @r7` — call sub_22F54

Post-call flow:
- 0x5FD1A: `extu.b r6, r6`
- 0x5FD1C: `mov #1, r6`
- 0x5FD1E: `extu.w r0, r0` — r0 = helper result (zero-extended)
- 0x5FD20: `shll8 r6` — r6 = 0x100
- 0x5FD22: `jsr @r11` — sub_21AC0
- 0x5FD24: `mov r6, r1`
- 0x5FD26: `mov.w word_5FE3E, r2` — r2 = h'FFFF9175
- 0x5FD28: `mov.b r0, @r2` — **POST WRITE**: RAM[0xFFFF9175] ← result byte

**Post-write confirmed: RAM 0xFFFF9175 (byte) at 0x5FD28 — matches catalog dest FFFF9175:b@5FD28(taint).** Resolver `post-writes=[]` is INCORRECT.

### Helper sub_22F54 (0x22F54)

2D_AXIS helper performing axis lookup with interpolation for uint16 tables. Same helper used by all three callsites.

### Snapshot alias links

Resolver aliases: [] (none for all three roots).

### OBD / index joins

Resolver `axis_query_register.status: no_exact_map_and_callsite_row` for all three roots — no exact axis mapping.

### Existing catalog evidence

| Root | Reader | Query | Expr | Dest | Downstream |
|------|--------|-------|------|------|------------|
| 0X0F8BE | 0x63F3E(sub_5FA70:sub_22F54) | r6<-FFFF28D4 | - | FFFF1170:w@63F4C(taint) | sub_5FA70 |
| 0X14FDC | 0x5FC0C(sub_5FA70:sub_22F54) | - | - | FFFF90F3:b@5FC22(taint) | sub_5FA70 |
| 0X14FFC | 0x5FD18(sub_5FA70:sub_22F54) | - | - | FFFF9175:b@5FD28(taint) | sub_5FA70 |

Catalog caller attribution says sub_5FA70; disassembly shows sub_5FA7E at 0x5FA7E (minor offset discrepancy, consistent with WO90171).

### Resolver accuracy assessment

- Pre-reads: Callsite 1 pre-reads verified (GBR-relative long loads at 0x63EFE and 0x63F2C). Callsites 2–3 pre-reads=[] correct.
- Post-writes: `post-writes=[]` is INCORRECT for all three callsites — each has a verified post-write:
  - 0X0F8BE: RAM 0xFFFF1170 (word) at 0x63F4C (delay slot of bra)
  - 0X14FDC: RAM 0xFFFF90F3 (byte) at 0x5FC22
  - 0X14FFC: RAM 0xFFFF9175 (byte) at 0x5FD28
- All three catalog dest addresses confirmed via verified post-writes.

## Consumers and downstream

All three results consumed downstream:
- 0X0F8BE: word result stored to RAM 0xFFFF1170, downstream sub_5FA70 (per catalog)
- 0X14FDC: byte result stored to RAM 0xFFFF90F3, downstream sub_5FA70 (per catalog), then consumed in register math (mul/shift chain at 0x5FC24–0x5FC3C)
- 0X14FFC: byte result stored to RAM 0xFFFF9175, downstream sub_5FA70 (per catalog), then consumed in register math (mul/shift chain at 0x5FD2A–0x5FD58)

Caller sub_5FA70/sub_5FA7E re-invoked per catalog downstream.

## Unresolved boundary

- Table physical function: unknown for all three roots (raw uint16 curves: root1 step 770/770/500/500/300×4; roots 2–3 powers of 2 2→256)
- Physical axis/query domain: not established (`axis_query_register.status: no_exact_map_and_callsite_row`)
- Query sources live in runtime RAM (0xFFFF28D4 for root 1; staged RAM cells for roots 2–3); values not present in ROM image
- Resolver post-writes=[] is INCORRECT for all three callsites (all corrected)
- Caller attribution: catalog says sub_5FA70, disassembly shows sub_5FA7E at 0x5FA7E (minor offset discrepancy)
- `is_target_proof=false` for all resolver evidence

## Deliverables

- `EVIDENCE/EL19A_WO90187_TRACE_V1.md` — this report
- `EVIDENCE/EL19A_WO90187_TRACE_V1.tsv` — three callsites, one row per path
- Checkpoint appended below

## Acceptance

- [x] Target bytes and geometry revalidated (all three tables: 8×uint16 BE, verified in ROM)
- [x] Every resolver call checked against target reads (all 3 callsites verified; all pre-reads confirmed)
- [x] Caller arguments, branches, query producers, output stores and first consumers traced or bounded
- [x] Shared-reader grouping validated without semantic propagation across roots
- [x] No unsupported units, names, donor semantics or XML changes
- [ ] Deliverables and checkpoint read back from main (pending publication)

## Checkpoint

Claim commit: `a5325548` (origin/main, pushed). Trace report written locally. TSV written locally. WO90187 closeout commit pending push of this report and TSV.

## Findings disposition

**RECORD_ONLY** — Trace of three grouped unresolved dynamic-surface roots (2D_AXIS kind, helper sub_22F54) sharing caller sub_5FA7E. All three have confirmed post-writes (resolver post-writes=[] corrected for all three). Catalog dest addresses confirmed. Physical axis and function remain unresolved.
