# EL19A — WO90195 trace: root 0X1040C (RAW_0x1040C_uint16_8x1)

**Disposition:** RECORD_ONLY. No XML, ROM, LST, A2L, findings, scanner or tool changes.
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB / SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` (re-hashed this run).
**LST:** pinned annotated disassembly, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
**Owner:** local-worker-wo90195-2026-12-06 (taken over from `aistudio-sh705x-worker3`, stale, no published claim evidence).

## 1. Root revalidation — bytes, extent, geometry

`0x0001040C` is a **ROM** table, not RAM. It is reached only through the pointer literal
`off_A3B7C` (`DATA .data.l dword_103FC+h'10`, bytes `00 01 04 0C` at `0xA3B7C`), loaded at
`0xA3AD8` (`D4 28  mov.l off_A3B7C,r4`). Whole-image literal scan for `h'1040C` returns the two
identification hits only (operand comment at `0xA3AD8`, data word at `0xA3B7C`); no other reference.

Extent read at the caller is fixed by the load argument, not by a length field:

| item | value |
|---|---|
| base | `0x1040C` (4-byte aligned) |
| width | big-endian u16 |
| count | 8 (single dimension) |
| span | `0x1040C`–`0x1041B` (16 bytes) |
| next datum | `0x1041C` = `00 00` — belongs to a **different** table (`0,147,265,371,472,571,670,757`) |

| idx | EA | bytes | u16 |
|----|----|----|----|
| 0 | 0x1040C | 01 F4 | 500 |
| 1 | 0x1040E | 01 F4 | 500 |
| 2 | 0x10410 | 02 BC | 700 |
| 3 | 0x10412 | 03 20 | 800 |
| 4 | 0x10414 | 03 A2 | 930 |
| 5 | 0x10416 | 04 2E | 1070 |
| 6 | 0x10418 | 04 B0 | 1200 |
| 7 | 0x1041A | 06 0E | 1550 |

The vector is **non-decreasing, not strictly monotonic** (entries 0 and 1 are both 500). It is a
value table, not the search axis: the search axis is a second, independent 8-entry u16 table.

Companion axis table, passed as the other call argument (`off_A3B80 = dword_103FC+h'70`, loaded at
`0xA3ADC` into `r5`):

| idx | EA | bytes | u16 |
|----|----|----|----|
| 0 | 0x1046C | 00 00 | 0 |
| 1 | 0x1046E | 0A 40 | 2624 |
| 2 | 0x10470 | 14 73 | 5235 |
| 3 | 0x10472 | 1E B3 | 7859 |
| 4 | 0x10474 | 22 1A | 8730 |
| 5 | 0x10476 | 25 80 | 9600 |
| 6 | 0x10478 | 28 F3 | 10483 |
| 7 | 0x1047A | 32 00 | 12800 |

Strictly increasing; 8 entries span `0x1046C`–`0x1047B`, ending exactly at `0x1047C` (`81 06 …`,
a different table). The two tables are paired only by the caller; each is indexed by the same byte
offset produced by the search (§3), which is why `0x1040C` and `0x1046C` sit `0x60` bytes apart.

**Resolver correction (kind):** the resolver row says `2D_AXIS ?×8`. The target shows a
**1-D 8-point piecewise-linear value table plus a separate 1-D 8-point u16 axis**, evaluated by the
generic helper `sub_22F54`. There is no second index and no 2-D matrix anywhere in this path.
`pre-reads=[]` is also inaccurate: the consumed query word is `0xFFFF2486` (§4).

## 2. Callsite and caller chain

Single callsite: `sub_A3A88` is referenced by exactly one pointer literal, `off_A6E08`
(`0xA6E08  .data.l sub_A3A88`), loaded at `0xA6CE6` and called at `0xA6CE8`
(`D3 48 43 0B  jsr @r3`, delay slot `nop`). No indirect/table reference to `0xA3A88` exists.

Chain (each frame sets its own `gbr` in its prologue and restores it):

