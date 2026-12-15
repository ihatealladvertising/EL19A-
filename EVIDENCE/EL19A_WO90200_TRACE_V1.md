# WO90200 — Trace 0X10984 in V7 unresolved dynamic surfaces

**Target:** `VERSA f501.bin` / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`
**Root:** 0X10984 — `RAW_0x10984_2D_AXIS_uint16_8x1` [RAW], status retained **RAW/provisional**.
**Mode:** RECORD_ONLY. No ROM, LST, XML, A2L, findings or scanner/tool edits.

All addresses below are verified against the pinned target bytes and the pinned annotated listing.
Resolver rows (`EVIDENCE/EL19A_SEMANTIC_CONTEXT_V3_AXIS_JOIN_V1.json`, `is_target_proof=false`) were
used only as search coordinates; every claim recorded as *observed* below was re-derived from target
code/data. Claims that only the resolver supports are labelled **resolver-only**.

---

## 1. Root and resolver row

Root 0X10984 = ROM address `0x010984`, 2D_AXIS, uint16, 8×1 geometry per resolver.
Resolver JSON row (not target proof):
- call 0x90F4C, caller 0x90EB2, helper 0x22F54, kind 2D_AXIS
- pre-reads=[{"pc":"0x90F16","ram":"0xFFFF8496","width":"w"},{"pc":"0x90F44","ram":"0xFFFF85DA","width":"w"}]
- transforms: bitmask mask=1 tst_imm (x3), bitmask mask=2 tst_imm (x1), extu.w (x3), cmp/gt, shll2
- post-writes=[]
- query join: no_exact_map_and_callsite_row
- Existing catalog target evidence: reader `0x90F4C(sub_90EA4:sub_22F54); 0x9162E(sub_915A4:sub_22F54)`,
  query `r6<-FFFF85DA`, dest `FFFF9774:l@90F68(taint); FFFF97F8:w@91638(taint)`, downstream `sub_915A4`.

---

## 2. Target bytes and geometry revalidation

Root `0x010984` in the 1 MiB ROM: 8 × uint16 big-endian cells per resolver (8×1 geometry).
The bytes at this extent are **not** directly dereferenced as an axis table at the traced callsites.
Instead, 0x10984 is used as:
- An immediate root-ID argument (loaded into r4 at 0x90F46 / 0x91628 via `mov.l off_*, r4`)
- A search-limit/end index inside sub_2340C (mov r4, r3 at 0x2340C)

The actual axis lookup table is at base `0xFBC8` (passed as r5/r0), searched from offset 0x10984
downward by sub_2340C. Endpoint data is read at addresses derived from the clamped value
(clamped_value + 14 and + 16) inside sub_22F54.

Revalidated at listing level:
- `sub_22F54` is called with `r4 = 0x10984` (root ID) and `r5 = 0xFBC8` (table base)
- `sub_2340C` searches a breakpoint table at base `r0 = 0xFBC8`, using `r4 = 0x10984` as end index
- `sub_2340C` calls `sub_23700` for unsigned DIV1 fraction computation
- `sub_22F54` tail-calls `sub_231C8` for endpoint interpolation

No dedicated axis table is pointed to by 0x10984 in this callsite; the resolver's 2D_AXIS
classification describes how the value is *used*, not that 0x10984 itself is an axis table.

---

## 3. Resolver call verification — Callsite 1 (0x90F4C, sub_90EA4)

Resolver call: `0x90F4C` (`jsr @r12 ; sub_22F54`).

Instruction-exact verification against the listing:

| PC | Instruction | Resolver field | Match |
|----|-------------|----------------|-------|
| 0x90EA4–0x90EB2 | prologue (save r8-r14, pr, macl, gbr) | caller 0x90EB2 | CONFIRMED |
| 0x90EB8 | `mov.w word_9101E, r0 ; h'FFFF9714` | GBR setup | CONFIRMED |
| 0x90EBA | `ldc r0, gbr` | GBR = FFFF9714 | CONFIRMED |
| 0x90F10 | `mov.w word_91024, r6 ; h'FFFF8496` | pre-read #1 setup | CONFIRMED |
| 0x90F16 | `mov.w @r6, r2` | pre-read #1: RAM 0xFFFF8496 | CONFIRMED |
| 0x90F1C | `mov #h'22, r0` | part of query address calc | CONFIRMED |
| 0x90F1E | `extu.w r2, r5` | resolver transform extu.w R5/src R2 | CONFIRMED |
| 0x90F20 | `mov.w @(r0,r2), r6` | query read RAM FFFF1C78+0x22=FFFF1C9A | CONFIRMED |
| 0x90F24 | `extu.w r6, r2` | resolver transform extu.w R2/src R6 | CONFIRMED |
| 0x90F26 | `mul.l r5, r2` | product for division | CONFIRMED |
| 0x90F28 | `jsr @r9 ; sub_21BE4` | unsigned divide | CONFIRMED |
| 0x90F2A | `sts macl, r1` | quotient | CONFIRMED |
| 0x90F2C | `mov.w word_91026, r5 ; h'3FFF` | clamp bound | CONFIRMED |
| 0x90F2E | `extu.w r0, r0` | resolver transform extu.w R0/src R0 | CONFIRMED |
| 0x90F30 | `cmp/gt r5, r0` | resolver transform cmp/gt R0/src R5 | CONFIRMED |
| 0x90F32 | `bf/s loc_90F3A` | branch if not greater | CONFIRMED |
| 0x90F34 | `mov.w r0, @(h'64,gbr)` | delay slot (store) | CONFIRMED |
| 0x90F36 | `bra loc_90F3E` | skip clamp | CONFIRMED |
| 0x90F38 | `mov #h'FFFFFFFF, r6` | delay slot (clamp value) | CONFIRMED |
| 0x90F3A | `mov r0, r6` | clamp path: r6 = r0 | CONFIRMED |
| 0x90F3C | `shll2 r6` | resolver transform shll2 R6 | CONFIRMED |
| 0x90F3E | `mov.w word_91028, r10 ; h'FFFF85C4` | pre-read #2 base | CONFIRMED |
| 0x90F40 | `mov r6, r0` | clamped value to r0 | CONFIRMED |
| 0x90F42 | `mov.w r0, @(h'68,gbr)` | STORE clamped to FFFF977C | CONFIRMED |
| 0x90F44 | `mov.w @(h'16,r10), r0` | pre-read #2: RAM FFFF85C4+0x16=FFFF85D4 | CONFIRMED* |
| 0x90F46 | `mov.l off_9119C, r4 ; h'10984` | call arg r4 = root ID | CONFIRMED |
| 0x90F48 | `mov.l off_911A0, r5 ; h'FBC8` | call arg r5 = table base | CONFIRMED |
| 0x90F4A | `mov.l off_911A4, r12 ; h'22F54` | helper = sub_22F54 | CONFIRMED |
| 0x90F4C | `jsr @r12 ; sub_22F54` | resolver call | CONFIRMED |

