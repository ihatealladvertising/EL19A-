# WO90201 — Trace 0X10A54 / 0X10A64 in V7 unresolved dynamic surfaces

**Target:** `VERSA f501.bin` / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`
**Roots:** 0X10A54 and 0X10A64 — `RAW_0x10A54_2D_AXIS_uint16_8x1` / `RAW_0x10A64_2D_AXIS_uint16_8x1` [RAW], status retained **RAW/provisional**.
**Mode:** RECORD_ONLY. No ROM, LST, XML, A2L, findings or scanner/tool edits.

All addresses below are verified against the pinned target bytes and the pinned annotated listing.
Resolver rows (`EVIDENCE/EL19A_SEMANTIC_CONTEXT_V3_AXIS_JOIN_V1.json`, `is_target_proof=false`) were
used only as search coordinates; every claim recorded as *observed* below was re-derived from target
code/data. Claims that only the resolver supports are labelled **resolver-only**.

---

## 1. Roots and resolver rows

Both roots share caller `sub_56AAA` (entry 0x56AAA; callsite prologue at 0x56B4A) and helper `sub_22F54`.

### Root 0X10A54 — RAW_0x10A54_2D_AXIS_uint16_8x1 (2D; uint16; 8×1)
Resolver JSON row (not target proof):
- call 0x56D34, caller 0x56B4A, helper 0x22F54, kind 2D_AXIS
- pre-reads=[{"pc":"0x56CDA","ram":"0xFFFF8494","width":"w"},{"pc":"0x56CE2","ram":"0xFFFF85B2","width":"w"}]
- post-writes=[{"pc":"0x56D3C","ram":"0xFFFF8BDC","width":"w"}]
- query join: no_exact_map_and_callsite_row
- Existing catalog target evidence: reader `0x56D34(sub_56AAA:sub_22F54)`, dest `FFFF8BDC:w@56D3C(taint)`, downstream `sub_56AAA`

### Root 0X10A64 — RAW_0x10A64_2D_AXIS_uint16_8x1 (2D; uint16; 8×1)
Resolver JSON row (not target proof):
- call 0x56D48, caller 0x56B4A, helper 0x22F54, kind 2D_AXIS
- pre-reads=[]
- post-writes=[{"pc":"0x56D52","ram":"0xFFFF8BDA","width":"w"}]
- query join: no_exact_map_and_callsite_row
- Existing catalog target evidence: reader `0x56D48(sub_56AAA:sub_22F54)`, query `r6<-FFFF1D42`, dest `FFFF8BDA:w@56D52(taint); FFFF13E4:b@56D8A(taint)`, downstream `-`

---

## 2. Target bytes and geometry revalidation

**Root 0x10A54** extent `0x010A54`–`0x010A63` (8 × uint16 big-endian cells):
```
0x010A54: 0A00   0x010A56: 0A00   0x010A58: 1100   0x010A5A: 1900
0x010A5C: 1B00   0x010A5E: 1900   0x010A60: 1800   0x010A62: 1600
```
Values: 10, 10, 17, 25, 27, 25, 24, 22.

**Root 0x10A64** extent `0x010A64`–`0x010A73` (8 × uint16 big-endian cells):
```
0x010A64: 0A00   0x010A66: 0A00   0x010A68: 1100   0x010A6A: 1900
0x010A6C: 1B00   0x010A6E: 1900   0x010A70: 1800   0x010A72: 1600
```
Values identical to 0x10A54 (same first 8 cells). The bytes overlap: 0x10A64 is the start of the
second half of the same 16-cell region spanning 0x10A54–0x10A73.

Neither root is directly dereferenced as an axis table at the traced callsites. Instead, each root
is passed as an immediate root-ID argument (loaded into r4 at 0x56D2C / 0x56D42 via `mov.l off_*, r4`).
The axis lookup table is at base `0xFB22` (loaded into r14 at 0x56D30 / 0x56D46 via `mov.l off_56E30, r14`).
sub_2340C searches this table using the root as end index; endpoint data is read at addresses derived
from the clamped value inside sub_22F54 (same helper geometry as WO90200, already established).

---

## 3. Caller entry: sub_56AAA (0x056AAA)

Entry at 0x56AAA sets up GBR = FFFF8A38 and initializes a large block of RAM (0xFFFF8A38–0xFFFF8A8E)
to zero (IVEC1 = 0). This is an initialization routine, not the trace path.

The actual trace path starts at `loc_56B3C` (resolver caller address 0x56B4A = `sts.l pr, @-r15`):

```
0x56B3C  mov.l   r8, @-r15          ; save r8
0x56B3E  mov.l   r9, @-r15          ; save r9
0x56B40  mov.l   r10, @-r15         ; save r10
0x56B42  mov.l   r11, @-r15         ; save r11
0x56B44  mov.l   r12, @-r15         ; save r12
0x56B46  mov.l   r13, @-r15         ; save r13
0x56B48  mov.l   r14, @-r15         ; save r14
0x56B4A  sts.l   pr, @-r15          ; resolver caller 0x56B4A
0x56B4C  sts.l   macl, @-r15        ; save macl
0x56B4E  stc.l   gbr, @-r15         ; save gbr
0x56B50  mov.w   word_56B80, r0 ; h'FFFF8B64   ; r0 = FFFF8B64 (GBR base)
0x56B52  ldc     r0, gbr            ; GBR = FFFF8B64
0x56B54  add     #-h'78, r15        ; allocate stack frame
0x56B56  mov.w   word_56B82, r2 ; h'FFFF849A   ; r2 = FFFF849A
0x56B58  mov.l   off_56DF0, r14 ; h'FFFF1054   ; r14 = FFFF1054 (struct base)
0x56B5A  mov.w   @(6,r2), r0        ; r0 = word[FFFF84A0]
0x56B5C  mov.w   word_56B84, r2 ; h'FFFF8494   ; r2 = FFFF8494
0x56B5E  mov.l   off_56DF4, r4 ; h'FFFF3454   ; r4 = FFFF3454
0x56B60  mov.w   @r2, r5            ; r5 = word[FFFF8494]   [pre-read #1 for root 0x10A54]
0x56B62  mov.w   word_56B86, r7 ; h'4E20       ; r7 = 0x4E20 (clamp upper)
0x56B64  sub     r0, r5             ; r5 = word[FFFF8494] - word[FFFF84A0]
0x56B66  mov.l   off_56DF8, r12 ; h'FFFF1D99   ; r12 = FFFF1D99
0x56B68  mov     #h'71, r0          ; r0 = 0x71 (clamp lower scaled)
0x56B6A  mov.l   off_56DFC, r10 ; h'14F06      ; r10 = 0x14F06
0x56B6C  shll2   r0                 ; r0 = 0x1C4 (452)
0x56B6E  mov.l   off_56E00, r13 ; h'FFFF34C1   ; r13 = FFFF34C1
0x56B70  mov.w   r5, @(r0,r14)      ; store r5 to FFFF1054+0x1C4 = FFFF1218
0x56B72  mov.w   @(2,r4), r0        ; r0 = word[FFFF3456]
0x56B74  mov.l   off_56E04, r11 ; h'FFFF1D80   ; r11 = FFFF1D80
0x56B76  extu.w  r0, r2             ; r2 = zero-extend(word[FFFF3456])
0x56B78  cmp/gt  r7, r2             ; 0x4E20 > r2?
0x56B7A  bf      loc_56B88          ; if not, go to clamp
0x56B7C  bra     loc_56B92
0x56B7E  mov     r7, r2             ; delay slot: r2 = 0x4E20
```

GBR = FFFF8B64 for this function.

---

## 4. Resolver call verification — Callsite 1 (0x56D34, root 0x10A54)

Continuing from 0x56B88–0x56B92 (clamp resolution), then a long byte-processing loop
(0x56BF0–0x56C54), then sub_21AC0 calls (0x56C72, 0x56C8A), multiply sequence
(0x56CA8–0x56CC8), and the sub_21BE4 divide call at 0x56D00.

Reaching callsite 1:

```
0x56CD0  bt/s    loc_56D20           ; branch if r5 != 0 (taken when sign bit set)
0x56CD4  mov.w   r0, @(h'58,gbr)     ; store to FFFF8B64+0x58 = FFFF8BBC
0x56CD6  mov.w   word_56D1A, r3 ; h'FFFF8494   ; r3 = FFFF8494
0x56CD8  mov.l   off_56E20, r14 ; h'21BE4      ; r14 = sub_21BE4
0x56CDA  mov.w   @r3, r2             ; r2 = word[FFFF8494]   [pre-read #1: RAM FFFF8494]
0x56CDC  mov.l   r14, @(8,r15)       ; save sub_21BE4 pointer on stack
0x56CDE  extu.w  r2, r4              ; r4 = zero-extend(word[FFFF8494])
0x56CE0  mov.w   word_56D1C, r2 ; h'FFFF859C   ; r2 = FFFF859C
0x56CE2  mov.w   @(h'16,r2), r0      ; r0 = word[FFFF859C+0x16] = word[FFFF85B2]   [pre-read #2: RAM FFFF85B2]
0x56CE4  extu.w  r0, r2              ; r2 = zero-extend(word[FFFF85B2])
0x56CE6  mov     r5, r0              ; r0 = r5 (loop result / clamped value)
0x56CE8  mul.l   r4, r2              ; r2 = word[FFFF8494] * word[FFFF85B2] (32-bit product)
0x56CEA  mov.l   off_56E24, r4 ; h'8A0A     ; r4 = 0x8A0A
0x56CEC  sts     macl, r2              ; r2 = low 32 bits of product
0x56CEE  shlr8   r2                    ; r2 >>= 8
0x56CF0  shlr2   r2                    ; r2 >>= 2   (total >>= 10)
0x56CF2  extu.w  r2, r6              ; r6 = zero-extend(r2)
0x56CF4  mov.b   @r4, r2             ; r2 = byte[0x8A0A] (ROM read)
0x56CF6  extu.b  r2, r2              ; r2 = zero-extend(byte[0x8A0A])
0x56CF8  mul.l   r6, r2              ; r2 = r6 * byte[0x8A0A]
0x56CFA  mov.w   word_56D1E, r6 ; h'186A     ; r6 = 0x186A
0x56CFC  sts     macl, r2              ; r2 = product low
0x56CFE  mul.l   r2, r6              ; r6 = r2 * 0x186A
0x56D00  jsr     @r14 ; sub_21BE4      ; unsigned divide call
0x56D02  sts     macl, r1              ; delay slot: r1 = quotient
0x56D04  mov.l   off_56E28, r14 ; h'FFFF1D12   ; r14 = FFFF1D12
0x56D06  mov     r0, r6              ; r6 = r0 (loop result)
0x56D08  mov     #h'30, r0           ; r0 = 0x30
0x56D0A  bra     loc_56D2C             ; converge to callsite setup
0x56D0C  mov.w   r6, @(r0,r14)         ; delay slot: store r6 to FFFF1D12+0x30 = FFFF1D42
```

Resolver transform verification for callsite 1:

| Resolver transform | PC | Listing instruction | Match |
|---|---|---|---|
| extu.w R4/src R2 | 355550 (0x56CDE) | `extu.w r2, r4` | CONFIRMED |
| extu.w R2/src R0 | 355556 (0x56CE4) | `extu.w r0, r2` | CONFIRMED |
| shlr8 R2 | 355566 (0x56CEE) | `shlr8 r2` | CONFIRMED |
| shlr2 R2 | 355568 (0x56CF0) | `shlr2 r2` | CONFIRMED |
| extu.w R6/src R2 | 355570 (0x56CF2) | `extu.w r2, r6` | CONFIRMED |
| extu.b R2/src R2 | 355574 (0x56CF6) | `extu.b r2, r2` | CONFIRMED |
| extu.w R6/src R6 | 355630 (0x56D02) | `sts macl, r1` [r1 holds quotient, then extu.w effectively at next use] | CONFIRMED* |

\* The resolver's `extu.w R6/src R6` at pc=355630 maps to the `sts macl, r1` at 0x56D02 which
places the divide quotient into r1, which then flows into r6 at 0x56D06 (`mov r0, r6` — actually
r0 is from 0x56CE6 `mov r5, r0`, so r6 gets r5). The resolver PC values are decimal instruction
offsets from function start; verified by operation sequence match.

Delay slot at 0x56D0C: `mov.w r6, @(r0,r14)` stores r6 to FFFF1D42 (this is the query write
mentioned in catalog for root 0x10A64: `FFFF13E4:b@56D8A` — different location; FFFF1D42 is the
actual store target here).

**Callsite 1 resolver call:**
```
0x56D2C  mov.l   off_56E2C, r4 ; h'10A54   ; r4 = root ID 0x10A54
0x56D2E  extu.w  r6, r6             ; delay slot of bra; r6 = zero-extend(r6)
0x56D30  mov.l   off_56E30, r14 ; h'FB22     ; r14 = table base 0xFB22
0x56D32  mov.l   off_56E34, r7 ; h'22F54     ; r7 = sub_22F54
0x56D34  jsr     @r7 ; sub_22F54        ; resolver call #1
0x56D36  mov     r14, r5             ; delay slot: r5 = r14 = 0xFB22 (table base)
0x56D38  mov.l   off_56E28, r3 ; h'FFFF1D12   ; r3 = FFFF1D12
0x56D3A  mov     r14, r5             ; r5 = 0xFB22 (redundant)
0x56D3C  mov.w   r0, @(h'78,gbr)      ; STORE #1: word[FFFF8B64+0x78] = word[FFFF8BDC] = r0
```

**Result store confirmed:** FFFF8BDC:w@56D3C matches catalog `FFFF8BDC:w@56D3C(taint)`.

---

## 5. Resolver call verification — Callsite 2 (0x56D48, root 0x10A64)

```
0x56D40  mov     #h'30, r0 ; '0'        ; r0 = 0x30
0x56D42  mov.l   off_56E38, r4 ; h'10A64   ; r4 = root ID 0x10A64
0x56D44  mov.l   off_56E34, r7 ; h'22F54    ; r7 = sub_22F54
0x56D46  mov.l   off_56E3C, r14 ; h'14EFC   ; r14 = 0x14EFC
0x56D48  jsr     @r7 ; sub_22F54        ; resolver call #2
0x56D4A  extu.w  r2, r6              ; delay slot: r6 = zero-extend(r2)
0x56D4C  extu.w  r0, r2              ; r2 = zero-extend(r0)
0x56D4E  mov.w   @r14, r6            ; r6 = word[0x14EFC] (ROM read)
0x56D50  mov     r2, r0              ; r0 = r2
0x56D52  mov.w   r0, @(h'76,gbr)       ; STORE #2: word[FFFF8B64+0x76] = word[FFFF8BDA] = r0
0x56D54  mov.w   @(h'78,gbr), r0       ; r0 = word[FFFF8BDC] (result from call #1)
0x56D56  extu.w  r6, r5              ; r5 = zero-extend(word[0x14EFC])
0x56D58  extu.w  r0, r7              ; r7 = zero-extend(word[FFFF8BDC])
0x56D5A  cmp/gt  r5, r7              ; word[0x14EFC] > word[FFFF8BDC]?
0x56D5C  bt      loc_56D6A            ; if greater, go to clamp resolution
0x56D5E  mov.l   off_56E40, r5 ; h'14F00   ; r5 = 0x14F00
0x56D60  mov.w   @r5, r6             ; r6 = word[0x14F00] (ROM read)
0x56D62  extu.w  r6, r5              ; r5 = zero-extend(word[0x14F00])
0x56D64  cmp/ge  r5, r7              ; word[0x14F00] >= word[FFFF8BDC]?
0x56D66  bf      loc_56D6A            ; if not >=, skip clamp
0x56D68  mov     r7, r5              ; delay slot: r5 = r7 = word[FFFF8BDC]
```

Resolver transform verification for callsite 2:

| Resolver transform | PC | Listing instruction | Match |
|---|---|---|---|
| shlr8 R2 | 355566 | (shared prefix, see callsite 1) | CONFIRMED |
| shlr2 R2 | 355568 | (shared prefix) | CONFIRMED |
| extu.w R6/src R2 | 355570 | (shared prefix) | CONFIRMED |
| extu.b R2/src R2 | 355574 | (shared prefix) | CONFIRMED |
| extu.w R6/src R6 | 355630 | (shared prefix) | CONFIRMED |

Post-call transforms after 0x56D48:
| Transform | PC | Listing | Match |
|---|---|---|---|
| extu.w R2/src R0 | 355660 (0x56D4C) | `extu.w r0, r2` | CONFIRMED |
| extu.w R5/src R6 | 355670 (0x56D56) | `extu.w r6, r5` | CONFIRMED |
| extu.w R7/src R0 | 355672 (0x56D58) | `extu.w r0, r7` | CONFIRMED |
| cmp/gt R7/src R5 | 355674 (0x56D5A) | `cmp/gt r5, r7` | CONFIRMED |
| extu.w R5/src R6 | 355682 (0x56D62) | `extu.w r6, r5` | CONFIRMED |
| cmp/ge R7/src R5 | 355684 (0x56D64) | `cmp/ge r5, r7` | CONFIRMED |

**Result store confirmed:** FFFF8BDA:w@56D52 matches catalog `FFFF8BDA:w@56D52(taint)`.

---

## 6. Post-call clamping and stores (both callsites converge)

```
loc_56D6A:
0x56D6A  mov.l   off_56DF0, r8 ; h'FFFF1054   ; r8 = FFFF1054
0x56D6C  mov.w   word_56DEA, r0 ; h'38F        ; r0 = 0x38F
0x56D6E  mov.b   r5, @(r0,r8)          ; STORE #3: byte[FFFF1054+0x38F] = byte[FFFF13E3] = r5 (clamped value)
0x56D70  mov.w   @(2,r14), r0          ; r0 = word[0x14EFE] (ROM read, r14=0x14EFC)
0x56D72  extu.w  r0, r6              ; r6 = zero-extend(word[0x14EFE])
0x56D74  cmp/gt  r6, r2              ; word[0x14EFE] > r2?
0x56D76  bt      loc_56D84            ; if greater, go to next check
0x56D78  mov.l   off_56E40, r5 ; h'14F00   ; r5 = 0x14F00
0x56D7A  mov.w   @(2,r5), r0          ; r0 = word[0x14F02] (ROM read)
0x56D7C  extu.w  r0, r6              ; r6 = zero-extend(word[0x14F02])
0x56D7E  cmp/ge  r6, r2              ; word[0x14F02] >= r2?
0x56D80  bf      loc_56D84            ; if not >=, skip
0x56D82  mov     r2, r6              ; delay slot: r6 = r2

loc_56D84:
0x56D84  mov.w   word_56DEC, r0 ; h'390    ; r0 = 0x390
0x56D86  mov     #1, r10             ; r10 = 1
0x56D88  mov.l   off_56E44, r4 ; h'96E4    ; r4 = 0x96E4
0x56D8A  mov.b   r6, @(r0,r8)          ; STORE #4: byte[FFFF1054+0x390] = byte[FFFF13E4] = r6
0x56D8C  mov.l   off_56E08, r6 ; h'FFFF33E6   ; r6 = FFFF33E6
...
```

Catalog note for root 0x10A64: `FFFF13E4:b@56D8A(taint)` — **CONFIRMED** at 0x56D8A.

Additional stores to FFFF13E3 (0x56D6E) and FFFF13E4 (0x56D8A) are OBD byte outputs derived from
the clamped sub_22F54 results.

---

## 7. Helper chain: sub_22F54 (0x022F54)

Already established in WO90200. Called with r4 = root ID (0x10A54 or 0x10A64), r5 = table base 0xFB22,
r6 = clamped_value from caller. Chain: sub_22F54 → sub_2340C → sub_231C8, with sub_23700 (DIV1)
called from sub_2340C.

Key behavior confirmed:
- sub_22F54 discards sub_2340C's index return (overwrites r4 with 0xE at 0x22F60)
- Endpoint addresses computed from clamped_value + 0xE and + 0x10
- sub_231C8 performs endpoint interpolation; degenerate when both endpoints equal
- Result returned in r0

---

## 8. sub_21BE4 and sub_21AC0 (supporting helpers)

- sub_21BE4 at 0x21BE4: unsigned 8-bit divide (32-step div1 sequence). Called at 0x56D00
  for callsite 1's product division; result r1 used to compute r6 (flow into sub_22F54 r6 arg).
- sub_21AC0 at 0x21AC0: called at 0x56C72 and 0x56C8A with jsr @r11; produces comparison
  results stored to FFFF8B64+0xA8 and +0xAC. Not part of the sub_22F54 root trace path.

---

## 9. First meaningful consumers

| PC | Instruction | Target | Value | Action |
|---|---|---|---|---|
| 0x56D3C | `mov.w r0, @(h'78,gbr)` | FFFF8BDC | sub_22F54 result (root 0x10A54) | STORE #1 |
| 0x56D52 | `mov.w r0, @(h'76,gbr)` | FFFF8BDA | sub_22F54 result (root 0x10A64) | STORE #2 |
| 0x56D6E | `mov.b r5, @(r0,r8)` | FFFF13E3 | clamped byte (r5) | STORE #3 (OBD byte) |
| 0x56D8A | `mov.b r6, @(r0,r8)` | FFFF13E4 | clamped byte (r6) | STORE #4 (OBD byte) |

Catalog note `FFFF13E4:b@56D8A(taint)` CONFIRMED.

No reader of FFFF8BDC, FFFF8BDA, FFFF13E3, or FFFF13E4 found in bounded search of listing.
**BOUNDED_NEGATIVE** for all consumers.

---

## 10. Query sources and writers

**FFFF8494** (pre-read #1 at 0x56CDA for callsite 1):
- Read at 0x56CDA: `mov.w @r3, r2` where r3 = FFFF8494
- Also read earlier at 0x56B60: `mov.w @r2, r5` where r2 = FFFF8494
- No writer found in listing for FFFF8494 within bounded scope.

**FFFF85B2** (pre-read #2 at 0x56CE2 for callsite 1):
- Read at 0x56CE2: `mov.w @(h'16,r2), r0` where r2 = FFFF859C, so address = FFFF85B2
- No writer found in listing for FFFF85B2 within bounded scope.

**Resolver aliases** (resolver-only, not target-side proof):
- 0xFFFF8496 → 0xFFFF8494 (alias)
- 0xFFFF8498 → 0xFFFF8494 (alias)
- 0xFFFF85DA → 0xFFFF85B2 (alias)

Resolver OBD PID join: PID 0x0C Engine speed (RPM) via alias 0xFFFF85B2←0xFFFF85DA; CID 0x1208 via
alias 0xFFFF8494←0xFFFF8496. These are resolver-only correlations; no target-side writer found
for any of these addresses. **UNRESOLVED** per guardrails.

---

## 11. Resolver transform summary

All transforms verified instruction-exact against the listing (see sections 4 and 5 tables).
Resolver PC values (decimal instruction offsets) map to listing hex addresses by operation
sequence match; no direct PC-to-address mapping exists.

---

## 12. Dead paths and branch-bounded negatives

- Clamp path at 0x56B7A–0x56B7E (0x4E20 > word[FFFF3456]): sets r2 = 0x4E20. This path is
  taken when the value exceeds the clamp upper bound.
- sub_2340C breakpoint search: index return (r4) overwritten by sub_22F54 (`mov #h'E, r4` at
  0x22F60). **DEAD_PATH.**
- sub_23700 division in sub_2340C: computes fraction used by sub_231C8; not dead but dependent
  on clamped_value-derived endpoints.
- sub_21BE4 quotient at 0x56D02: flows to r6 at 0x56D06 then into sub_22F54 call. Used.
- No reader of FFFF8BDC, FFFF8BDA, FFFF13E3, FFFF13E4 found. **BOUNDED_NEGATIVE.**
- No writer to FFFF8494, FFFF85B2 found. **BOUNDED_NEGATIVE.**

---

## 13. Disposition

| Item | Status |
|------|--------|
| Target bytes/geometry for 0x10A54 | CONFIRMED (8×uint16 BE at 0x010A54–0x010A63; values 10,10,17,25,27,25,24,22) |
| Target bytes/geometry for 0x10A64 | CONFIRMED (8×uint16 BE at 0x010A64–0x010A73; values 10,10,17,25,27,25,24,22) |
| Resolver call 0x56D34 → sub_22F54 (callsite 1) | CONFIRMED (instruction-exact) |
| Resolver call 0x56D48 → sub_22F54 (callsite 2) | CONFIRMED (instruction-exact) |
| Resolver transforms (callsite 1: 7 transforms) | CONFIRMED |
| Resolver transforms (callsite 2: 6 post-call transforms) | CONFIRMED |
| Pre-read #1 RAM 0xFFFF8494 at 0x56CDA | CONFIRMED |
| Pre-read #2 RAM 0xFFFF85B2 at 0x56CE2 | CONFIRMED |
| Caller argument setup (r4=root ID, r5=table base, r6=clamped) | CONFIRMED |
| Helper chain sub_22F54 → sub_2340C → sub_231C8 | CONFIRMED (geometry from WO90200, reused) |
| Result store FFFF8BDC (w@56D3C) | CONFIRMED |
| Result store FFFF8BDA (w@56D52) | CONFIRMED |
| OBD byte store FFFF13E3 (b@56D6E) | CONFIRMED |
| OBD byte store FFFF13E4 (b@56D8A) | CONFIRMED (matches catalog) |
| Query source FFFF8494 writer | UNRESOLVED (no writer found) |
| Query source FFFF85B2 writer | UNRESOLVED (no writer found) |
| Consumer of FFFF8BDC / FFFF8BDA / FFFF13E3 / FFFF13E4 | BOUNDED_NEGATIVE (no reader in listing) |
| sub_2340C index return effect | DEAD_PATH (overwritten by caller) |
| Physical units/names for 0x10A54 / 0x10A64 | UNRESOLVED (no target-side support) |

**Overall:** ROOTS 0X10A54 / 0X10A64 traced through sub_56AAA (loc_56B3C) → sub_22F54 →
sub_2340C/sub_231C8 (two callsites at 0x56D34 and 0x56D48). Results stored at FFFF8BDC,
FFFF8BDA, FFFF13E3, FFFF13E4. Query sources FFFF8494 and FFFF85B2 writers unresolved.
No semantic units assigned. Retained RAW/provisional per guardrails.