```
122-entry handler table at 0x2187C, entry 100 = loc_70788 (dispatch loop 0x21210, r13=0x7A)
  loc_70788 (sets gbr=0xFFFF34C1 at 0x70792)
    0x70838  jsr sub_9D390            ; loc_707F6 block, no label boundary between 0x70788 and 0x70838
  sub_9D390   prologue: stc.l gbr; ldc gbr=0xFFFF3454 (0x9D39A-0x9D39C)
    0x9D598  jsr sub_A6B30
  sub_A6B30   prologue: ldc gbr=0xFFFF34B0 (0xA6B3A-0xA6B3C)
    0xA6C56  mov.b @(h'B3,gbr),r0  -> 0xFFFF3563, tst #1, bt/s loc_A6CA0
    loc_A6CA0 0xA6CDC jsr sub_A3942
  sub_A3942   prologue: ldc gbr=0xFFFF2150 (0xA3946-0xA3948)
  loc_A6CA0 0xA6CE2 bsr sub_A6650 ; 0xA6CE8 jsr sub_A3A88
  sub_A3A88   no gbr dependency: absolute literals only (0xFFFF34C1, 0xFFFF2150, 0xFFFF3A98)
```

Upstream gates that can suppress the whole block:

- `0xA6B40`–`0xA6B4A`: `mov.l off_A6C78,r6` (`0x12844`), `mov #0x39,r0`, `mov.b @(r0,r6),r0` →
  byte `0x1287D`, `tst #0x80`; set → continue, clear → `bra loc_A6D28` (skips the chain, so
  `sub_A3A88` is not reached).
- `0xA6C56`–`0xA6C64`: byte `0xFFFF3563` (`gbr+0xB3`, gbr=`0xFFFF34B0`) bit 0 selects
  `sub_A14F0` vs direct entry to `loc_A6CA0`; either way `loc_A6CA0` runs, so this is not a gate on
  our root.

`sub_A3A88` takes **no arguments** and returns nothing (`r0` is left as `0x47` at `rts`); all
inputs are absolute RAM addresses loaded from literals.

## 3. Call-site branch structure (three-way gate, then a two-way value branch)

`sub_A3A88` (`0xA3A88`–`0xA3B40`), base `r7 = 0xFFFF34C1` (`0xA3A8C`, `mov.l off_A3B5C,r7`):

| pc | operand | target | effect |
|----|----|----|----|
| 0xA3A90 | `mov.b @(0x27,r7),r0` | byte `0xFFFF34E8` | load gate 1 |
| 0xA3A92 | `tst #h'10,r0` / `0xA3A94 bf 0xA3B3A` | bit 0x10 | **set → exit**, nothing written |
| 0xA3A98 | `mov.b @(0x11,r7),r0` | byte `0xFFFF34D2` | load gate 2 |
| 0xA3A9A | `tst #h'10,r0` / `0xA3A9C bt 0xA3B3A` | bit 0x10 | **clear → exit**, nothing written |
| 0xA3AA0 | `mov.b @(0x47,r7),r4` | byte `0xFFFF3508` | load latch (kept in r4) |
| 0xA3AA4 | `tst #h'10,r0` / `0xA3AA6 bf 0xA3B3A` | bit 0x10 | **set → exit** ("already updated") |
| 0xA3AA8 | `mov.l off_A3B74,r2` | `0x86E7` (ROM, `word_86E6+1`) | threshold source |
| 0xA3AAC | `mov.b @r2,r5` | ROM byte `0x86E7` = `0x04` | |
| 0xA3AB0/0xA3AB4 | `extu.b r5,r5` / `shll8 r5` | r5 = `0x0400` = 1024 | |
| 0xA3AB2 | `mov.w @(0x330,r2),r6`, r2 = `0xFFFF2150` | word `0xFFFF2480` | compare operand |
| 0xA3AB8 | `cmp/gt r6,r5` / `0xA3ABA bf 0xA3AD4` | r5 > r6 ? | r5 ≤ r6 → **interpolate path** |
| 0xA3ABC–0xA3AC4 | byte `0xFFFF354B` (`0x8A` via gbr base) `tst #h'80` | | r5 > r6 and bit clear → interpolate path |
| 0xA3AC6–0xA3ACE | ROM word `0x9264` = `0x0190` = 400 → `0xFFFF240A` | r5 > r6 **and** bit 0x80 set | **substitute path** (§5) |

So the branch actually taken depends on two independent inputs: the ROM constant 1024 versus the
u16 at `0xFFFF2480`, and bit 0x80 of the byte at `0xFFFF354B`.

## 4. Query provenance, and the helper chain

Interpolate path (`loc_A3AD4`, `0xA3AD4`):