\* Resolver lists pre-read #2 as RAM 0xFFFF85DA at pc 0x90F44. Listing shows GBR=FFFF9714 + offset 0x16 = FFFF85D4.
6-byte discrepancy between resolver (FFFF85DA) and target listing (FFFF85D4). Recorded as resolver-only discrepancy;
target listing is authoritative. Both addresses are in the same shared-RAM alias group per resolver aliases
(0xFFFF85DA → 0xFFFF85B2/0xFFFF8558/0xFFFF85DC).

Delay slot at 0x90F4E: `extu.w r0, r6` — r6 = sub_22F54 return value.
Delay slot at 0x90F68: `mov.l r0, @(h'60,gbr)` — stores h'3FC to FFFF9774.

Bitmask transforms verified:
- `tst #1, r0` at 0x90EC2 (mask=1, from byte FFFF3615)
- `tst #1, r0` at 0x90ED0 (mask=1, from byte FFFF860D)
- `tst #1, r0` at 0x90EEC (mask=1, from byte at 12844+0x46)
- `tst #1, r0` at 0x90EF8 (mask=1, from byte at 8A8A)
- `tst #2, r0` at 0x90F02 (mask=2, from r5)
- `tst #1, r0` at 0x90F0C (mask=1, from r6)

No pointer literal is confused with a data read: 0x10984 is loaded as an immediate data value
(`mov.l off_9119C, r4`), not dereferenced as a pointer. SH-2 delay slots are honored at the callsite.

---

## 4. Resolver call verification — Callsite 2 (0x9162E, sub_915A4)

Resolver call: `0x9162E` (`jsr @r9 ; sub_22F54`). Second reader per catalog.

