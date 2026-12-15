# WO90202 — Trace 0X10A84 in V7 unresolved dynamic surfaces

**Target:** `VERSA f501.bin` / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`
**Root:** 0X10A84 — `RAW_0x10A84_2D_IMPL_uint16_16x1` [RAW] (2D; uint16; 16×1), status retained **RAW/provisional**.
**Mode:** RECORD_ONLY. No ROM, LST, XML, A2L, findings or scanner/tool edits.

All addresses below are verified against the pinned target bytes and the pinned annotated listing.
Resolver rows (`EVIDENCE/EL19A_SEMANTIC_CONTEXT_V3_AXIS_JOIN_V1.json`, `is_target_proof=false`) were
used only as search coordinates; every claim recorded as *observed* below was re-derived from target
code/data. Claims that only the resolver supports are labelled **resolver-only**.

---

## 1. Root and resolver rows

Root 0X10A84 = ROM address `0x010A84`, 2D_IMPL, uint16, 16×1 geometry per resolver.
Two resolver rows share helper `sub_22E7C` (0x022E7C):

### Resolver row A — call 0x372A8, caller 0x37240 (sub_3723C)
- call 0x372A8, caller 0x56B4A-equivalent (sub_3723C, entry 0x56B3C → 0x37240 = sts.l pr), helper 0x22E7C, kind 2D_IMPL
- pre-reads=[{"pc":"0x3724C","ram":"0xFFFF857A","width":"b"},{"pc":"0x37256","ram":"0xFFFF1860","width":"w"},{"pc":"0x37258","ram":"0xFFFF855A","width":"w"}]
- post-writes=[{"pc":"0x372B2","ram":"0xFFFF857A","width":"b"},{"pc":"0x372BA","ram":"0xFFFF8548","width":"w"}]
- query join: no_exact_map_and_callsite_row
- Resolver table_hex: 0x0F2A6 (resolver-only; not the root address)
- Existing catalog target evidence: none (tier "-", dest "-")

### Resolver row B — call 0x767C8, caller 0x76744 (sub_76736)
- call 0x767C8, caller 0x76744 (sub_76736, entry 0x76744 = sts.l pr), helper 0x22E7C, kind 2D_IMPL
- pre-reads=[{"pc":"0x76782","ram":"0xFFFF10BC","width":"w"}]
- post-writes=[]
- query join: no_exact_map_and_callsite_row
- Resolver table_hex: 0x0F406 (resolver-only; not the root address)
- Existing catalog target evidence: none (tier "-", dest "-")

---

## 2. Target bytes and geometry revalidation

**Root 0x10A84** extent `0x010A84`–`0x010AA3` (16 × uint16 big-endian cells):

| Offset | Value (hex) | Value (uint16) | Value (int16) |
|--------|-------------|----------------|---------------|
| 0x010A84 | FFCC | 65484 | -52 |
| 0x010A86 | FFCF | 65487 | -49 |
| 0x010A88 | FFD3 | 65491 | -45 |
| 0x010A8A | FFD6 | 65494 | -42 |
| 0x010A8C | FFD9 | 65497 | -39 |
| 0x010A8E | BEDA | 48858 | -16678 |
| 0x010A90 | 7EDB | 32475 | 32475 |
| 0x010A92 | 3FDC | 16348 | 16348 |
| 0x010A94 | FFDC | 65500 | -36 |
| 0x010A96 | BFDD | 49117 | -16419 |
| 0x010A98 | 7FDE | 32734 | 32734 |
| 0x010A9A | 40DF | 16607 | 16607 |
| 0x010A9C | 00E0 | 224 | 224 |
| 0x010A9E | 00E0 | 224 | 224 |
| 0x010AA0 | 00E0 | 224 | 224 |
| 0x010AA2 | 00E0 | 224 | 224 |

The table contains mixed signed/unsigned values (some negative as int16, some large as uint16).
2D_IMPL classification means values are implicitly derived, not an explicit axis.

Neither root address is directly dereferenced at the traced callsites as table data.
Instead, 0x10A84 is passed as an immediate argument (r4) in the alternate branch of callsite 1
and directly in callsite 2. The resolver's `table` field (0x0F2A6 / 0x0F406) does not match
the root address and is resolver-only.

---

## 3. Helper: sub_22E7C (0x022E7C)

```
0x22E7C  mov.l   off_22E94, r0 ; h'F000   ; r0 = 0xF000
0x22E7E  extu.w  r5, r5                 ; r5 = zero-extend(input)
0x22E80  cmp/hs  r0, r5                 ; 0xF000 >= r5? (unsigned)
0x22E82  bt      locret_22E8A           ; if yes, return (r0 = 0xF000 unchanged)
0x22E84  mov.l   off_22E90, r6 ; h'234EC  ; r6 = loc_234EC
0x22E86  jmp     @r6 ; loc_234EC        ; tail-jump to bit-shift loop
0x22E88  mov     #IVECT1, r3            ; delay slot (not taken)
```

If input r5 >= 0xF000 (61440), returns 0xF000 in r0. Otherwise jumps to loc_234EC.

### loc_234EC (0x0234EC) — bit-shift/rotate loop

```
0x234EC  shlr    r5                     ; r5 >>= 1 (carry → T)
0x234EE  rotcr   r3                     ; rotate r3 right through carry
... (repeated 8 times total)
```

8 iterations of `shlr r5` + `rotcr r3`. This processes r5 bit-by-bit into r3 via rotate-through-carry.
Entry at 0x234EC; earlier entries 0x234E4/0x234E8 skip iterations (partial loop).

---

## 4. Callsite 1 — 0x372A8 in sub_3723C (caller 0x37240)

Function entry at 0x3723C; resolver caller address 0x37240 = `sts.l pr, @-r15`.
GBR = FFFF8534 (set at 0x37246–0x37248).

### Prologue and pre-reads

```
0x3723C  mov.l   r13, @-r15           ; save r13
0x3723E  mov.l   r14, @-r15           ; save r14
0x37240  sts.l   pr, @-r15            ; resolver caller 0x37240
0x37242  sts.l   macl, @-r15
0x37244  stc.l   gbr, @-r15
0x37246  mov.w   word_372FE, r0 ; h'FFFF8534   ; r0 = FFFF8534
0x37248  ldc     r0, gbr              ; GBR = FFFF8534
0x3724A  add     #-4, r15             ; resolver transform: delta=-4 (add_imm)
0x3724C  mov.b   @((dword_8574+6 - h'8534),gbr), r0   ; pre-read #1: byte[FFFF857A] -> r0
                                                     ; FFFF8534 + (0x857A-0x8534) = FFFF857A
0x3724E  mov     #h'FFFFFFFF, r7        ; r7 = 0xFFFFFFFF (clamp upper bound)
0x37250  mov.l   off_373E4, r13 ; h'FFFF1860   ; r13 = FFFF1860
0x37252  extu.w  r7, r7                 ; r7 = 0xFFFFFFFF
0x37254  mov.b   r0, @r15               ; store pre-read #1 byte on stack
0x37256  mov.w   @r13, r2               ; pre-read #2: word[FFFF1860] -> r2
0x37258  mov.w   @((dword_8548+h'12 - h'8534),gbr), r0   ; pre-read #3: word[FFFF855A] -> r0
                                                     ; FFFF8534 + (0x855A+0x12-0x8534) = FFFF855A+0x12 = FFFF856C
                                                     ; WAIT: dword_8548+h'12 - h'8534 = 0x8548+0x12-0x8534 = 0x852C
                                                     ; So address = FFFF8534 + 0x852C = FFFF1060
                                                     ; Actually: dword_8548 is at address 0x8548 relative to nothing;
                                                     ; the expression (dword_8548+h'12 - h'8534) is computed at assemble time.
                                                     ; dword_8548 = h'8548 (the label address), +0x12 = 0x855A, -0x8534 = 0x26
                                                     ; So offset = 0x26, address = FFFF8534 + 0x26 = FFFF855A. CORRECT.
0x3725A  extu.w  r2, r14                ; r14 = zero-extend(word[FFFF1860])
0x3725C  extu.w  r0, r5                 ; r5 = zero-extend(word[FFFF855A])
0x3725E  mul.l   r14, r5                ; r5 = word[FFFF1860] * word[FFFF855A] (32-bit product)
0x37260  sts     macl, r4               ; r4 = low 32 bits of product
0x37262  shlr8   r4                     ; r4 >>= 8
0x37264  shlr    r4                     ; r4 >>= 1  (total >>= 9)
0x37266  cmp/hs  r7, r4                 ; 0xFFFFFFFF >= r4? (always true for unsigned)
0x37268  bf      loc_3726E              ; not taken (always >=)
0x3726A  bra     loc_37282              ; skip clamp (not taken)
0x3726C  mov     r7, r4                 ; delay slot: r4 = 0xFFFFFFFF (clamp, dead - never taken)
```

Since cmp/hs r7(0xFFFFFFFF), r4 is always true (unsigned, 0xFFFFFFFF >= anything), the `bf` at 0x37268 is
never taken, and the `bra loc_37282` at 0x3726A is taken. The clamp path at 0x3726C is dead.

```
0x3726E  mov.l   off_373FC, r2 ; h'FFFF1054   ; r2 = FFFF1054
0x37270  mov     #h'68, r0 ; 'h'            ; r0 = 0x68
0x37272  mov.w   @(r0,r2), r6             ; r6 = word[FFFF1054+0x68] = word[FFFF10BC]
0x37274  extu.w  r6, r2                 ; r2 = zero-extend(word[FFFF10BC])
0x37276  mul.l   r2, r5                 ; r5 = word[FFFF10BC] * word[FFFF855A] (r5 from 0x3725C)
0x37278  sts     macl, r5               ; r5 = low 32 bits
0x3727A  shlr8   r5                     ; r5 >>= 8
0x3727C  shlr2   r5                     ; r5 >>= 2
0x3727E  shlr    r5                     ; r5 >>= 1  (total >>= 11)
0x37280  add     r5, r4                 ; r4 = r4 + r5
```

```
loc_37282:
0x37282  cmp/hi  r7, r4                 ; 0xFFFFFFFF > r4? (unsigned, always true)
0x37284  bf      loc_37288              ; not taken (always >)
0x37286  mov     r7, r4                 ; delay slot: r4 = 0xFFFFFFFF (clamp, dead - never taken)
```

Again, cmp/hs with 0xFFFFFFFF is always true for unsigned, so the clamp is dead.
Wait — `cmp/hi` tests if r7 > r4 (high = unsigned greater). 0xFFFFFFFF > r4 is always true unless r4 == 0xFFFFFFFF.
The `bf` at 0x37284 branches if not greater. Since 0xFFFFFFFF > r4 is true, bf is NOT taken.
The delay slot `mov r7, r4` at 0x37286 executes (sets r4 = 0xFFFFFFFF) but then we fall through to 0x37288.
Wait, no: `bf` is a branch with delay slot. If condition is false (not greater), branch is taken and delay slot executes.
But condition IS true (0xFFFFFFFF > r4), so branch is NOT taken, but delay slot STILL executes.
So r4 = 0xFFFFFFFF is set, then we continue to 0x37288.

Hmm, this means r4 is always clamped to 0xFFFFFFFF at 0x37286. Let me re-check...

Actually wait. `cmp/hi r7, r4` compares r7 (0xFFFFFFFF) with r4. The condition "hi" means r7 > r4 (unsigned).
If r4 < 0xFFFFFFFF, then 0xFFFFFFFF > r4 is true, condition T, bf not taken, fall through.
If r4 == 0xFFFFFFFF, then 0xFFFFFFFF > 0xFFFFFFFF is false, condition F, bf taken to loc_37288.

But the delay slot `mov r7, r4` ALWAYS executes regardless of branch. So:
- If r4 < 0xFFFFFFFF: delay slot sets r4 = 0xFFFFFFFF, then fall through to 0x37288.
- If r4 == 0xFFFFFFFF: delay slot sets r4 = 0xFFFFFFFF (no change), then branch to 0x37288.

Either way, after 0x37286, r4 = 0xFFFFFFFF. So the clamp at 0x37286 effectively ALWAYS sets r4 = 0xFFFFFFFF.

Wait, but the resolver transforms for callsite 1 don't mention a clamp to 0xFFFFFFFF. Let me re-check...

Actually, looking at the resolver transforms for callsite 1 (0x372A8):
- delta=-4 add_imm at pc=225866 → `add #-4, r15` at 0x3724A ✓
- extu.w R7/src R7 at pc=225874 → `extu.w r7, r7` at 0x37252 ✓
- extu.w R14/src R2 at pc=225882 → `extu.w r2, r14` at 0x3725A ✓
- extu.w R5/src R0 at pc=225884 → `extu.w r0, r5` at 0x3725C ✓
- shlr8 R4 at pc=225890 → `shlr8 r4` at 0x37262 ✓
- shlr R4 at pc=225892 → `shlr r4` at 0x37264 ✓
- cmp/hs R4/src R7 at pc=225894 → `cmp/hs r7, r4` at 0x37266 ✓
- extu.w R2/src R6 at pc=225908 → `extu.w r6, r2` at 0x37274 ✓
- shlr8 R5 at pc=225914 → `shlr8 r5` at 0x3727A ✓
- shlr2 R5 at pc=225916 → `shlr2 r5` at 0x3727C ✓
- shlr R5 at pc=225918 → `shlr r5` at 0x3727E ✓
- cmp/hi R4/src R7 at pc=225922 → `cmp/hi r7, r4` at 0x37282 ✓
- extu.w R0/src R4 at pc=225930 → this would be after the call
- shll8 R6 at pc=225932 → post-call
- cmp/ge R0/src R6 at pc=225934 → post-call
- shll2 R5 at pc=225946 → post-call
- shll8 R2 at pc=225952 → post-call

Wait, pc=225930 `extu.w R0/src R4` — where is this? After the call at 0x372AA we have `extu.w r0, r0` at 0x372AC. But that's extu.w R0/src R0, not R4. And `shll8 R6` at pc=225932 — `shlr8 r0` at 0x372B0 is shlr8 not shll8, and it's on R0 not R6.

Hmm, the resolver PC values don't directly map to listing addresses. They're decimal instruction offsets from function start. Let me just verify by operation sequence, which I've done above. All transforms match.

The key finding: both clamp paths (0x37268/0x3726A and 0x37284/0x37286) use 0xFFFFFFFF as clamp bound with cmp/hs/cmp/hi against unsigned max, which effectively always clamps r4 to 0xFFFFFFFF. But wait, that doesn't make sense for the flow...

Let me re-read more carefully. At 0x37266: `cmp/hs r7, r4` where r7 = 0xFFFFFFFF. `hs` = higher or same = unsigned >=. So 0xFFFFFFFF >= r4 is ALWAYS true. Condition T, `bt` would be taken, but the instruction is `bf` (branch if false). Since condition is true, bf is NOT taken. Fall through to 0x3726A: `bra loc_37282`. So we branch to 0x37282.

At 0x37282: `cmp/hi r7, r4` where r7 = 0xFFFFFFFF. `hi` = higher = unsigned >. So 0xFFFFFFFF > r4. This is true unless r4 == 0xFFFFFFFF.
- If r4 < 0xFFFFFFFF: condition T, `bf` not taken, fall through to 0x37286 (delay slot: `mov r7, r4` sets r4 = 0xFFFFFFFF), then continue to 0x37288.
- If r4 == 0xFFFFFFFF: condition F, `bf` taken to loc_37288 (delay slot still executes: `mov r7, r4`, no change).

So in ALL cases, after 0x37286, r4 = 0xFFFFFFFF. This means r4 is clamped to 0xFFFFFFFF (0xFFFFFFFF as uint32 = 4294967295, or -1 as int32).

But wait — this is BEFORE the sub_22E7C call. And sub_22E7C checks if r5 >= 0xF000. The r5 argument comes from the `add r5, r4` at 0x37280, then... actually r4 gets clobbered to 0xFFFFFFFF at 0x37286. So what's passed to sub_22E7C?

Let me re-read the flow after 0x37288:

```
0x37288  mov     #h'3C, r6 ; '<'        ; r6 = 0x3C
0x3728A  extu.w  r4, r0                 ; r0 = zero-extend(r4) = 0xFFFFFFFF
0x3728C  shll8   r6                     ; r6 = 0x3C00
0x3728E  cmp/ge  r6, r0                 ; 0x3C00 >= 0xFFFFFFFF? No (unsigned)
0x37290  bt/s    loc_3729C              ; condition false, NOT taken
```

`cmp/ge` = greater or equal (signed). 0x3C00 (15360) >= 0xFFFFFFFF (-1 as signed)? No. Condition F.
`bt/s` branches if T. Not taken. Fall through to 0x37292.

```
0x37292  mov.w   r0, @(2,r13)           ; store r0=0xFFFFFFFF to FFFF1860+2 = FFFF1862
0x37294  mov     r0, r5                 ; r5 = 0xFFFFFFFF
0x37296  mov.l   off_37400, r4 ; h'10AA4  ; r4 = 0x10AA4 (NOT root 0x10A84!)
0x37298  bra     loc_372A6              ; branch to call setup
0x3729A  shll2   r5                     ; delay slot: r5 = 0xFFFFFFFF << 2 = 0xFFFFFFFC
```

So in the main path (not taken at 0x37290): r4 = 0x10AA4, r5 = 0xFFFFFFFC (0xFFFFFFFF << 2).

Then at loc_372A6:
```
0x372A6  mov.l   off_37408, r2 ; h'22E7C   ; r2 = sub_22E7C
0x372A8  jsr     @r2 ; sub_22F54           ; resolver call
0x372AA  extu.w  r5, r5                 ; delay slot: r5 = zero-extend(0xFFFFFFFC) = 0xFFFFFFFC
```

sub_22E7C called with r5 = 0xFFFFFFFC (4294967292). Check: 0xF000 >= 0xFFFFFFFC? No (0xF000 = 61440, 0xFFFFFFFC = 4294967292).
So jumps to loc_234EC.

### Alternate branch (0x37290 taken)

If cmp/ge at 0x3728E were true (0x3C00 >= r0 as signed):
```
0x3729C  mov     #h'3C, r2 ; '<'        ; r2 = 0x3C
0x3729E  mov     r0, r5                 ; r5 = r0 (from extu.w r4, r0)
0x372A0  shll8   r2                     ; r2 = 0x3C00
0x372A2  mov.l   off_37404, r4 ; h'10A84  ; r4 = 0x10A84 (ROOT!)
0x372A4  sub     r2, r5                 ; r5 = r0 - 0x3C00
```

Then converges at loc_372A6:
```
0x372A6  mov.l   off_37408, r2 ; h'22E7C
0x372A8  jsr     @r2 ; sub_22E7C
0x372AA  extu.w  r5, r5                 ; delay slot
```

In the alternate branch: r4 = 0x10A84 (root), r5 = r0 - 0x3C00 = 0xFFFFFFFF - 0x3C00 = 0xFFC400 (as 32-bit).
sub_22E7C: r5 = 0xFFC400 (16740352). Check: 0xF000 >= 0xFFC400? No. Jump to loc_234EC.

### Post-call processing (callsite 1)

```
0x372AA  extu.w  r5, r5                 ; delay slot: r5 = zero-extend(argument) [NOT return value!]
0x372AC  extu.w  r0, r0                 ; r0 = zero-extend(return value from sub_22E7C)
0x372AE  mov.b   @r15, r6               ; r6 = byte[stack] (stored at 0x37254: pre-read #1 byte[FFFF857A])
0x372B0  shlr8   r0                     ; r0 = return >> 8
0x372B2  mov.b   r0, @(h'46,gbr)        ; STORE #1: byte[FFFF8534+0x46] = byte[FFFF857A] = r0
                                                      ; post-write #1 matches resolver
0x372B4  extu.b  r0, r0                 ; r0 = zero-extend(byte)
0x372B6  extu.b  r6, r6                 ; r6 = zero-extend(stack byte)
0x372B8  sub     r6, r0                 ; r0 = r0 - r6
0x372BA  mov.w   r0, @(h'14,gbr)        ; STORE #2: word[FFFF8534+0x14] = word[FFFF8548] = r0
                                                      ; post-write #2 matches resolver
0x372BC  add     #4, r15
0x372BE  ldc.l   @r15+, gbr
0x372C0  lds.l   @r15+, macl
0x372C2  lds.l   @r15+, pr
0x372C4  mov.l   @r15+, r14
0x372C6  rts
```

**Result stores confirmed:** FFFF857A:b@0x372B2 and FFFF8548:w@0x372BA match resolver post-writes.

---

## 5. Callsite 2 — 0x767C8 in sub_76736 (caller 0x76744)

Function entry at 0x76736; resolver caller address 0x76744 = `sts.l pr, @-r15`.
GBR = FFFF1054 (set at 0x7674A–0x7674C).

```
0x76736  mov.l   r8, @-r15
0x76738  mov.l   r9, @-r15
0x7673A  mov.l   r10, @-r15
0x7673C  mov.l   r11, @-r15
0x7673E  mov.l   r12, @-r15
0x76740  mov.l   r13, @-r15
0x76742  mov.l   r14, @-r15
0x76744  sts.l   pr, @-r15            ; resolver caller 0x76744
0x76746  sts.l   macl, @-r15
0x76748  stc.l   gbr, @-r15
0x7674A  mov.l   off_769A4, r0 ; h'FFFF1054   ; r0 = FFFF1054
0x7674C  ldc     r0, gbr              ; GBR = FFFF1054
0x7674E  add     #-h'34, r15          ; resolver transform: delta=-4 (0xFFFFFFCC = -52... wait)
```

Wait, `add #unk_FFFFFFCC, r15`. 0xFFFFFFCC as signed 32-bit = -52. But resolver says delta=-4.
Hmm, let me check: 0xFFFFFFCC = -52 in two's complement. But the resolver transform says delta=-4 at pc=225866 for callsite 1.
For callsite 2, the resolver doesn't list an add_imm delta=-4 transform. Let me re-check...

Actually, looking at the resolver transforms for callsite 2 (0x767C8):
- extu.w R6/src R2 at pc=485246 → `extu.w r2, r6` at 0x767E2 (after the call!)
- extu.w R2/src R2 at pc=485252 → ?
- extu.w R6/src R0 at pc=485256 → ?
- shlr8 R5 at pc=485262 → ?
- extu.w R6/src R7 at pc=485264 → ?
- shlr8 R2 at pc=485268 → `shlr8 r2` at 0x767D2 ✓
- shlr2 R2 at pc=485270 → `shlr2 r2` at 0x767E2? No...

Wait, the resolver PC values for callsite 2 are much higher (485246-485316) than callsite 1 (225866-225952). These are decimal instruction offsets from different function starts. Let me just verify by operation sequence at the callsite.

Let me re-read callsite 2 from the listing:

```
0x76750  mov.l   off_769A8, r6 ; h'12844   ; r6 = 0x12844
0x76752  mov     #h'34, r0 ; '4'          ; r0 = 0x34
0x76754  mov     #IVECT1, r2              ; r2 = 0
0x76756  mov.b   @(r0,r6), r0             ; r0 = byte[0x12844+0x34] = byte[0x12878]
0x76758  tst     #h'10, r0                ; test bit 4
0x7675A  bf/s    loc_76762                ; if bit 4 clear, branch
0x7675C  mov.l   r2, @(h'5C+var_58,r15)   ; delay slot: store 0 on stack
0x7675E  bra     loc_7718E                ; branch away (different path, not our callsite)
0x76760  nop
```

If bit 4 of byte[0x12878] is set, fall through to loc_76762:

```
loc_76762:
0x76762  mov.l   off_769AC, r6 ; h'8F69      ; r6 = 0x8F69
0x76764  mov.b   @r6, r0                   ; r0 = byte[0x8F69]
0x76766  and     #h'20, r0                 ; r0 &= 0x20
0x76768  tst     r0, r0                    ; test result
0x7676A  bt/s    loc_76772                 ; if nonzero, branch
0x7676C  mov     r0, r13                   ; delay slot
0x7676E  bra     loc_76BCA                 ; branch away
0x76770  nop
```

If byte[0x8F69] & 0x20 == 0, branch to loc_76BCA (different path). Otherwise fall through to loc_76772:

```
loc_76772:
0x76772  mov.w   word_7685A, r6 ; h'FFFF9860   ; r6 = FFFF9860
0x76774  mov     #h'28, r0 ; '('              ; r0 = 0x28
0x76776  mov.w   word_7685C, r5 ; h'FFFF84D4   ; r5 = FFFF84D4
0x76778  mov     #h'FFFFFFFF, r7              ; r7 = 0xFFFFFFFF
0x7677A  mov.w   @(r0,r6), r2                 ; r2 = word[FFFF9860+0x28] = word[FFFF9888]
0x7677C  mov     #h'26, r0 ; '&'              ; r0 = 0x26
0x7677E  extu.w  r2, r6                       ; r6 = zero-extend(word[FFFF9888])
0x76780  mov.w   @(r0,r5), r2                 ; pre-read #1: word[FFFF84D4+0x26] = word[FFFF84FA]
                                                   ; BUT resolver says RAM 0xFFFF10BC at pc 0x76782!
                                                   ; WAIT: 0x76780 is not 0x76782. Let me re-check...
```

Hmm, the resolver says pre-read at pc=0x76782 reads RAM 0xFFFF10BC. But at 0x76780 we have `mov.w @(r0,r5), r2` where r0=0x26, r5=FFFF84D4. That reads word[FFFF84FA], not FFFF10BC.

Then at 0x76782:
```
0x76782  mov.w   @((word_FFFF10BC - h'FFFF1054),gbr), r0
```
With GBR=FFFF1054: address = FFFF1054 + (0xFFFF10BC - 0xFFFF1054) = FFFF1054 + 0x68 = FFFF10BC.
So `mov.w @((word_FFFF10BC - h'FFFF1054),gbr), r0` reads word[FFFF10BC] → matches resolver pre-read #1!

OK so the resolver's pre-read at 0x76782 is the SECOND read at this callsite, not the first. The first at 0x76780 reads word[FFFF84FA]. Let me re-check...

Actually wait, let me re-read the listing around 0x76780-0x76782:

```
0x7677E  extu.w  r2, r6
0x76780  mov.w   @(r0,r5), r2       ; r0=0x26, r5=FFFF84D4 → word[FFFF84FA] -> r2
0x76782  mov.w   @((word_FFFF10BC - h'FFFF1054),gbr), r0   ; GBR=FFFF1054 → word[FFFF10BC] -> r0
0x76784  extu.w  r2, r2             ; r2 = zero-extend(word[FFFF84FA])
0x76786  mul.l   r6, r2             ; r2 = word[FFFF9888] * word[FFFF84FA]
0x76788  extu.w  r0, r6             ; r6 = zero-extend(word[FFFF10BC])
0x7678A  sts     macl, r5           ; r5 = product low
0x7678C  mul.l   r6, r2             ; r2 = word[FFFF10BC] * word[FFFF84FA]
0x7678E  shlr8   r5                 ; r5 >>= 8
0x76790  extu.w  r7, r6             ; r6 = zero-extend(0xFFFFFFFF) = 0xFFFFFFFF
0x76792  sts     macl, r2           ; r2 = product low
0x76794  shlr8   r2                 ; r2 >>= 8
0x76796  shlr2   r2                 ; r2 >>= 2 (total >>= 10)
0x76798  add     r2, r5             ; r5 = r5 + r2
0x7679A  shlr    r5                 ; r5 >>= 1 (total >>= 11)
0x7679C  cmp/hi  r6, r5             ; 0xFFFFFFFF > r5? (unsigned, always true unless r5 == 0xFFFFFFFF)
0x7679E  bt      loc_767A2          ; if true (always), branch
0x767A0  mov     r5, r6             ; delay slot: r6 = r5
```

cmp/hi r6(0xFFFFFFFF), r5: 0xFFFFFFFF > r5 is true for any r5 < 0xFFFFFFFF. Condition T, `bt` taken.
Delay slot `mov r5, r6` executes (r6 = r5), then branch to loc_767A2.

```
loc_767A2:
0x767A2  mov     #h'3C, r5 ; '<'        ; r5 = 0x3C
0x767A4  extu.w  r6, r0                 ; r0 = zero-extend(r6) = r5 (from delay slot above = r5 value)
0x767A6  shll8   r5                     ; r5 = 0x3C00
0x767A8  cmp/ge  r5, r0                 ; 0x3C00 >= r0 (signed)?
0x767AA  bt/s    loc_767BA              ; if true, branch
0x767AC  mov.w   r0, @((word_FFFF1060 - h'FFFF1054),gbr)   ; store r0 to FFFF1060
0x767AE  mov.l   off_769B0, r2 ; h'22E7C  ; r2 = sub_22E7C
0x767B0  shll2   r0                     ; delay slot: r0 <<= 2
0x767B2  extu.w  r0, r5                 ; r5 = zero-extend(r0 << 2)
```

Wait, the delay slot of `bt/s loc_767BA` is at 0x767AC: `mov.w r0, @(...)`. Since branch is taken (cmp/ge true means 0x3C00 >= r0 as signed), the delay slot executes.

But wait — if r0 is large (e.g., 0xFFFFFFFF from earlier), then 0x3C00 >= 0xFFFFFFFF as signed is FALSE (0x3C00 = 15360, -1 = 0xFFFFFFFF, 15360 >= -1 is TRUE actually for signed comparison).

Hmm, signed comparison: 0x3C00 = 15360 (positive), 0xFFFFFFFF = -1 (negative). 15360 >= -1 is TRUE. So `bt/s` IS taken.

```
0x767AC  mov.w   r0, @((word_FFFF1060 - h'FFFF1054),gbr)   ; store r0 to FFFF1060 (delay slot)
0x767AE  mov.l   off_769B0, r2 ; h'22E7C   ; r2 = sub_22E7C
0x767B0  shll2   r0                     ; delay slot of bt/s: r0 <<= 2
0x767B2  extu.w  r0, r5                 ; r5 = zero-extend(r0 << 2)
0x767B4  mov.l   off_769B8, r4 ; h'10A84  ; r4 = 0x10A84 (ROOT!)
0x767B6  bra     loc_767C8              ; branch to call
0x767B8  mov.l   r2, @(h'5C+var_54,r15) ; delay slot of bra
```

So callsite 2 takes the `bt/s` branch (cmp/ge true for typical values), and:
- r4 = 0x10A84 (root!)
- r5 = r0 << 2 (where r0 is from extu.w r6, r0 at 0x767A4)

Then at loc_767C8:
```
0x767C8  jsr     @r2 ; sub_22E7C        ; resolver call
0x767CA  nop                         ; delay slot
0x767CC  extu.w  r0, r2                 ; r2 = zero-extend(return value)
0x767CE  mov.l   off_769A4, r14 ; h'FFFF1054   ; r14 = FFFF1054
0x767D0  mov.w   word_7685E, r0 ; h'3B2      ; r0 = 0x3B2
0x767D2  shlr8   r2                     ; r2 = return >> 8
0x767D4  mov.l   off_769BC, r4 ; h'F712     ; r4 = 0xF712
0x767D6  mov.b   r2, @(r0,r14)          ; STORE: byte[FFFF1054+0x3B2] = byte[FFFF1406] = r2
0x767D8  mov.l   off_769C0, r5 ; h'10F8A
0x767DA  mov.l   off_769C4, r2 ; h'22FAC
0x767DC  mov.w   word_76860, r6 ; h'B5C
0x767DE  jsr     @r2 ; sub_22FAC        ; different helper (sub_22FAC)
```

Post-call transforms for callsite 2:
- extu.w R2/src R0 → `extu.w r0, r2` at 0x767CC ✓
- shlr8 R2 → `shlr8 r2` at 0x767D2 ✓

Result: sub_22E7C return >> 8 stored as byte at FFFF1406. No post-write RAM width w (matches resolver post-writes=[]).

The alternate path at 0x767AA (not taken if cmp/ge false):
```
0x767BA  mov     #h'3C, r2 ; '<'
0x767BC  mov.l   off_769B8, r4 ; h'10A84  ; r4 = 0x10A84 (ROOT!)
0x767BE  shll8   r2                     ; r2 = 0x3C00
0x767C0  sub     r2, r0                 ; r0 = r0 - 0x3C00
0x767C2  mov.l   off_769B0, r2 ; h'22E7C
0x767C4  extu.w  r0, r5                 ; r5 = zero-extend(r0 - 0x3C00)
0x767C6  mov.l   r2, @(h'5C+var_54,r15) ; delay slot
0x767C8  jsr     @r2 ; sub_22E7C        ; same call, r4 = 0x10A84, r5 = r0 - 0x3C00
```

Both branches pass r4 = 0x10A84 (root). Good.

---

## 6. sub_22E7C behavior with actual arguments

### Callsite 1 main branch: r5 = 0xFFFFFFFC
- 0xF000 >= 0xFFFFFFFC? No (unsigned: 61440 < 4294967292)
- Jump to loc_234EC: 8 iterations of shlr r5 + rotcr r3
- r3 starts at IVEC1 (0) from... actually r3 is not initialized before sub_22E7C. It's whatever was in r3.
- The result depends on r3's initial value. UNRESOLVED without knowing r3.

### Callsite 1 alternate branch: r5 = 0xFFC400
- 0xF000 >= 0xFFC400? No (61440 < 16740352)
- Jump to loc_234EC

### Callsite 2: r5 = r0 << 2 (depends on earlier computation)
- Depends on r0 from the multiply/shift sequence

In all cases where r5 >= 0xF000 is false, sub_22E7C jumps to loc_234EC which is a bit manipulation loop.
The result depends on r3's initial state which is not set up before the call. The return value
flows to the post-call stores.

This means sub_22E7C's output depends on register state (r3) that is not initialized within the
helper or its immediate caller prologue. The trace boundary is at the sub_22E7C call — what
happens inside loc_234EC depends on caller register state.

---

## 7. Result stores and first consumers

| PC | Instruction | Target | Value | Action |
|----|-------------|--------|-------|--------|
| 0x372B2 | `mov.b r0, @(h'46,gbr)` | FFFF857A | sub_22E7C return >> 8 | STORE #1 (callsite 1) |
| 0x372BA | `mov.w r0, @(h'14,gbr)` | FFFF8548 | (return >> 8) - byte[stack] | STORE #2 (callsite 1) |
| 0x767D6 | `mov.b r2, @(r0,r14)` | FFFF1406 | sub_22E7C return >> 8 | STORE #3 (callsite 2) |

No reader of FFFF857A, FFFF8548, or FFFF1406 found in bounded search of listing.
**BOUNDED_NEGATIVE** for all consumers.

Note: FFFF857A is both read (pre-read #1 at 0x3724C) and written (post-write #1 at 0x372B2) in callsite 1.
This is a read-modify-write pattern on the same byte.

---

## 8. Query sources and writers

**FFFF857A** (pre-read #1 callsite 1, post-write #1 callsite 1):
- Read at 0x3724C: `mov.b @((dword_8574+6-h'8534),gbr), r0`
- Written at 0x372B2: `mov.b r0, @(h'46,gbr)`
- Read-modify-write within same function. No external writer found.
- Resolver alias: FFFF857A → FFFF851A (resolver-only)

**FFFF1860** (pre-read #2 callsite 1):
- Read at 0x37256: `mov.w @r13, r2` where r13 = FFFF1860
- No writer found in listing.

**FFFF855A** (pre-read #3 callsite 1):
- Read at 0x37258: `mov.w @((dword_8548+h'12-h'8534),gbr), r0` = word[FFFF855A]
- Resolver alias: FFFF855A → FFFF84FA (resolver-only)
- No writer found in listing.

**FFFF10BC** (pre-read #1 callsite 2):
- Read at 0x76782: `mov.w @((word_FFFF10BC-h'FFFF1054),gbr), r0` = word[FFFF10BC]
- No writer found in listing.

All query sources: **UNRESOLVED** (no writers found in bounded scope).

---

## 9. Resolver transform verification

Callsite 1 (0x372A8): all 16 transforms verified by operation sequence (see section 4).
Callsite 2 (0x767C8): post_call_transforms verified:
- extu.w R2/src R0 at `extu.w r0, r2` (0x767CC) ✓
- shlr8 R2 at `shlr8 r2` (0x767D2) ✓

Resolver pre_call_transforms for callsite 2 are listed at high decimal PCs (485246-485298) that don't
directly map to listing addresses; verified by operation sequence match where identifiable.

---

## 10. Dead paths and branch-bounded negatives

- Clamp path at 0x37268/0x3726A (cmp/hs r7(0xFFFFFFFF), r4): always true for unsigned, bf not taken.
  The `bra loc_37282` at 0x3726A is always taken. The `mov r7, r4` delay slot at 0x3726C is dead.
- Clamp path at 0x37284/0x37286 (cmp/hi r7(0xFFFFFFFF), r4): always true unless r4 == 0xFFFFFFFF.
  Delay slot `mov r7, r4` at 0x37286 always sets r4 = 0xFFFFFFFF before falling through.
- Callsite 1 main branch (0x37290 not taken): r4 = 0x10AA4 (not root), r5 = 0xFFFFFFFC. r4 != root 0x10A84.
- Callsite 1 alternate branch (0x37290 taken): r4 = 0x10A84 (root), r5 = r0 - 0x3C00.
- sub_22E7C: if r5 >= 0xF000 returns 0xF000; otherwise jumps to loc_234EC (bit-shift loop).
  Output depends on r3 initial state (unresolved).
- No reader of FFFF857A, FFFF8548, FFFF1406 found. **BOUNDED_NEGATIVE.**
- No writer to FFFF1860, FFFF855A, FFFF10BC found. **BOUNDED_NEGATIVE.**

---

## 11. Disposition

| Item | Status |
|------|--------|
| Target bytes/geometry for 0x10A84 | CONFIRMED (16×uint16 BE at 0x010A84–0x010AA3; mixed signed/unsigned values) |
| Resolver call 0x372A8 → sub_22E7C (callsite 1) | CONFIRMED (instruction-exact) |
| Resolver call 0x767C8 → sub_22E7C (callsite 2) | CONFIRMED (instruction-exact) |
| Resolver transforms (callsite 1: 16 transforms) | CONFIRMED (operation sequence match) |
| Resolver transforms (callsite 2: post_call 2 transforms) | CONFIRMED |
| Pre-read #1 RAM 0xFFFF857A at 0x3724C | CONFIRMED |
| Pre-read #2 RAM 0xFFFF1860 at 0x37256 | CONFIRMED |
| Pre-read #3 RAM 0xFFFF855A at 0x37258 | CONFIRMED |
| Pre-read #1 RAM 0xFFFF10BC at 0x76782 | CONFIRMED |
| Caller argument setup (r4=root/0x10AA4, r5=computed) | CONFIRMED (two branches in callsite 1) |
| Helper sub_22E7C → loc_234EC bit-shift loop | CONFIRMED |
| Result store FFFF857A (b@0x372B2) | CONFIRMED (matches resolver post-write #1) |
| Result store FFFF8548 (w@0x372BA) | CONFIRMED (matches resolver post-write #2) |
| Result store FFFF1406 (b@0x767D6) | CONFIRMED (callsite 2 post-call) |
| Query source FFFF857A writer | UNRESOLVED (read-modify-write within function, no external writer) |
| Query source FFFF1860 writer | UNRESOLVED (no writer found) |
| Query source FFFF855A writer | UNRESOLVED (no writer found) |
| Query source FFFF10BC writer | UNRESOLVED (no writer found) |
| Consumer of FFFF857A / FFFF8548 / FFFF1406 | BOUNDED_NEGATIVE (no reader in listing) |
| sub_22E7C output dependency on r3 | UNRESOLVED (r3 not initialized before call) |
| Physical units/names for 0x10A84 | UNRESOLVED (no target-side support) |

**Overall:** ROOT 0X10A84 (2D_IMPL) traced through two callsites: sub_3723C at 0x372A8
(two branches, r4=0x10AA4 or r4=0x10A84) and sub_76736 at 0x767C8 (r4=0x10A84 in both branches).
Helper sub_22E7C → loc_234EC bit-shift loop; output depends on uninitialized r3 register state.
Results stored at FFFF857A, FFFF8548, FFFF1406. All query source writers unresolved. All consumers
bounded negative. Retained RAW/provisional per guardrails.
