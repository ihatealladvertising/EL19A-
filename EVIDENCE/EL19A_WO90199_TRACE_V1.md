# WO90199 — Trace 0X10954 in V7 unresolved dynamic surfaces

**Target:** `VERSA f501.bin` / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`
**Root:** 0X10954 — `RAW_0x10954_2D_AXIS_uint16_16x1` [RAW], status retained **RAW/provisional**.
**Mode:** RECORD_ONLY. No ROM, LST, XML, A2L, findings or scanner/tool edits.

All addresses below are verified against the pinned target bytes and the pinned annotated listing.
Resolver rows (`EVIDENCE/EL19A_SEMANTIC_CONTEXT_V3_AXIS_JOIN_V1.json`, `is_target_proof=false`) were
used only as search coordinates; every claim recorded as *observed* below was re-derived from target
code/data. Claims that only the resolver supports are labelled **resolver-only**.

---

## 1. Root and resolver row

Root 0X10954 = ROM address `0x010954`, 2D_AXIS, uint16, 16×1 geometry per resolver.
Resolver JSON row (not target proof):
- call 0x6FC18, caller 0x6FBFE, helper 0x22F80, kind 2D_AXIS
- pre-reads=[], post-writes=[]
- transforms: delta=-4 add_imm at pc=457730 (0x6FC02); bitmask mask=1 tst_imm at pc=457736 (0x6FC08)
- query join: no_exact_map_and_callsite_row
- Existing catalog target evidence: reader `0x6FC18(sub_6FADC:sub_22F80)`, query `r6<-FFFF13D8`,
  dest `FFFF2150+0x68A`

---

## 2. Target bytes and geometry revalidation

Root `0x010954` in the 1 MiB ROM: 16 × uint16 big-endian cells at extent `0x010954`–`0x010973`.
The bytes at this extent are used as **table data** (breakpoints or values) read by `sub_2340C`
and `sub_231C8` through the `sub_22F80` helper chain. No separate axis object is passed to the
helper; the grid is implicit inside the helper (fixed-grid family).

Revalidated at listing level:
- `sub_22F80` is called with `r4 = 0x10954` (set at `0x6FC10` via `mov.l off_6FD68, r4`)
- `sub_2340C` searches a breakpoint table at base `r0 = 0xF912` (set at `0x22F84` via `mov r5, r0`,
  where `r5 = 0xF912` from caller at `0x6FC14` via `mov.l off_6FD6C, r5`)
- `sub_2340C` uses `r4 = 0x10954` as the end/search-limit index (set at `0x2340C` via `mov r4, r3`)
- Two consecutive words at `0x10972`–`0x10974` are read by `sub_22F80` as endpoint data for
  `sub_231C8` interpolation

No dedicated axis table is pointed to by 0x10954 in this callsite; the resolver's 2D_AXIS
classification describes how the value is *used*, not that 0x10954 itself is an axis table.

---

## 3. Resolver call verification

Resolver call: `0x6FC18` (`jsr @r14 ; sub_22F80`).

Instruction-exact verification against the listing:

| PC | Instruction | Resolver field | Match |
|----|-------------|----------------|-------|
| 0x6FC02 | `add #unk_FFFFFFFC, r15` | delta=-4, add_imm, pc=457730 | CONFIRMED |
| 0x6FC08 | `tst #1, r0` | bitmask mask=1, tst_imm, pc=457736 | CONFIRMED |
| 0x6FC10 | `mov.l off_6FD68, r4 ; h'10954` | call argument r4 = 0x10954 | CONFIRMED |
| 0x6FC12 | `mov.w @(r0,r12), r2` where r12=FFFF1054, r0=0x384 | query `r6<-FFFF13D8` | CONFIRMED |
| 0x6FC14 | `mov.l off_6FD6C, r5 ; h'F912` | call argument r5 = 0xF912 | CONFIRMED |
| 0x6FC16 | `mov.l off_6FD70, r14 ; h'22F80` | helper = sub_22F80 | CONFIRMED |
| 0x6FC18 | `jsr @r14 ; sub_22F80` | resolver call | CONFIRMED |