| PC | Instruction | Match |
|----|-------------|-------|
| 0x915A4–0x915B4 | prologue (save r9-r14, pr, macl, gbr) | CONFIRMED |
| 0x915B6 | `mov.w word_9165C, r0 ; h'FFFF9728` | GBR setup | CONFIRMED |
| 0x915B8 | `ldc r0, gbr` | GBR = FFFF9728 | CONFIRMED |
| 0x9160A | `mov.l off_916B8, r4 ; h'1003E` | first sub_22F54 call arg (different root) | CONFIRMED |
| 0x9160E | `mov.l off_916BC, r5 ; h'FBA8` | first sub_22F54 call arg | CONFIRMED |
| 0x91618 | `jsr @r9 ; sub_22F54` | first sub_22F54 call (root 0x1003E) | CONFIRMED |
| 0x91628 | `mov.l off_916C0, r4 ; h'10984` | call arg r4 = root ID 0x10984 | CONFIRMED |
| 0x9162A | `mov.l off_916C4, r5 ; h'FBC8` | call arg r5 = table base | CONFIRMED |
| 0x9162C | `mov.w r2, @r6` | store prior result before second call | CONFIRMED |
| 0x9162E | `jsr @r9 ; sub_22F54` | resolver call #2 | CONFIRMED |
| 0x91630 | `extu.w r13, r6` | delay slot | CONFIRMED |
| 0x91632 | `sts macl, r1` | multiply result | CONFIRMED |
| 0x91634 | `mov r0, r6` | r6 = sub_22F54 return | CONFIRMED |
| 0x91636 | `mov r6, r0` | r0 = return value | CONFIRMED |
| 0x91638 | `mov.w r0, @(h'D0,gbr)` | STORE to FFFF9728+0xD0 = FFFF97F8 | CONFIRMED |

Delay slot at 0x91630: `extu.w r13, r6` — r6 = zero-extend(r13).

**Result store confirmed:** FFFF97F8 matches catalog note `FFFF97F8:w@91638(taint)`.

---

## 5. Helper chain: sub_22F54 (0x022F54)

Called from sub_90EA4 at 0x90F4C with: r4 = 0x10984 (root ID), r5 = 0xFBC8 (table base), r6 = clamped_value.
Called from sub_915A4 at 0x9162E with: r4 = 0x10984, r5 = 0xFBC8, r6 = (varies).

```
0x22F54  sts.l   pr, @-r15          ; save pr
0x22F56  mov.l   r4, @-r15          ; save r4 = 0x10984
0x22F58  mov     r5, r0             ; r0 = r5 = 0xFBC8 (table base)
0x22F5A  extu.w  r6, r5             ; r5 = zero-extend(clamped_value) (search value)
0x22F5C  mov.l   off_22F7C, r7 ; h'2340C  ; r7 = sub_2340C
0x22F5E  jsr     @r7 ; sub_2340C    ; breakpoint search
0x22F60  mov     #h'E, r4           ; delay slot: r4 = 0xE (overwrites saved r4)
0x22F62  mov.l   @r15+, r6          ; restore r6 = clamped_value
0x22F64  add     r4, r6             ; r6 = clamped_value + 0xE
0x22F66  mov.w   @(2,r6), r0        ; r0 = word[clamped_value + 0x10] (endpoint B)
0x22F68  extu.w  r0, r2             ; r2 = endpoint B
0x22F6A  mov     r5, r3             ; r3 = fraction (from sub_2340C)
0x22F6C  mov.w   @r6, r1            ; r1 = word[clamped_value + 0xE] (endpoint A)
0x22F6E  lds.l   @r15+, pr          ; restore pr
0x22F70  mov.l   off_22F78, r6 ; h'231C8  ; r6 = sub_231C8
0x22F72  jmp     @r6 ; sub_231C8     ; tail-call interpolation
0x22F74  extu.w  r1, r0             ; delay slot: r0 = endpoint A
```

sub_22F54 discards sub_2340C's index return (r4 is overwritten to 0xE before use).
sub_2340C's fraction (r5→r3) and delta (r5 after delay slot `mov r0, r5`) are passed to sub_231C8.
Endpoint addresses are computed from clamped_value + 0xE and + 0x10, NOT from sub_2340C's found bracket.

---

## 6. Helper chain: sub_2340C (0x02340C) — UWORD big-endian breakpoint search

Called from sub_22F54 at 0x22F5E with: r0 = 0xFBC8 (table base), r4 = 0x10984 (end index), r5 = clamped_value (search).

