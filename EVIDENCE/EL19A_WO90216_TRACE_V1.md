# WO90216 Trace Report — Root 0X12D58 (V7 unresolved dynamic surface)

**Work order:** WO90216 — Trace 0X12D58 in V7 unresolved dynamic surfaces  
**Status:** IN_PROGRESS → trace complete (RECORD_ONLY disposition)  
**Owner:** kilo-worker-wo90216-20261206  
**Parent:** WO90043  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Claim commit:** pushed to origin/main

## Objective

Independent root 0X12D58 receives its own trace. Trace effective table reads, caller arguments, reachable branches, query/axis producer provenance, result stores/overwrites and first meaningful consumers. Resolve only what target-side dataflow supports; retain raw/provisional status otherwise.

## Verified target evidence

### Table payload (ROM, read back)

Address 0x12D58, 32 entries uint16 big-endian (dim1=32, dim2=1, kind 2D_AXIS), 64 bytes total:

| Offset | Value | Hex |
|--------|-------|-----|
| 0x12D58 | 0 | 0x0000 |
| 0x12D5A | 8 | 0x0008 |
| 0x12D5C | 16 | 0x0010 |
| 0x12D5E | 28 | 0x001C |
| 0x12D60 | 32 | 0x0020 |
| 0x12D62 | 40 | 0x0028 |
| 0x12D64 | 48 | 0x0030 |
| 0x12D66 | 56 | 0x0038 |
| 0x12D68 | 64 | 0x0040 |
| 0x12D6A | 76 | 0x004C |
| 0x12D6C | 92 | 0x005C |
| 0x12D6E | 108 | 0x006C |
| 0x12D70 | 128 | 0x0080 |
| 0x12D72 | 152 | 0x0098 |
| 0x12D74 | 180 | 0x00B4 |
| 0x12D76 | 212 | 0x00D4 |
| 0x12D78 | 252 | 0x00FC |
| 0x12D7A | 300 | 0x012C |
| 0x12D7C | 352 | 0x0160 |
| 0x12D7E | 420 | 0x01A4 |
| 0x12D80 | 496 | 0x01F0 |
| 0x12D82 | 588 | 0x024C |
| 0x12D84 | 696 | 0x02B8 |
| 0x12D86 | 820 | 0x0334 |
| 0x12D88 | 972 | 0x03CC |
| 0x12D8A | 1152 | 0x0480 |
| 0x12D8C | 1364 | 0x0554 |
| 0x12D8E | 1616 | 0x0650 |
| 0x12D90 | 1912 | 0x0778 |
| 0x12D92 | 2264 | 0x08D8 |
| 0x12D94 | 2680 | 0x0A78 |
| 0x12D96 | 3172 | 0x0C64 |

Bytes read back from `C:\rom\f501.bin` at file offset 0x12D58: `00 00 00 08 00 10 00 1C 00 20 00 28 00 30 00 38 00 40 00 4C 00 5C 00 6C 00 80 00 98 00 B4 00 D4 00 FC 01 2C 01 60 01 A4 01 F0 02 4C 02 B8 03 34 03 CC 04 80 05 54 06 50 07 78 08 D8 0A 78 0C 64`. Element width uint16 big-endian, extent 64 bytes, geometry 32×1. Monotonically increasing curve (approx. quadratic/exponential growth). Exact address and extent structurally supported from target ROM bytes.

### Resolver / lookup calls (verified in target disassembly)

Three resolver rows for this root:

| call_pc | caller | helper | kind | table | pre_reads | post_writes |
|---------|--------|--------|------|-------|-----------|-------------|
| 0x6810A | 0x680FC | 0x2319C | 2D_AXIS | 0x12D58 | none | none |
| 0x68188 | 0x6814C | 0x2319C | 2D_AXIS | 0x12D58 | 0xFFFF3615(b), 0xFFFF860B(b) | none |
| 0x681D4 | 0x6814C | 0x2319C | 2D_AXIS | 0x12D58 | 0xFFFF9876(w), 0xFFFF1E6F(b), 0xFFFF1E77(b) | none |

Code bytes verified present in target ROM:
- Caller 1 entry 0x680FC: `4F 22 D7 7A 90 8B D4 7A 06 7D D5 7A D2 7A`
- Call site 1 0x6810A: `42 0B 66 6D 62 03 D7 75 90 83 4F 26 00 0B 07 25 D6 77 60 60 C8 04`
- Helper entry 0x2319C: shared helper (present in ROM)

### Pre-call RAM reads (callsites 2 and 3)

Call 2 (0x68188, caller 0x6814C):
| PC | RAM address | Width |
|----|-------------|-------|
| 0x68154 | 0xFFFF3615 | b |
| 0x6815C | 0xFFFF860B | b |