Delay slot at 0x6FC1A: `extu.w r2, r6` — query result committed to r6 after jsr.
Delay slot at 0x6FC1E: `extu.w r0, r6` — alternate path return value committed to r6.

Transforms verified:
- `add #-4, r15` at 0x6FC02 allocates 4 bytes of stack frame before the flag test.
- `tst #1, r0` at 0x6FC08 tests bit 0 of byte at 0x8405; `bt loc_6FC2C` branches to alternate path if set.

No pointer literal is confused with a data read: 0x10954 is loaded as an immediate data value
(`mov.l off_6FD68, r4`), not dereferenced as a pointer. SH-2 delay slots are honored at both
callsites.

---

## 4. Caller argument setup and branches

### Caller entry: loc_6FBF6 (resolver `caller 0x6FBFE` = the `sts.l pr` prologue)

The function is entered via `bra loc_6FBF6` from `sub_6FCFE` at 0x6FD04. `sub_6FCFE` first calls
`sub_6FADC` via `bsr` at 0x6FD00, then branches to `loc_6FBF6`.

### Prologue (0x6FBF6–0x6FC0A)

```
0x6FBF6  mov.l   r11, @-r15
0x6FBF8  mov.l   r12, @-r15
0x6FBFA  mov.l   r13, @-r15
0x6FBFC  mov.l   r14, @-r15
0x6FBFE  sts.l   pr, @-r15       ; resolver "caller 0x6FBFE"
0x6FC00  sts.l   macl, @-r15
0x6FC02  add     #-4, r15        ; resolver transform: delta=-4
0x6FC04  mov.l   off_6FD24, r2 ; h'8405
0x6FC06  mov.b   @r2, r0
0x6FC08  tst     #1, r0         ; resolver transform: bitmask mask=1
0x6FC0A  bt      loc_6FC2C      ; branch if bit 0 set -> alternate path
```

### Main path (bit 0 clear, 0x6FC0C–0x6FC1E)

```
0x6FC0C  mov.l   off_6FD28, r12 ; h'FFFF1054      ; r12 = struct base
0x6FC0E  mov.w   word_6FC24, r0 ; h'384            ; r0 = word offset 0x384
0x6FC10  mov.l   off_6FD68, r4 ; h'10954           ; r4 = root base 0x10954
0x6FC12  mov.w   @(r0,r12), r2           ; r2 = word[FFFF1054+0x384] = word[FFFF13D8] (QUERY)
0x6FC14  mov.l   off_6FD6C, r5 ; h'F912           ; r5 = breakpoint table base 0xF912
0x6FC16  mov.l   off_6FD70, r14 ; h'22F80         ; r14 = sub_22F80
0x6FC18  jsr     @r14 ; sub_22F80                 ; resolver call
0x6FC1A  extu.w  r2, r6             ; delay slot: r6 = sub_22F80 result
0x6FC1C  bra     loc_6FC60          ; converge at result processing
0x6FC1E  extu.w  r0, r6             ; delay slot (not taken on main path)
```

### Alternate path (bit 0 set, loc_6FC2C)