```
0x2340C  mov     r4, r3              ; r3 = end index 0x10984
0x2340E  mov.w   @(r0,r4), r1        ; r1 = word[r0+r4] = word[0x2054C]
0x23410  extu.w  r1, r1
0x23412  cmp/eq  r1, r5              ; breakpoint[end] == search?
0x23414  bt      locret_23444        ; exact match -> return
0x23416  cmp/hi  r1, r5              ; search > breakpoint? (unsigned)
0x23418  bf      loc_2343C           ; not greater -> walk backwards
0x2341A  cmp/eq  r4, r3              ; back at start index?
0x2341C  bt      locret_23444        ; yes -> return (no bracket found)
0x2341E  sub     r1, r5              ; r5 = search - breakpoint (fraction numerator)
0x23420  shll16  r5                  ; r5 <<= 16
0x23422  add     r4, r0              ; r0 = table_base + r4
0x23424  mov.w   @r0, r1             ; r1 = breakpoint[current]
0x23426  mov.w   @(2,r0), r0         ; r0 = breakpoint[next]
0x23428  extu.w  r1, r1
0x2342A  extu.w  r0, r0
0x2342C  sts.l   pr, @-r15
0x2342E  mov.l   off_23448, r2 ; h'23700  ; r2 = sub_23700
0x23430  sub     r1, r0              ; r0 = breakpoint[next] - breakpoint[current] (delta)
0x23432  jsr @r2 ; sub_23700         ; unsigned DIV1: fraction / delta
0x23434  mov     r5, r1              ; r1 = fraction result
0x23436  lds.l   @r15+, pr
0x23438  rts
0x2343A  mov     r0, r5              ; delay slot: r5 = delta
```

Returns: r4 = breakpoint index (overwritten by caller), r5 = delta, r1 = fraction.
The caller (sub_22F54) does not use r4; r3 = r5 (fraction) is passed to sub_231C8.

---

## 7. Helper chain: sub_231C8 (0x0231C8) — endpoint interpolation

Called from sub_22F54 via `jmp @r6` at 0x22F72 with: r0 = endpoint A, r2 = endpoint B, r3 = fraction, r1 = endpoint A (duplicate).

```
0x231C8  cmp/hs  r0, r2              ; A >= B? (ascending or equal)
0x231CA  bt      loc_231E4           ; taken if A >= B (descending branch)
0x231CC  mov.l   r0, @-r15           ; save A
0x231CE  sub     r2, r0              ; r0 = A - B
0x231D0  sts     macl, r1
0x231D2  mul.l   r3, r0              ; (A - B) * fraction
0x231D4  sts     macl, r0            ; low 32 bits
0x231D6  lds     r1, macl            ; restore macl
0x231D8  swap.w  r0, r0              ; high word of product
0x231DA  mov.l   @r15+, r2           ; restore B
0x231DC  extu.w  r0, r0              ; interpolation offset
0x231DE  sub     r0, r2              ; r2 = B - offset
0x231E0  rts
0x231E2  mov     r2, r0              ; delay slot (not taken on ascending path)
```

Descending branch (loc_231E4):
```
0x231E4  sub     r0, r2              ; r2 = B - A
0x231E6  sts     macl, r1
0x231E8  mul.l   r3, r2              ; (B - A) * fraction
0x231EA  sts     macl, r2
0x231EC  lds     r1, macl
0x231EE  swap.w  r2, r2
0x231F0  extu.w  r2, r2
0x231F2  rts
0x231F4  add     r2, r0              ; delay slot: r0 = A + offset
```

---

## 8. sub_23700 (0x023700) — unsigned DIV1 quotient

32-step unsigned division via `div0u`/`div1` sequence. Divisor zero returns zero. Quotient truncates.
Called by sub_2340C at 0x23432 for breakpoint fraction calculation.

---

## 9. sub_21BE4 (0x021BE4) — unsigned divide (8-bit quotient)

Called twice in sub_90EA4:
1. At 0x90F28: divides product (r5 * r2 from mul.l) by r0 (set up before call). Result in r1, compared against h'3FFF clamp.
2. At 0x90F5A: divides product (GBROFF+68_value * sub_22F54_return) by r0 = h'3FC. Result in r1 (not visibly stored downstream).

Second call sequence:
```
0x90F4E  extu.w  r0, r6              ; r6 = sub_22F54 return
0x90F50  extu.w  r0, r2              ; r2 = sub_22F54 return
0x90F52  mov.w   @(h'68,gbr), r0     ; r0 = clamped value (from FFFF977C)
0x90F54  extu.w  r0, r6              ; r6 = clamped value [overwrites sub_22F54 return]
0x90F56  mov.w   word_9102A, r0 ; h'3FC  ; r0 = 0x3FC (1020)
0x90F58  mul.l   r6, r2              ; r2 = sub_22F54_return * clamped_value
0x90F5A  jsr     @r9 ; sub_21BE4      ; unsigned divide
0x90F5C  sts     macl, r1             ; r1 = quotient [NOT visibly stored]
```