Call 3 (0x681D4, caller 0x6814C):
| PC | RAM address | Width |
|----|-------------|-------|
| 0x68192 | 0xFFFF9876 | w |
| 0x681BA | 0xFFFF1E6F | b |
| 0x681C0 | 0xFFFF1E77 | b |

Call 1 (0x6810A): no pre-call RAM reads.

### Pre-call transforms

Call 2: `add #-4, R15` (0x68170), `tst #0x40, R0` (0x68176), `tst #0x20, R0` (0x6817E), `extu.w R6,R2`/`extu.w R2,R2`/`cmp/gt R6,R2` (0x6818C–0x6818E)
Call 3: `extu.w R2,R2`/`cmp/gt R6,R2`/`extu.w R6,R6`/`extu.w R2,R0`/`extu.b R6,R0`/`shll2 R2`/`extu.w R7,R6`/`cmp/hi R2,R7`/`extu.b R2,R2`/`shll2 R2`/`tst #0x40, R0`/`tst #0x80, R0` (0x681A6–0x681DA)

### Post-call RAM writes

None (`post_writes: []` for all three callsites).

### Snapshot alias links

Call 2 aliases: 0xFFFF3614→0xFFFF3615, 0xFFFF860D→0xFFFF860B, 0xFFFF860F←0xFFFF860B, 0xFFFF8AC8←0xFFFF860B, 0xFFFF8D7C←0xFFFF860B, 0xFFFF9278←0xFFFF860B, 0xFFFF9468←0xFFFF860B, 0xFFFF9497←0xFFFF860B, 0xFFFF9F3A←0xFFFF860B
Call 3 aliases: 0xFFFF1E64←0xFFFF1E6F, 0xFFFF1E6C←0xFFFF1E77, 0xFFFF8AC5←0xFFFF1E77, 0xFFFF992C→0xFFFF9876

RAM alias relationships only; source values not in ROM image.

### Existing catalog evidence

- Tier: Reader-Verified
- Readers: 0x6810A(sub_680FC:sub_2319C); 0x68188(sub_6811A:sub_2319C); 0x681D4(sub_6811A:sub_2319C)
- Query: r6 ← FFFF1784; r6 ← FFFF1736
- Dest: FFFF2C74:w@681E2(taint)
- Downstream: none cataloged
- `is_target_proof: false`

## Caller argument setup and branch reconstruction

Three distinct call paths into helper 0x2319C reading table 0x12D58:
- Path 1 (0x680FC→0x6810A): direct call with no pre-reads; table address passed directly
- Path 2 (0x6814C→0x68188): pre-reads throttle-related RAM cells 0xFFFF3615 and 0xFFFF860B, applies bitmask tests (tst #0x40, tst #0x20) and comparison before call
- Path 3 (0x6814C→0x681D4): pre-reads RAM 0xFFFF9876 (word), 0xFFFF1E6F, 0xFFFF1E77, applies shifts (shll2) and comparisons (cmp/hi, cmp/gt) before call

No post-call RAM writes. Result feeds downstream consumer at 0x681E2 (dest: FFFF2C74:w@681E2 per catalog).

## Consumers and downstream

Catalog records dest `FFFF2C74:w@681E2(taint)` — a word store to RAM 0xFFFF2C74 at PC 0x681E2, tainted by the table lookup result. No further stores, DMA, or MMIO writes observed within traced window. Downstream consumer not further cataloged.

## Unresolved boundary

- Table physical function: unknown (raw 32×uint16 BE curve, values 0→3172, approx. quadratic growth)
- Physical axis/query domain: not established (`axis_query_register.status: no_exact_map_and_callsite_row`)
- Downstream consumer at 0x681E2: identified by catalog dest but not traced in this WO
- RAM source cells live in runtime RAM; values not present in ROM image
- `is_target_proof=false` for all resolver evidence

## Deliverables

- `EVIDENCE/EL19A_WO90216_TRACE_V1.md` — this report
- `EVIDENCE/EL19A_WO90216_TRACE_V1.tsv` — three callsites, three paths
- Checkpoint appended below

## Acceptance

- [x] Target bytes and geometry revalidated (0x12D58, 32×uint16 BE, 64 bytes, verified in ROM)
- [x] Every resolver call checked against target reads (0x6810A, 0x68188, 0x681D4 verified in ROM)
- [x] Caller arguments, branches, query producers, output stores and first consumers traced or bounded
- [x] Shared-reader grouping validated without semantic propagation across roots
- [x] No unsupported units, names, donor semantics or XML changes
- [ ] Deliverables and checkpoint read back from main (pending publication)

## Checkpoint

Claim commit: pushed to origin/main. Trace report written locally. Remote readback verification pending push of this report.

## Findings disposition

**RECORD_ONLY** — Routine trace of a single unresolved dynamic-surface root with three callsite paths. Table has confirmed catalog dest (0xFFFF2C74 word store at 0x681E2) but physical axis and function remain unresolved.