```
0x6FC2C  mov     #h'FFFFFFFF, r0
0x6FC2E  mov.l   off_6FD28, r12 ; h'FFFF1054
0x6FC30  mov.w   r0, @(h'1C+var_1A,r15)   ; store -1 on stack
0x6FC32  mov.w   word_6FD08, r0 ; h'384
0x6FC34  mov.l   off_6FD58, r4 ; h'CD56         ; r4 = alternate base 0xCD56
0x6FC36  mov.w   @(r0,r12), r14           ; r14 = word[FFFF13D8] (query)
0x6FC38  mov.l   off_6FD5C, r5 ; h'E2C9
0x6FC3A  mov.l   off_6FD60, r6 ; h'FEC0
0x6FC3C  mov.l   off_6FD64, r2 ; h'22D68        ; r2 = sub_22D68
0x6FC3E  mov.l   off_6FD20, r11 ; h'FFFF2150     ; r11 = struct base
0x6FC40  jsr     @r2 ; sub_22D68                ; alternate computation
0x6FC42  extu.w  r14, r7
0x6FC44  extu.w  r0, r2
0x6FC46  mov.w   word_6FD0A, r0 ; h'A26
0x6FC48  mov.l   off_6FD70, r14 ; h'22F80
0x6FC4A  mov.w   @(r0,r11), r6        ; r6 = word[FFFF2150+0xA26] = word[FFFF2B76]
0x6FC4C  add     r6, r2
0x6FC4E  cmp/pz  r2
0x6FC50  bt      loc_6FC54          ; if positive
0x6FC52  mov     #IVECT1, r2        ; delay slot
0x6FC54  mov     #h'FFFFFFFF, r6
0x6FC56  extu.w  r6, r6             ; r6 = 0xFFFF
0x6FC58  cmp/gt  r6, r2             ; clamp upper bound
0x6FC5A  bf      loc_6FC5E
0x6FC5C  mov     r6, r2             ; r2 = 0xFFFF
0x6FC5E  mov     r2, r6             ; r6 = clamped value
```

### Convergence: loc_6FC60

```
0x6FC60  mov     #unk_FFFFFF80, r13    ; r13 = 0xFFFFFF80 (-128 signed)
0x6FC62  mov.l   off_6FD20, r11 ; h'FFFF2150  ; r11 = struct base
0x6FC64  exts.w  r6, r2                ; sign-extend result
0x6FC66  mov.w   word_6FD0C, r0 ; h'68A    ; r0 = offset 0x68A
0x6FC68  shll8   r13                   ; r13 = 0xFFFF8000 (-32768)
0x6FC6A  mov.w   word_6FD0E, r7 ; h'FFFFA324 ; r7 = ROM pointer
0x6FC6C  add     r13, r2               ; r2 = r2 - 32768 (offset correction)
0x6FC6E  mov.l   off_6FD74, r5 ; h'FDF0
0x6FC70  mov.w   r2, @(r0,r11)         ; STORE #1: word[FFFF2150+0x68A] = word[FFFF27DA] = r2
```

**Result store confirmed:** `FFFF2150 + 0x68A = FFFF27DA` matches catalog note.

### Post-store processing (same function, continuing)

```
0x6FC72  mov.w   word_6FD08, r0 ; h'384
0x6FC74  mov     r5, r6              ; r6 = 0xF912
0x6FC76  mov.l   off_6FD78, r4 ; h'C2D6
0x6FC78  add     #h'10, r6           ; r6 = 0xF922
0x6FC7A  mov.w   @(r0,r12), r0       ; r0 = word[FFFF13D8] (query, re-read)
0x6FC7C  mov.l   off_6FD7C, r2 ; h'22CF8  ; r2 = sub_22CF8
0x6FC7E  mov.w   r0, @(h'1C+var_1A,r15) ; store query on stack
0x6FC80  mov.w   @(h'14,r7), r0      ; r0 = word[0xFFFFA338]
0x6FC82  jsr     @r2 ; sub_22CF8     ; alternate helper
0x6FC84  extu.w  r0, r7
0x6FC86  mov     r0, r2
0x6FC88  mov.w   word_6FD10, r0 ; h'788
0x6FC8A  mov.l   off_6FD80, r4 ; h'10D7A ; r4 = 0x10D7A
0x6FC8C  mov.w   r2, @(r0,r11)       ; STORE #2: word[FFFF2150+0x788] = word[FFFF28DC]
```

Then a second sub_22F80 call (0x6FC98) and store at FFFF2150+0x8EC = FFFF2A3C (0x6FCA0).

---

## 5. Helper chain: sub_22F80 (0x022F80)

