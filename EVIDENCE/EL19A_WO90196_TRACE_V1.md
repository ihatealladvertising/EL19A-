# EL19A WO90196 — Trace 0X1061C (RAW_0x1061C_2D_AXIS_uint16_16x1)

**Work order:** WO90196 — Trace 0X1061C; standalone lane; parent WO90043.
**Status of this document:** trace evidence, `RECORD_ONLY`. No ROM, LST, XML, A2L, findings or scanner-source edits.
**Target:** `VERSA f501.bin` / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB.
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` (re-verified this run).
**LST:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549` (re-verified this run).
**Resolver row under test:** `EVIDENCE/EL19A_SEMANTIC_CONTEXT_V3_AXIS_JOIN_V1.json` (blob `a828255183360eb167021983ccc2084f0ccf19d1`), row `RAW_0x1061C_2D_AXIS_uint16_16x1`, `is_target_proof=false`.

All addresses are target effective addresses. "Verified" below means the instruction bytes and the effective operand were read from the pinned LST/ROM in this run; memory contents quoted as "ROM" are raw file bytes, not runtime state.

---

## 1. Root geometry revalidation (target bytes, not resolver claims)

Raw ROM bytes `0x1061C`–`0x1065B` (64 bytes):

```
0000005f01b007a60c72128619ed22b12cdb3872457d540375999d5bcb71ffff
010001000100010001000100010001000000007200e401000100010001000100
```

**Value table `0x1061C`, 16 × big-endian uint16 (32 bytes, `0x1061C`–`0x1063B`):**

| idx | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| value | 0 | 0x005F (95) | 0x01B0 (432) | 0x07A6 (1958) | 0x0C72 (3186) | 0x1286 (4742) | 0x19ED (6637) | 0x22B1 (8881) |

| idx | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |
|---|---|---|---|---|---|---|---|---|
| value | 0x2CDB (11483) | 0x3872 (14450) | 0x457D (17789) | 0x5403 (21507) | 0x7599 (30105) | 0x9D5B (40283) | 0xCB71 (52081) | 0xFFFF (65535) |

**Axis table `0xF982`, 16 × big-endian uint16 (32 bytes, `0xF982`–`0xF9A1`):**

| idx | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| value | 0 | 0x0CCD (3277) | 0x199A (6554) | 0x3333 (13107) | 0x4000 (16384) | 0x4CCD (19661) | 0x599A (22938) | 0x6666 (26214) |

| idx | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |
|---|---|---|---|---|---|---|---|---|
| value | 0x7333 (29491) | 0x8000 (32768) | 0x8CCD (36045) | 0x999A (39322) | 0xB333 (45875) | 0xCCCD (52429) | 0xE666 (58982) | 0xFFFF (65535) |