```
0xA3AD4  mov.l off_A3B58,r3        ; r3 = 0xFFFF2150
0xA3AD6  mov.w word_A3B46,r0       ; r0 = 0x336
0xA3AD8  mov.l off_A3B7C,r4        ; r4 = 0x1040C   (value table)
0xA3ADA  mov.w @(r0,r3),r7         ; r7 = word 0xFFFF2486   <-- query
0xA3ADC  mov.l off_A3B80,r5        ; r5 = 0x1046C   (axis table)
0xA3ADE  mov.l off_A3B84,r2        ; r2 = 0x22F54
0xA3AE0  jsr @r2                   ; delay 0xA3AE2  extu.w r7,r6   (query, zero-extended)
```

`sub_22F54` (`0x22F54`) is a fixed-geometry 8-point u16 interpolator:

```
0x22F54 sts.l pr,@-r15 ; 0x22F56 mov.l r4,@-r15   ; save return, save value-table base
0x22F58 mov r5,r0                                 ; r0 = axis base
0x22F5A extu.w r6,r5                              ; r5 = query
0x22F5C mov.l off_22F7C,r7 (0x2340C) ; 0x22F60 mov #h'E,r4   ; last-entry byte offset = 14
0x22F62 mov.l @r15+,r6                            ; r6 = value-table base
0x22F64 add r4,r6                                 ; r6 += returned entry byte offset
0x22F66 mov.w @(2,r6),r0 ; 0x22F68 extu.w r0,r2   ; B
0x22F6C mov.w @r6,r1                              ; A
0x22F70/0x22F72 jmp sub_231C8, delay 0x22F74 extu.w r1,r0
```

`sub_2340C` (axis search, `0x2340C`–`0x23444`): descending scan of the u16 axis at
`mov.w @(r0,r4)`; `cmp/eq` → return `r4` = entry byte offset, `r5` = 0 (`0x23444` rts, delay
`mov #0,r5`); `cmp/hi r1,r5` clear → step down by 2 (`0x2343C`); when the query exceeds the axis
entry, `r5 -= axis[i]`, `r5 <<= 16`, `r0 += r4`, `delta = axis[i+1]-axis[i]`, and
`jsr sub_23700` (`0x23432`, delay `mov r5,r1`) returns the 16-bit fixed-point fraction
`(q-axis[i])<<16 / delta`, placed in `r5` at the `rts` delay slot `0x2343A`.
At the top entry (`0x2341A cmp/eq r4,r3`) the scan terminates with `r5 = 0`, i.e. the last value is
returned unextrapolated; below axis[0] the loop falls off `0x2343E` with `r4 = 0`, `r5 = 0`
(`0x23442`). **Both ends clamp** — the helper never extrapolates.

`sub_23700` (`0x23700`): 32-step `div1` unsigned divide, divisor in `r0`, dividend in `r1`;
zero divisor short-circuits at `0x23702` to `rts` with `r0 = 0` (`locret_23792`, delay
`mov #0,r0`), otherwise quotient leaves in `r0` (`0x23790`).

`sub_231C8` (`0x231C8`): endpoint interpolation with `r0 = A`, `r2 = B`, `r3 = fraction`.
`cmp/hs r0,r2` → `B >= A`: `0x231E4` `sub r0,r2` / `mul.l r3,r2` / high word / `r0 += r2` →
`A + ((B-A)*f>>16)`. Else `0x231CC`–`0x231DE`: push A, `sub r2,r0`, `mul.l r3,r0`, high word,
`r2 -= r0` → `A - ((A-B)*f>>16)`. Because the value table is non-decreasing this path always takes
the first branch here, but the descending branch is present and reachable for other callers.

**Result store (value path):** `0xA3AEC  mov.w r2,@(r0,r1)` with `r1 = 0xFFFF2150`,
`word_A3B48 = 0xAB6` → **word `0xFFFF2C06`**.

**Query writers (bounded):** whole-image literal scan for `h'FFFF2486` returns no hits — the field
is only reachable through the `0xFFFF2150` base plus a register offset. Two writers were found by
offset scan and are the ones feeding this read:

- `0xA3844` in `sub_A3802` (`0xA3802`): `mov.w word_A38C8(0x336),r0 ; mov.w r6,@(r0,r7)` — writes
  `0xFFFF2486` (and `0xFFFF2482` at `0xA3840`) from `r6`, the result of `sub_9D26C` at `0xA3830`.