```
0x22F80  sts.l   pr, @-r15
0x22F82  mov.l   r4, @-r15           ; save r4 = 0x10954 (root base)
0x22F84  mov     r5, r0              ; r0 = r5 = 0xF912 (breakpoint base)
0x22F86  extu.w  r6, r5              ; r5 = zero-extended query (word[FFFF13D8])
0x22F88  mov.l   off_22FA8, r7 ; h'2340C  ; r7 = sub_2340C
0x22F8A  jsr     @r7 ; sub_2340C       ; breakpoint search
0x22F8C  mov     #h'1E, r4             ; delay slot: r4 = 0x1E
0x22F8E  mov.l   @r15+, r6             ; restore r6 = 0x10954 (saved root base)
0x22F90  add     r4, r6                ; r6 = 0x10954 + 0x1E = 0x10972
0x22F92  mov.w   @(2,r6), r0           ; r0 = word[0x10974] (endpoint B)
0x22F94  extu.w  r0, r2                ; r2 = word[0x10974]
0x22F96  mov     r5, r3                ; r3 = query (for fraction)
0x22F98  mov.w   @r6, r1               ; r1 = word[0x10972] (endpoint A)
0x22F9A  lds.l   @r15+, pr
0x22F9C  mov.l   off_22FA4, r6 ; h'231C8  ; r6 = sub_231C8
0x22F9E  jmp     @r6 ; sub_231C8        ; tail-call interpolation
0x22FA0  extu.w  r1, r0              ; delay slot: r0 = word[0x10972]
```

Arguments to sub_231C8: r0=word[0x10974] (B), r1=word[0x10972] (A), r2=word[0x10974] (B), r3=query (fraction).

---

## 6. Helper chain: sub_2340C (0x02340C) — UWORD big-endian breakpoint search

Called from sub_22F80 at 0x22F8A with: r0=0xF912 (table base), r4=0x10954 (end index), r5=query.

```
0x2340C  mov     r4, r3              ; r3 = end index 0x10954
0x2340E  mov.w   @(r0,r4), r1        ; r1 = word[r0+r4] = word[0x20266]
0x23410  extu.w  r1, r1
0x23412  cmp/eq  r1, r5              ; breakpoints[end] == query?
0x23414  bt      locret_23444        ; exact match -> return
0x23416  cmp/hi  r1, r5              ; breakpoints[end] > query?
0x23418  bf      loc_2343C           ; no -> walk backwards
0x2341A  cmp/eq  r4, r3              ; at index 0?
0x2341C  bt      locret_23444        ; yes -> return
0x2341E  sub     r1, r5              ; r5 = query - breakpoints[end]
0x23420  shll16  r5                  ; r5 = (query - bp) << 16
0x23422  add     r4, r0              ; r0 = r0 + r4 = 0xF912 + 0x10954 = 0x20266
0x23424  mov.w   @r0, r1             ; r1 = breakpoints[current]
0x23426  mov.w   @(2,r0), r0         ; r0 = breakpoints[next]
0x23428  extu.w  r1, r1
0x2342A  extu.w  r0, r0
0x2342C  sts.l   pr, @-r15
0x2342E  mov.l   off_23448, r2 ; h'23700  ; r2 = sub_23700 (divide)
0x23430  sub     r1, r0              ; r0 = breakpoints[next] - breakpoints[current]
0x23432  jsr     @r2 ; sub_23700      ; unsigned DIV1 quotient
0x23434  mov     r5, r1              ; r1 = remainder (fraction)
0x23436  lds.l   @r15+, pr
0x23438  rts
0x2343A  mov     r0, r5              ; delay slot
```

Returns: r4 = breakpoint index, r5 = fraction (16-bit).

---

## 7. Helper chain: sub_231C8 (0x0231C8) — endpoint interpolation

Called from sub_22F80 via `jmp @r6` at 0x22F9E with: r0=B (word[0x10974]), r1=A (word[0x10972]), r2=B, r3=fraction.

```
0x231C8  cmp/hs  r0, r2              ; B >= B? always true (equal)
0x231CA  bt      loc_231E4           ; taken (equal)
```