Extent boundaries (both tables stop exactly at 16 entries, consistent with the helper's hardcoded last-entry offset `0x1E`):

- `0x1061A` = `0x747B` (unrelated previous block tail); `0x1063C` = `0x0100`, and `0x1063C`–`0x1065B` is a different 16-word table (`0x100` runs with a `0x0000,0x0072,0x00E4` insert). Table `0x1061C` does **not** extend past `0x1063B`.
- `0xF980` = `0xFFFF` (previous block tail); `0xF9A2` onward is `0x0000` filler. Axis `0xF982` does **not** extend past `0xF9A1`.

Geometry: two independent 16-entry uint16 rows — a **value row** at `0x1061C` and a **separate axis row** at `0xF982` — i.e. 1-D interpolated positions read as `value[axis⁻¹(q)]`. The stored table is *not* interleaved (axis,value) pairs and is not a 2-D map; both rows are strictly ascending, so the resolver's "2D_AXIS … 16x1" label is a shape label only, corrected here to "value row + separate axis row, 16 points each".

## 2. Resolver row revalidation

| Resolver field | Claim | Target-side result |
|---|---|---|
| call | `0x623AA` | Confirmed: `0x623AA  D2 77  mover.l off_62584,r2` → `0x623A6` loads `sub_22F80`; `0x623AA  42 0B  jsr @r2`. |
| caller | `0x5FA7E` | Confirmed as the routine entry site: `0x5FA70` is the entry label, `0x5FA7E  sts.l pr,@-r15`; the block at `0x623AA` lies inside the span that begins at `0x5FA70` (no further `sub_` boundary label until `0x644B2`); routine is entered by `bsr sub_5FA70` at `0x5FA28` from `sub_5F5A8`. |
| helper | `0x22F80` | Confirmed `sub_22F80`: 8/16-point uint16 interpolator wrapper (see §4). |
| kind | 2D_AXIS | Shape-only label; corrected to value row + separate axis row (§1). |
| pre-reads | `0x6235A` → `0xFFFF9076` (w) | Confirmed: `0x62354  92 55  mov.w word_62402,r2` (`0x9076` → `0xFFFF9076`), `0x6235A  65 21  mov.w @r2,r5`. Complete. |
| transforms | `extu.w` `0x6235C`; `shlr8` `0x62362`; `shlr2` `0x62364`; `shlr2` `0x62368`; `extu.w` `0x6236A`(r12); `cmp/hi` `0x6236E`; `extu.w` `0x6237A`; `shll2` `0x62382`; `add` `0x62386`; `shll8` `0x62388`; `shll2` `0x6238E` | All present at the stated PCs (the `shll2/add/shll8/shll2` chain is the ×1280 then ×4 scaling before the `sub_21BE4` call, §5). Delay-slot `extu.w r6,r6` at `0x623AC` (after `jsr`) also confirmed — the query is zero-extended before the call. |
| post-writes | `0x623B0` → `0xFFFF9072` (w) | Confirmed: `0x623AE  mov.w word_62408,r6` (`0xFFFF9072`), `0x623B0  26 01  mov.w r0,@r6`. This is the interpolation result. |
| post-writes | `0x623E4` → `0xFFFF8F94` (w) | Instruction confirmed (`0x623E4  C1 A0  mov.w r0,@(h'140,gbr)` with `gbr=0xFFFF8E54`), but **this is not the 0X1061C result**. It stores `word[0xFFFF8E56]+1` in a delay slot and is **unreachable at the pinned ROM**: the guard byte `0xFFFF9278` maps to ROM `0x9278 = 0x03`, so `tst r2,r2` at `0x623D0` always branches to `0x6240E` (§7). |
| query join | `no_exact_map_and_callsite_row` | Retained: the query source is `0xFFFF9076`, whose only writer is `0x5FFE0` in the same routine span; no exact map row. |
| aliases | `0xFFFF8F94 <- 0xFFFF8E56` | Confirmed mechanically (`(h'140,gbr)` with `gbr=0xFFFF8E54` = `0xFFFF8F94`; `@(2,gbr)` = `0xFFFF8E56`), but the path is dead at the pinned ROM (§7). |

## 3. Callsite and argument setup

```
000623A2  D4 76        mov.l   off_6257C, r4   ; 0x0001061C  (value row base)
000623A4  D5 76        mov.l   off_62580, r5   ; 0x0000F982  (axis row base)
000623A6  D2 77        mov.l   off_62584, r2   ; 0x00022F80  (sub_22F80)
000623A8  DC 77        mov.l   off_62588, r12  ; 0xFFFF34B3  (byte base used only after the call)
000623AA  42 0B        jsr     @r2             ; sub_22F80
000623AC  66 6D        extu.w  r6, r6         ; delay slot: query truncated to uint16
```

- `r4 = 0x1061C`, `r5 = 0xF982`, `r6 = query word` (zero-extended), no stack arguments to `sub_22F80`. `r12 = 0xFFFF34B3` is loaded before the call but first used at `0x623B4`, after it.
- `0x1061C` appears exactly once in the whole listing (`0x623A2`), and `0xF982` exactly once (`0x623A4`): single callsite, no aliased second user of either row.
- The routine reads `gbr` once: `0x5FA84 mov.w word_5FBD8,r0` (`0x8E54`), `0x5FA86 ldc r0,gbr` → `gbr = 0xFFFF8E54`. `grep 'ldc r0, gbr'` over `0x5FA70`–`0x644B1` finds no reload, so every `(disp,gbr)` in the span resolves against `0xFFFF8E54`.
- No argument setup is needed from `sub_5F5A8`: the callee consumes no `r4`–`r7` on entry (prologue saves `r8`–`r14`, `pr`, `macl`, `gbr`; first uses are literal/RAM loads).

## 4. Helper geometry actually executed

`sub_22F80` (verified bytes `0x22F80`–`0x22FA2`):

```
00022F80  sts.l pr,@-r15
00022F82  mov.l r4,@-r15        ; save value-row base
00022F84  mov   r5,r0           ; r0 = axis base
00022F86  extu.w r6,r5          ; r5 = query (uint16)
00022F88  mov.l off_22FA8,r7    ; 0x2340C
00022F8A  jsr   @r7
00022F8C  mov   #h'1E,r4        ; delay slot: search start = last-entry byte offset 0x1E
00022F8E  mov.l @r15+,r6        ; r6 = value-row base
00022F90  add   r4,r6           ; r6 = &value[i]
00022F92  mov.w @(2,r6),r0      ; B = value[i+1]
00022F94  extu.w r0,r2
00022F96  mov   r5,r3           ; r3 = fraction
00022F98  mov.w @r6,r1          ; A = value[i]
00022F9A  lds.l @r15+,pr
00022F9C  mov.l off_22FA4,r6    ; 0x231C8
00022F9E  jmp   @r6
00022FA0  extu.w r1,r0         ; delay slot: r0 = A
```

`sub_2340C` (descending uint16 axis scan, `r4` = start byte offset, `r0` = axis base, `r5` = query; returns `r4` = matched lower-entry byte offset, `r5` = fraction):

```
0002340C  mov   r4,r3          ; r3 = first offset (0x1E)
loc_2340E 0002340E  mov.w @(r0,r4),r1 / extu.w
00023412  cmp/eq r1,r5   → exact match: return r4 unchanged, r5 = raw query (fraction = q, not 0)
00023416  cmp/hi r1,r5   ← r5 > axis[i]
00023418  bf  loc_2343C  (decrement)
0002341A  cmp/eq r4,r3   → guard: also return on the first entry (top clamp)
0002341E  sub r1,r5 / 00023420 shll16 r5
00023422  add r4,r0      ; advance axis pointer
00023424  mov.w @r0,r1 / 00023426 mov.w @(2,r0),r0 / extu.w both
0002342C  sts.l pr,@-r15 / 0002342E mov.l off_23448,r2 (0x23700) / 00023430 sub r1,r0
00023432  jsr @r2   delay 00023434 mov r5,r1
00023438  rts      delay 0002343A mov r0,r5     ; fraction
loc_2343C 0002343C  add #-2,r4 / 0002343E cmp/pz r4 / 00023440 bt loc_2340E
00023442  mov #0,r4        ; r4 cannot go below 0 → bottom clamp returns offset 0
```

`sub_231C8` (endpoint interpolation, `r0` = A, `r2` = B, `r3` = fraction; verified bytes `0x231C8`–`0x231F2`): `cmp/hs r0,r2` selects branch on `B >= A`. `B >= A`: `r2 = ((B-A)*f)>>16` (high half of `MUL.L`, no add-back of A). `B < A`: `r2 = B - ((A-B)*f)>>16`. `sub_23700` (32-step divide) is reached by `sub_2340C` **only on non-exact matches**; the executed path in this trace is an exact match, so the divide is not entered.

## 5. Query producer chain (`0xFFFF9076`)

Gate read, `0x62354`–`0x6235C`:

```
00062354  mov.w word_62402,r2   ; 0xFFFF9076
0006235A  mov.w @r2,r5
0006235C  extu.w r5,r5
0006235E  tst   r5,r5
00062360  bt    loc_6239C       ; gate == 0 → query = 0xFFFF
```

- **Zero branch** (`loc_6239C`, `0x6239C`–`0x623A0`): `r2 = 0xFFFF9074`, `r6 = -1` (0xFFFFFFFF), `mov.w r6,@r2` → `0xFFFF9074 = 0xFFFF`, then the delay-slot `extu.w` at `0x623AC` makes the interpolation query `0xFFFF`.
- **Non-zero branch** (`0x62362`–`0x6239A`): `r6 = gate >> 12`; `r12 = 0xFFFF`; `cmp/hi` clamps to `0xFFFF`; the clamped value is written to `0xFFFF2150+0xB1A = 0xFFFF2C6A` at `0x6237E`; then `r6 = (shifted)*5<<8<<2 = ×5120` and `sub_21BE4` is called through the stack local at `sp+0x10` with `r0 = extu(gate)` and `r1 = scaled`. `sub_21BE4` is the unsigned 32/16 division helper (`0x21BE4`: `div0u`, `shll8`, eight `div1`, `rotcl`, `rts`); with `r1` loaded as the scaled value and `r0` the gate, the return is a `gate`-normalised fraction.
  - The stack slot `sp+0x10` is written by the same routine at `0x620BC` (`mov.l r14,@(h'90+var_80,r15)`, `r14 = sub_21BE4` from `off_62118`) and at `0x62126` (`mov.l r2,@(h'90+var_80,r15)`, `r2 = sub_21BE4` from `off_622FC`) — i.e. the callback is `sub_21BE4` on both initialisation paths, not an unresolved external pointer.
  - Return value: `r6 = r0` at `0x62396`, stored `mov.w r0,@r2` to `0xFFFF9074` in the delay slot at `0x6239A`.
- **Sole writer of `0xFFFF9076`**: `0x5FFDA`–`0x5FFE0` (same routine span, gbr `0xFFFF8E54`):

```
0005FFDA  mov.w word_6008E,r6   ; 0xFFFF9076
0005FFDC  mov   #h'34,r0
0005FFDE  mov.w word_60090,r3   ; 0xFFFF84D4
0005FFE0  mov.w r2,@r6          ; 0xFFFF9076 := r2
```

`r2` is produced just above: `0x5FFCE mov.l off_60298,r2` (`0x9270` ROM), `0x5FFD0 mov.w @r2,r6`, `0x5FFD2 extu.w r6,r2`, `0x5FFD4 cmp/gt r12,r2` with `r12 = 1` (set at `0x5FB60`), `0x5FFD6 bt loc_5FFDA` (keep value when `> 1`), else `0x5FFD8 mov #1,r2`. So **`0xFFFF9076 = max(1, uint16[ROM 0x9270])`, and ROM `0x9270 = 0x0C58` (3160)** → the cell is `3160` on every pass, independent of runtime state.

## 6. Executed result at the pinned ROM

Gate `0xFFFF9076 = 3160` → non-zero branch:

1. `3160 >> 12 = 0` → clamp store `0` to `0xFFFF2C6A` (`0x6237E`).
2. scaled operand `= 0 × 5120 = 0` → `sub_21BE4(r0 = 3160, r1 = 0)` → `r0 = 0`.
3. query `r6 = 0` (`0x62396`), `0xFFFF9074 = 0` (`0x6239A` delay slot).
4. `sub_22F80(0x1061C, 0xF982, 0)` → `sub_2340C` scans `0x1E … 0` and stops at offset `0` on the exact match `axis[0] = 0`, returning `r4 = 0`, `r5 = 0`.
5. `sub_231C8(A = value[0] = 0, B = value[1] = 0x005F, f = 0)` → `B >= A` branch → `((0x5F-0)*0)>>16 = 0`.
6. `0x623B0 mov.w r0,@r6` → **`0xFFFF9072 = 0x0000`**.

Consequences that follow only from target bytes: the exact-match early return of `sub_2340C` passes the *raw query* as the fraction, not `0`; and the `B >= A` branch of `sub_231C8` returns the increment without adding `A`. Neither distortion changes the stored value here because the query is `0` and `value[0] = 0`. Which of the two would dominate for a non-zero query is **not** resolved here (the query is locked to `3160 → 0` by the ROM constant, §5).

Reachability of the upper table entries: they require `0xFFFF9076 > 0` with a `>>12` quotient `> 0`, i.e. a writer other than `0x5FFE0`. Bounded search found none (see §8), so entries `1`–`15` of `0x1061C` are not reachable through any located writer.

## 7. Result store, post-store branch, and the resolver's second "post-write"

```
000623AE  mov.w word_62408,r6   ; 0xFFFF9072
000623B0  mov.w r0,@r6          ; result store
000623B2  mov   #h'2A,r0 / 000623B4 mov.b @(r0,r12),r13   ; byte 0xFFFF34DD
000623B6  mov   #h'29,r0 / 000623B8 mov.b @(r0,r12),r11   ; byte 0xFFFF34DC
000623BA  mov   #h'21,r0 / 000623BC mov.b @(r0,r12),r10   ; byte 0xFFFF34D4
000623BE  mov   #h'FFFFFFBA,r0 / 000623C0 extu.b / 000623C2 mov.b @(r0,r12),r9  ; byte 0xFFFF356D
000623C4  mov.l @(h'330,gbr),r0  ; 0xFFFF9184
000623C6  tst   r0,r0
000623C8  bt/s  loc_6240E        ; gate == 0 → 0xFFFF2444 := 0
000623CA  mov   r0,r8            ; (delay slot)
000623CC  mov.w word_6240A,r6    ; 0xFFFF9278
000623CE  mov.b @r6,r2
000623D0  tst   r2,r2
000623D2  bf    loc_6240E        ; byte != 0 → 0xFFFF2444 := 0
000623D4  mov.w @(2,gbr),r0      ; word 0xFFFF8E56
000623D6  mov   #h'FFFFFFFE,r5
000623DA  add   #1,r0
000623DC  extu.w r0,r2
000623E0  cmp/ge r5,r2
000623E2  bt/s  loc_623F0
000623E4  mov.w r0,@(h'140,gbr)  ; DELAY SLOT → 0xFFFF8F94 := word[0xFFFF8E56]+1 (both paths)
000623E6  ... 0x623EA  mov.w r6,@(r0,r3)   ; 0xFFFF2150+0x2F4 = 0xFFFF2444 := incremented
loc_623F0 000623F6  mov.w r2,@(r0,r3)       ; 0xFFFF2444 := 0xFFFE (saturating)
```

- The four byte reads feed the flag/bit updates that continue at `0x62416` (`gbr` `0x334`, `0x344`, `0x36C`, `0x368` option words and the `0xFFFF34B3+0x2A/0x29` mirror bytes). They are **not** part of the 0X1061C result path.
- `0xFFFF9278` is ROM: byte `0x9278 = 0x03` (word `0x3E8`). `tst` at `0x623D0` is therefore always non-zero → `bf loc_6240E` → `0xFFFF2444 := 0`. The incrementing path `0x623D4`–`0x623EA`, including the delay-slot store to `0xFFFF8F94`, is **not executed at the pinned ROM**. The resolver's `post-writes[1]` is real code but a dead store under the pinned image.
- `0xFFFF9074` (written at `0x6239A`/`0x623A0`) has **no reader** anywhere in the listing (only literal references are the two stores plus the `word_62406` constant). Dead store, bounded.

## 8. First consumers of `0xFFFF9072`

Two readers, both in the same no-boundary span (`gbr` still `0xFFFF8E54`; only one `ldc r0,gbr` in `0x5FA70`–`0x644B1`), so both address `0xFFFF9072` absolutely:

**Consumer A — `0x62BA6` (byte 0xFFFF2C4E, 0–255 clamp):**

```
00062BA2  jsr @r13            ; sub_21BE4
00062BA4  mov r6,r1           ; delay slot
00062BA6  mov.w word_62C28,r5 ; 0xFFFF9072
00062BA8  extu.w r0,r2
00062BAA  mov.w @r5,r6
00062BAC  extu.w r6,r5
00062BAE  mul.l r2,r5
00062BB6  shll r0 / 00062BB8 shlr16 / 00062BBA shlr2 / 00062BBC shlr2   ; product >> 19
00062BBE  extu.w r0,r5
00062BC0  cmp/gt r6,r5        ; r6 = 0xFF
00062BC4  mov.w r0,@(h'1C,r14) ; r14 = 0xFFFF9098 → 0xFFFF90B4 (unclamped, delay slot)
00062BC8  ... 00062BD0  mov.b r5,@(r0,r3)  ; 0xFFFF2150+0xAFE = 0xFFFF2C4E (clamped to 255)
```

Numeric chain: `byte 0xFFFF2C4E = min(255, (0xFFFF9072 × sub_21BE4_result) >> 19)`, with `0xFFFF90B4` (0xFFFF9098+0x1C) receiving the pre-clamp word.

**Consumer B — `0x64400` (word 0xFFFF8E28):**

```
00064400  mov.w word_64532,r5 ; 0xFFFF9072
00064406  mov.w @r5,r2
0006440E  extu.w r2,r5
00064412  shll  r5
00064414  mov.w word_64534,r2 ; 0xFFFF8E28
0006441A  mov.w r5,@r2         ; 0xFFFF8E28 := result × 2
```

`0xFFFF8E28` sits below the `gbr` base (`0xFFFF8E54 − 0x2C`) in the same work buffer the routine maintains at `0x643EE`–`0x6441E`; downstream reads of that buffer inside this span were not enumerated (bounded, §9).

Execution ordering between `0x623B0` and either consumer is **not established**: all three blocks are reachable regions of the same no-label span (a dispatch/state body), and no branch was traced from `0x623B0` to `0x62BA6` or `0x64400`. They are recorded as "located consumers", not as a proven value flow within one invocation.

## 9. Unresolved boundary and bounded negatives

| Item | Status |
|---|---|
| `0xFFFF9076` other writers | Bounded negative: `grep` over the listing finds only `0x5FFDA`/`0x5FFD2` (read), `0x5FFE0` (the sole store), `0x62354`/`0x6235A` (this reader). No pointer literal to `0xFFFF9076` except via the `word_62402`/`word_6008E` constants; no `0xFFFF2150 + offset` access with offset `0x1F26`. |
| `0xFFFF9072` other writers | Bounded negative: only `0x623B0`; readers `0x62BA6`, `0x64400`. |
| `0xFFFF9074` readers | Bounded negative: none located (dead store). |
| `0xFFFF8F94` (`gbr+0x140`, `gbr=0xFFFF8E54`) | Store `0x623E4` is unreachable (ROM byte `0x9278 = 0x03`). The other `h'140,gbr` references at `0x4B9D6`, `0x4BA02`, `0x4BADE` run under `gbr = 0xFFFF1054` (`0x4B95C ldc`), i.e. they read `0xFFFF1194` — **not** the same cell; and `0xBDEB4` uses its own `gbr`. No reader of `0xFFFF8F94` under `gbr = 0xFFFF8E54` located. |
| `0xFFFF9184` (`gbr+0x330`) gate | Readers: `0x623C4`, `0x62B4C`, `0x62204` store `r4`. Writers of the cell itself not enumerated here (outside the 0X1061C path). |
| `0xFFFF2444` (`0xFFFF2150+0x2F4`) | Written `0x623EA`/`0x623F6`/`0x62414`; consumers not traced (shared `0xFFFF2150` struct surface, other roots). |
| Ordering `0x623B0` → consumers | Not established (§8). |
| Fraction semantics for non-zero query | Not resolved: exact-match returns raw query; `B >= A` branch omits `+A`. Unreachable for this root at the pinned ROM. |
| Physical units / names | Unresolved. No unit, quantity or physical label is claimed for `0x1061C`, `0xF982`, `0xFFFF9072`, `0xFFFF9074` or `0xFFFF9076`. The shapes (ascending 16-point rows, `0`–`0xFFFF` query domain) do **not** establish units. |

## 10. Coverage

- Roots covered: 1 of 86 (`0X1061C`). Root remains **RAW/provisional** in the manifest; this trace does not promote it.
- Verified from target bytes: table extent and values (both rows), callsite and arguments, `gbr` base, helper geometry (`sub_22F80`, `sub_2340C`, `sub_231C8`), gate writer and its ROM constant, executed index/fraction, result store, post-store gate, dead-store determination.
- Verified as bounded negatives: alternate writers/readers listed in §9.
- Not covered: ordering between result store and its two consumers; consumers of `0xFFFF2444`/`0xFFFF8E28`; any promotion of `0x1061C` beyond RAW.
- Acceptance mapping: target bytes/geometry revalidated (§1); resolver call checked against target reads and missing calls bounded (§2, §9); caller args, branches, query producers, stores and first consumers traced or bounded (§3–§8); shared-reader grouping not propagated across roots (only this root's rows are interpreted); no units, names, donor semantics or XML changes.
- Companion TSV: `EVIDENCE/EL19A_WO90196_TRACE_V1.tsv` — one row per path/branch, 58 rows, `path_id pc unit operand_or_target condition observed_action status`.