- `0xA3A1E` in `sub_A3942` (`loc_A39FC`): `mov.w word_A3A7A(0x336),r0 ; mov.w r6,@(r0,r5)` — same
  pair of stores (`0xFFFF2482`/`0xFFFF2486`) from the same producer, `jsr sub_9D26C` at `0xA3A08`.
  `sub_9D26C` computes `r6 = extu.w(r4) - extu.w(r5)` where `r4 = word @(gbr+0x16C)` and
  `r5 = word 0xFFFF84F4` (`0xFFFF84D4+0x20`), then adds the ROM byte `0x8AD0` scaled by `>>5`
  and clamps to `0xFFFF` (`0x9D278`–`0x9D294`).
  `sub_A3942` immediately precedes `sub_A3A88` in `loc_A6CA0`, so this is the ordering-consistent
  producer; it is not proved exclusive.

**Gate-word writers (bounded):** `0xFFFF2480` (offset `0x330`) is written by at least
`0xA15BC`, `0xA16C0`, `0xA1BB8`, `0xA1C64`, `0xA2022` (all `mov.w rN,@(r0,rM)` with `h'330`);
no literal pointer exists, so the writer of the value seen by a given cycle is unresolved.

## 5. Second stage: blend factor, product, clamp

```
0xA3AEE mov #h'4C,r0 ; 0xA3AF0 mov.b @(r0,r6),r7   ; r6 = 0xFFFF84D4 (0xA3AEA), byte 0xFFFF8520
0xA3AF2 r4 = 0xF21E  (byte value table)            ; off_A3B88
0xA3AF4 r5 = 0xEBB8  (byte axis table)             ; off_A3B8C
0xA3AF6 r2 = 0x22EFC ; 0xA3AF8 jsr @r2             ; delay extu.b r7,r6
```

`sub_22EFC` (`0x22EFC`) is the u8 twin of `sub_22F54`: `mov r5,r0` (axis base), `extu.b r6,r5`
(query), `jsr sub_233CC` with delay `mov #7,r4` (last index of a 1-byte table of 8), then
`r6 = 0xF21E + entry offset`, `r1 = byte @r6`, `r2 = byte @(1,r6)`, `jmp sub_231C8`.
`sub_233CC` (`0x233CC`) mirrors `sub_2340C` with byte loads and the same `sub_23700` fraction and
the same both-end clamping.

Tables (verified bytes):

| 0xF21E (value) | 64,64,64,77,86,88,88,88 | `40 40 40 4D 56 58 58 58` |
|---|---|---|
| 0xEBB8 (axis) | 40,50,60,70,80,90,100,110 | `28 32 3C 46 50 5A 64 6E` |

So the blend result is bounded to **64…88** (axis outside `40…110` clamps to the end values).

```
0xA3AFC mov r0,r2                     ; blend
0xA3AFE r3 = 0xFFFF2150 ; 0xA3B00 mov.w word_A3B4C(0x621),r0
0xA3B04 mov.b r2,@(r0,r3)             ; byte 0xFFFF2771 = blend
0xA3B06 extu.b r2,r2
0xA3B08 mov.w word_A3B48(0xAB6),r0 ; 0xA3B0A mov.w @(r0,r3),r6   ; r6 = word 0xFFFF2C06 (A result)
0xA3B0E extu.w r6,r5 ; 0xA3B10 mul.l r5,r2                      ; macl = result * blend
0xA3B12/0xA3B14 r2 = 0xFFFF
0xA3B16 sts macl,r6 ; 0xA3B18/0xA3B1A/0xA3B1C shlr2 x3          ; >>6  (64 = 1.0)
0xA3B1E cmp/hi r2,r6 ; 0xA3B20 bt/s 0xA3B26                     ; clamp to 0xFFFF
0xA3B24 mov r6,r2  (fall-through: r2 = r6)
```

**Result store (blend path):** `loc_A3B26` `0xA3B28 mov.w r2,@(r0,r3)` → **word `0xFFFF240A`**
(`word_A3B44 = 0x2BA`).

**Common tail (both branches):**

```
0xA3B2C mov r2,r0 ; 0xA3B2E mov.l off_A3B94,r2 (0xFFFF3A98)
0xA3B30 mov.w r0,@(h'12,r2)                    ; word 0xFFFF3AAA = result
0xA3B32 mov #h'10,r0 ; 0xA3B34 or r0,r4
0xA3B36 mov #h'47,r0 ; 0xA3B38 mov.b r4,@(r0,r7)  ; 0xFFFF3508 |= 0x10  (latch)
0xA3B3A rts (restores macl/pr)
```