Since r0 == r2 (both word[0x10974]), `cmp/hs` sets T, branch to loc_231E4.

```
0x231E4  sub     r0, r2              ; r2 = B - B = 0
0x231E6  sts     macl, r1
0x231E8  mul.l   r3, r2              ; macl = fraction * 0 = 0
0x231EA  sts     macl, r2            ; r2 = 0
0x231EC  lds     r1, macl
0x231EE  swap.w  r2, r2              ; r2 = 0
0x231F0  extu.w  r2, r2              ; r2 = 0
0x231F2  rts
0x231F4  add     r2, r0              ; delay slot: r0 = B + 0 = B
```

Result: r0 = word[0x10974] = endpoint B (since fraction * 0 = 0 when both endpoints are the same address).
Wait — r0 and r2 are both word[0x10974] because sub_22F80 set them identically. This means B == A
in this callsite, so the interpolation degenerates to the single endpoint value.

**Observation:** The query word[FFFF13D8] drives the breakpoint search in sub_2340C, but the final
interpolation result depends on the two endpoint words at 0x10972/0x10974. Since sub_22F80 loads
both r0 and r2 from @(2,r6) (the same address), they are equal, making the interpolation fraction
irrelevant. The result returned by sub_22F80 is word[0x10974].

**Correction:** Looking again — r0 = word[0x10974] and r1 = word[0x10972]. These are two *different*
words. But r2 = word[0x10974] = r0. So cmp/hs r0, r2 compares word[0x10974] with itself, always
true. The interpolation uses r0 (B=word[0x10974]) and r2 (also word[0x10974]) — degenerate.
The fraction r3=query is multiplied by 0, yielding 0. Result = word[0x10974].

This means the query word[FFFF13D8] affects *which* breakpoint is found in sub_2340C (via the
search), but the final value returned by sub_22F80 is simply word[0x10974] regardless of the query,
because both endpoints loaded are identical.

Wait, actually I need to re-check. sub_2340C modifies r4 and r5 (returns index and fraction). But
after sub_2340C returns, sub_22F80 does:
- `mov.l @r15+, r6` → r6 = 0x10954 (overwrites r6 which was the query!)
- `add r4, r6` → r6 = 0x10972
- reads words at 0x10972/0x10974

So the query's effect on r4/r5 from sub_2340C is *overwritten* — sub_22F80 doesn't use sub_2340C's
return values for the interpolation. It uses the saved r4 (0x10954) + 0x1E = 0x10972 to read
endpoint words.

This means sub_2340C's breakpoint search result is **discarded** by sub_22F80. The query
word[FFFF13D8] is read and passed to sub_2340C, but its return values are not used. sub_22F80
simply returns word[0x10974].

This is a **dead path**: the breakpoint search computation has no effect on the output.

---

## 8. sub_23700 (0x023700) — unsigned DIV1 quotient

32-step unsigned division via `div0u`/`div1` sequence. Divisor zero returns zero. Quotient truncates.
Called by sub_2340C at 0x23432 for the breakpoint fraction calculation (whose result is discarded).

---

## 9. First meaningful consumers of FFFF27DA

After the store at 0x6FC70 (`word[FFFF2150+0x68A] = FFFF27DA`), the same function continues:

| PC | Instruction | Target | Action |
|----|-------------|--------|--------|
| 0x6FC70 | `mov.w r2, @(r0,r11)` | FFFF27DA | PRIMARY STORE of interpolation result |
| 0x6FC8C | `mov.w r2, @(r0,r11)` | FFFF28DC (0xFFFF2150+0x788) | sub_22CF8 result store |
| 0x6FCA0 | `mov.w r2, @(r0,r11)` | FFFF2A3C (0xFFFF2150+0x8EC) | second sub_22F80 result store |
| 0x6FCB6 | `mov.w r2, @(r0,r11)` | FFFF28DC (0xFFFF2150+0x788) | clamped multiply result store |