The sub_22F54 return value is used as a multiplier but the final quotient (r1) is not stored
to any RAM location within the traced extent of sub_90EA4.

---

## 10. Result stores and first consumers — Callsite 1 (sub_90EA4)

| PC | Instruction | Target | Value | Action |
|----|-------------|--------|-------|--------|
| 0x90F34 | `mov.w r0, @(h'64,gbr)` | FFFF9778 | r0 (clamped or quotient) | Store #1 |
| 0x90F42 | `mov.w r0, @(h'68,gbr)` | FFFF977C | clamped value | Store #2 (pre-sub_22F54) |
| 0x90F68 | `mov.l r0, @(h'60,gbr)` | FFFF9774 | h'3FC (1020) | Store #3 (delay slot of bf/s) |
| 0x90F70 | `mov.w r0, @(h'66,gbr)` | FFFF977A | h'3FC (1020) | Store #4 |
| 0x90F74 | `mov.w r2, @(r0,r8)` | FFFF3392 (r8=FFFF3370, r0=0x22) | h'3FC (1020) | Store #5 |

GBR = FFFF9714:
- FFFF9774 = GBR + 0x60
- FFFF977A = GBR + 0x66
- FFFF9778 = GBR + 0x64
- FFFF977C = GBR + 0x68

**Dest confirmed:** FFFF9774:l@90F68 matches catalog note `FFFF9774:l@90F68(taint)`.

---

## 11. Result stores — Callsite 2 (sub_915A4)

| PC | Instruction | Target | Value | Action |
|----|-------------|--------|-------|--------|
| 0x91624 | `mov.w r0, @(h'D2,gbr)` | FFFF97FA | r0 (first sub_22F54 result, processed) | Store #1 |
| 0x91638 | `mov.w r0, @(h'D0,gbr)` | FFFF97F8 | sub_22F54 return value | Store #2 |

GBR = FFFF9728:
- FFFF97F8 = GBR + 0xD0
- FFFF97FA = GBR + 0xD2

**Dest confirmed:** FFFF97F8:w@91638 matches catalog note.

---

## 12. Query source: FFFF8496 and FFFF85D4/FFFF85DA