**Substitute path** (`0xA3AC6`–`0xA3ACE`, entered only when 1024 > word `0xFFFF2480` **and** bit
0x80 of `0xFFFF354B` is set): `r2 = mov.w @0x9264` = `0x0190` = 400; `mov.w r2,@(0x2BA,0xFFFF2150)`
→ `0xFFFF240A` = 400; `bra loc_A3B2C` → `0xFFFF3AAA` = 400. On this path **`0xFFFF2C06` is not
written** (it keeps its previous value) and the blend at `0xFFFF2771` is not recomputed.

## 6. Overwrite / reset writer

`sub_A4664` (called at `0xA6CF4`, immediately after `sub_A3B98`, i.e. later in the same
`loc_A6CA0` sequence) contains a field-reset block that touches all three outputs of this root with
`r14` as the `0xFFFF2150` base and `r2 = 0` (`0xA4F58 mov #0,r2`):

```
0xA4F6E mov.w word_A5004(0xAB6),r0 ; 0xA4F70 mov.w r2,@(r0,r14)   ; 0xFFFF2C06 := 0
0xA4F72 mov.w word_A5006(0x621),r0 ; 0xA4F74 mov.b r2,@(r0,r14)   ; 0xFFFF2771 := 0
0xA4F76 mov.w word_A5008(0x2BA),r0 ; 0xA4F78 mov.w r2,@(r0,r14)   ; 0xFFFF240A := 0
0xA4F7E mov.w @r6,r0  (r6 = 0x9264) ; 0xA4F80 r6 = 0xFFFF3A98
0xA4F82 mov.w r0,@(h'12,r6)                                       ; 0xFFFF3AAA := 400
0xA4F84 mov.w @r3,r0  (r3 = 0x9266 = 0x00C8) ; 0xA4F86 mov.w r0,@(h'14,r6)  ; 0xFFFF3AAC := 200
```

This is a dead-store/overwrite boundary: within one scheduler pass the reset runs after
`sub_A3A88`, so the three slots are zeroed again unless the latch in `0xFFFF3508` (bit 0x10) is
cleared elsewhere first (§7).

## 7. First consumers — bounded

- No literal pointer to `0xFFFF2C06`, `0xFFFF240A`, `0xFFFF2480`, `0xFFFF2486` or `0xFFFF8520`
  exists in the image (whole-image scan for each `h'FFFFxxxx` literal: zero hits). All access is by
  register offset from the `0xFFFF2150` base or from `gbr`, so static reader enumeration is
  unbounded within this work order's budget. The `h'AB6` / `h'2BA` offset literals appear only in
  `sub_A3A88` (`0xA3ACC`, `0xA3AE8`, `0xA3B08`, `0xA3B28`) and in the `sub_A4664` reset block
  (`0xA4F6E`, `0xA4F76`) plus one further reset pair at `0xA512A`/`0xA5134` in the same module.
- Word `0xFFFF3AAA` is offset `0x12` of the shared `0xFFFF3A98` structure. `mov.w @(h'12,rN)`
  occurs at dozens of unrelated sites; attributing any one of them to this struct instance is not
  possible from the image alone. **Unresolved, bounded.**
- The latch clear for bit 0x10 of byte `0xFFFF3508` was not located (the `mov #0x47` byte sites are
  numerous and each sits on a different base register). **Unresolved, bounded**; without a clear the
  root self-inhibits after its first pass, so the clearing writer is a required but untraced edge.
- `sub_A3A88` returns no value; nothing consumes registers from it.

## 8. Guardrails honoured

- ROM, LST, XML, A2L, findings and scanner/tool sources untouched.
- No physical unit, quantity name or scaling is asserted from table shape, M4R correlation or
  resolver aliasing. Values are reported as raw u16 with their exact evaluation arithmetic only.
- No donor semantics transferred from other roots; `sub_231C8`, `sub_2340C`, `sub_233CC`,
  `sub_23700`, `sub_22F54` and `sub_22EFC` are described here only as they operate on this path.
- Nothing was inferred from the shared `0xFFFF2150`/`0xFFFF3A98` aliasing across roots.

## 9. Deliverables

- `EVIDENCE/EL19A_WO90195_TRACE_V1.md` (this file)
- `EVIDENCE/EL19A_WO90195_TRACE_V1.tsv` — one row per path/branch, bounded negatives included.