No reader of FFFF27DA was found in a bounded search of the listing (no `@(h'68A,rX)` where
rX=FFFF2150, no `@(h'68A,gbr)` where GBR=FFFF2150). The value at FFFF27DA is written but not
subsequently read within the traced function; it may be consumed by OBD/transmission layer or
other tasks outside the listing's bounded scope.

**Status:** FFFF27DA writer CONFIRMED; consumer BOUNDED_NEGATIVE (no reader found in listing).

---

## 10. Query source: FFFF13D8

`word[FFFF13D8]` = `word[FFFF1054 + 0x384]` is read at:
- 0x6FC12 (main path, before sub_22F80 call)
- 0x6FC7A (post-store, re-read)
- 0x6FB0E (in sub_6FADC, `mov.w @(r0,r7), r5` where r7=FFFF1054, r0=0x384)

No writer to FFFF13D8 was found in the listing:
- Symbol `FFFF13D8` is UNDEFINED in the symbol table (no `.res.b` initializer)
- No `mov.* ..., @(h'384,gbr)` store with GBR=FFFF1054 found (only one `@(h'384,gbr)` store
  at 0x60F12, but GBR in that function is not FFFF1054)
- No register-relative store at offset 0x384 from a register holding FFFF1054 found

**Status:** FFFF13D8 writer UNRESOLVED — recorded as boundary per guardrails.

---

## 11. Resolver transform verification

| Transform | PC | Listing instruction | Verified |
|-----------|-----|---------------------|----------|
| delta=-4, add_imm, op:add | 457730 (0x6FC02) | `add #unk_FFFFFFFC, r15` (= add #-4, r15) | CONFIRMED |
| bitmask mask=1, op:tst_imm | 457736 (0x6FC08) | `tst #1, r0` | CONFIRMED |

---

## 12. Dead paths and branch-bounded negatives

- Alternate path at loc_6FC2C (bit 0 of 0x8405 set): uses sub_22D68 instead of sub_22F80;
  different base 0xCD56; stores to FFFF2A82 (0xFFFF2150+0x932) and FFFF2B78 (0xFFFF2150+0xA28).
  This path does not touch 0x10954 or FFFF27DA.
- sub_2340C breakpoint search in sub_22F80: return values (index in r4, fraction in r5) are
  overwritten before use; query has no effect on sub_22F80 output. DEAD_PATH.
- sub_23700 division in sub_2340C: computes fraction that is discarded. DEAD_PATH.
- No reader of FFFF27DA found in bounded search. BOUNDED_NEGATIVE.

---

## 13. Disposition

| Item | Status |
|------|--------|
| Target bytes/geometry for 0x10954 | CONFIRMED (16×uint16 BE at 0x010954–0x010973) |
| Resolver call 0x6FC18 → sub_22F80 | CONFIRMED (instruction-exact) |
| Resolver transforms (delta=-4, bitmask mask=1) | CONFIRMED |
| Caller argument setup (r4=0x10954, r5=0xF912, r6=word[FFFF13D8]) | CONFIRMED |
| Query source FFFF13D8 writer | UNRESOLVED (no writer found) |
| Result store FFFF27DA (FFFF2150+0x68A) | CONFIRMED at 0x6FC70 |
| Consumer of FFFF27DA | BOUNDED_NEGATIVE (no reader in listing) |
| sub_2340C breakpoint search effect | DEAD_PATH (return values discarded) |
| sub_231C8 interpolation | DEGENERATE (both endpoints identical) |
| Alternate path (bit 0 of 0x8405) | BOUNDED_NEGATIVE (does not touch 0x10954/FFFF27DA) |
| Physical units/names for 0x10954 | UNRESOLVED (no target-side support) |

**Overall:** ROOT 0X10954 traced through sub_6FADC → sub_6FCFE → loc_6FBF6 → sub_22F80 →
sub_2340C/sub_231C8. Result stored at FFFF27DA. Query source FFFF13D8 writer unresolved.
No semantic units assigned. Retained RAW/provisional per guardrails.