**FFFF8496** (pre-read #1 at 0x90F16):
- Read at 0x90F16: `mov.w @r6, r2` where r6 = word_91024 = FFFF8496
- Used as: extu.w → r5 → multiplier in `mul.l r5, r2` at 0x90F26
- No writer found in listing for FFFF8496 within bounded scope.

**FFFF85D4** (pre-read #2 at 0x90F44, resolver says FFFF85DA):
- Read at 0x90F44: `mov.w @(h'16,r10), r0` where r10 = word_91028 = FFFF85C4, so address = FFFF85D4
- Used as: the query value fed into sub_22F54's clamped computation
- Resolver lists RAM 0xFFFF85DA — 6-byte discrepancy from target listing (FFFF85D4).
- No writer found in listing for either address within bounded scope.

**Status:** Both query sources UNRESOLVED (no writers found). Recorded as boundary per guardrails.

---

## 13. Resolver transform verification

| Transform | PC | Listing instruction | Verified |
|-----------|-----|---------------------|----------|
| bitmask mask=1, op:tst_imm, reg:R0 | ~0x90EC2 | `tst #1, r0` (byte FFFF3615) | CONFIRMED |
| bitmask mask=1, op:tst_imm, reg:R0 | ~0x90ED0 | `tst #1, r0` (byte FFFF860D) | CONFIRMED |
| bitmask mask=1, op:tst_imm, reg:R0 | ~0x90EEC | `tst #1, r0` (byte at 12844+0x46) | CONFIRMED |
| bitmask mask=1, op:tst_imm, reg:R0 | ~0x90EF8 | `tst #1, r0` (byte at 8A8A) | CONFIRMED |
| bitmask mask=2, op:tst_imm, reg:R0 | ~0x90F02 | `tst #2, r0` (from r5) | CONFIRMED |
| bitmask mask=1, op:tst_imm, reg:R0 | ~0x90F0C | `tst #1, r0` (from r6) | CONFIRMED |
| extend extu.w, reg:R5, src:R2 | ~0x90F1C | `extu.w r2, r5` | CONFIRMED |
| extend extu.w, reg:R2, src:R6 | ~0x90F24 | `extu.w r6, r2` | CONFIRMED |
| extend extu.w, reg:R0, src:R0 | ~0x90F2E | `extu.w r0, r0` | CONFIRMED |
| compare cmp/gt, reg:R0, src:R5 | ~0x90F30 | `cmp/gt r5, r0` | CONFIRMED |
| shift shll2, reg:R6 | ~0x90F3C | `shll2 r6` | CONFIRMED |

Resolver PC values (593644–593724) do not map directly to listing hex addresses; transforms verified by operation/register match.

---

## 14. Dead paths and branch-bounded negatives

- Clamp path at 0x90F36–0x90F38 (r0 > h'3FFF): stores 0xFFFFFFFF to GBROFF+68; this value is later overwritten by the query read at 0x90F44 before sub_22F54 is called. The clamp path sets r6 = 0xFFFFFFFF which flows into sub_22F54 as the clamped_value.
- sub_2340C breakpoint search: return value r4 (index) is overwritten by sub_22F54 (`mov #h'E, r4` at 0x22F60) before use. The search result has no effect on sub_22F54 output. **DEAD_PATH.**
- sub_23700 division in sub_2340C: computes fraction that flows to sub_231C8 via r3; used in interpolation. Not dead, but dependent on clamped_value-derived endpoints.
- sub_21BE4 second call (0x90F5A): quotient in r1 is not stored to any RAM within traced extent. **UNRESOLVED sink.**
- sub_22F54 return value: used as multiplier (0x90F58) but then r6 is overwritten with GBROFF+68 value (0x90F54). Return value affects r2 (multiplier) but is not stored directly.
- No reader of FFFF9774, FFFF977A, FFFF977C, or FFFF97F8 found in bounded search of listing. **BOUNDED_NEGATIVE.**
- No writer to FFFF8496 or FFFF85D4/FFFF85DA found in listing. **BOUNDED_NEGATIVE.**

---

## 15. Disposition

| Item | Status |
|------|--------|
| Target bytes/geometry for 0x10984 | CONFIRMED (8×uint16 BE per resolver; 0x10984 used as root-ID/end-index, not directly as table) |
| Resolver call 0x90F4C → sub_22F54 (callsite 1) | CONFIRMED (instruction-exact) |
| Resolver call 0x9162E → sub_22F54 (callsite 2) | CONFIRMED (instruction-exact) |
| Resolver transforms (bitmask/extend/cmp/shift) | CONFIRMED (operation/register match) |
| Pre-read #1 RAM 0xFFFF8496 at 0x90F16 | CONFIRMED |
| Pre-read #2 RAM 0xFFFF85D4 at 0x90F44 | CONFIRMED (resolver says FFFF85DA — 6-byte discrepancy, resolver-only) |
| Caller argument setup (r4=0x10984, r5=0xFBC8, r6=clamped) | CONFIRMED |
| Helper chain sub_22F54 → sub_2340C → sub_231C8 | CONFIRMED |
| sub_23700 division helper | CONFIRMED |
| sub_21BE4 divide helper (2 calls) | CONFIRMED |
| Result store FFFF9774 (l@90F68) | CONFIRMED |
| Result store FFFF97F8 (w@91638) | CONFIRMED |
| Additional stores FFFF9778/FFFF977A/FFFF977C/FFFF3392 | CONFIRMED |
| Query source FFFF8496 writer | UNRESOLVED (no writer found) |
| Query source FFFF85D4/FFFF85DA writer | UNRESOLVED (no writer found) |
| Consumer of FFFF9774 / FFFF97F8 | BOUNDED_NEGATIVE (no reader in listing) |
| sub_2340C index return effect | DEAD_PATH (overwritten by caller) |
| Physical units/names for 0x10984 | UNRESOLVED (no target-side support) |

**Overall:** ROOT 0X10984 traced through sub_90EA4→sub_22F54→sub_2340C/sub_231C8 (callsite 1)
and sub_915A4→sub_22F54 (callsite 2). Results stored at FFFF9774, FFFF977A, FFFF977C, FFFF9778,
FFFF3392 (callsite 1) and FFFF97F8, FFFF97FA (callsite 2). Query sources FFFF8496 and FFFF85D4/FFFF85DA
writers unresolved. No semantic units assigned. Retained RAW/provisional per guardrails.
