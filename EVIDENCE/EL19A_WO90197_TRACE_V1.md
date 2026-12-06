# WO90197 — Trace 0X1064C (VERSA f501.bin, SH7058, big-endian, 1 MiB)

**Target:** `VERSA f501.bin` / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`
**Root:** 0X1064C — `RAW_0x1064C_2D_IMPL_uint16_16x1` [RAW], status retained **RAW/provisional**.
**Mode:** RECORD_ONLY. No ROM, LST, XML, A2L, findings or scanner/tool edits.

All addresses below are verified against the pinned target bytes and the pinned annotated listing.
Resolver rows (`EVIDENCE/EL19A_SEMANTIC_CONTEXT_V3_AXIS_JOIN_V1.json`, `is_target_proof=false`) were
used only as search coordinates; every claim recorded as *observed* below was re-derived from target
code/data. Claims that only the resolver supports are labelled **resolver-only**.

---

## 1. Table revalidation (geometry, width, endian)

`0X1064C` = 16 × uint16 big-endian, extent `0x01064C`–`0x01066B`, 32 bytes.
Payload `0000 0072 00E4 0100 0100 0100 0100 0100 0100 0100 0100 0100 0100 0100 0100 0100`
SHA-256 `aac4bfddc7cf168ca00cb2b895ce704b83db9806d73622dbc9613a13536b7343`.

| idx | ROM | value | note |
|-----|-----|-------|------|
| 0 | 0x01064C | 0x0000 | |
| 1 | 0x01064E | 0x0072 | |
| 2 | 0x010650 | 0x00E4 | |
| 3–15 | 0x010652–0x01066A | 0x0100 | flat plateau |

Structural notes (observed):

- Neighbour `0x01063C`–`0x01064B` is a separate, **8-entry constant row** (`0x0100` × 8,
  SHA-256 `278abfb53cf32e306305c34f6ad5469b82453fa58f29fd339bf1615e7ffb4331`) read by the same
  callsite through the 8-point helper; it is *not* part of the 0X1064C root and is not merged into it.
- `0x01066C`–`0x01067B` is an unrelated 16-entry row (starts `A67F`), outside the root. Boundary at
  `0x01066C` is exact: `0x01064C + 0x20 = 0x01066C`.
- `0x01061C`–`0x01063B` (WO90196) is a different 16-entry row, also outside the root.
- No explicit ROM axis is passed to either helper; both index grids are generated inside the helper
  (fixed-grid families, see §2). No axis object is invented for 0X1064C.
- Payload is not monotonic in isolation only because three leading entries precede a long plateau of
  `0x0100`; the row is non-decreasing (0, 0x72, 0xE4, then 0x100 × 13). No units, names or scaling
  are assigned.

## 2. Helper geometry (reused prior completed findings, re-verified here)

- `sub_22E7C` (entry `0x022E7C`): `R4` = data pointer, `R5` = uint16 query, **16-point implicit grid,
  step 0x1000** (`0x0000, 0x1000 … 0xF000`). Gate `0x022E80` `cmp/hs 0xF000` → if `R5 >= 0xF000`
  branch to `locret_22E8A`, whose delay slot `mov.w @(0x1E,r4),r0` (`0x022E8C`) returns the **last**
  cell. Otherwise `jmp @r6` (`0x022E86`) → `loc_234EC`, 12 × (`shlr r5` / `rotcr r3`), `swap.w r3`,
  word path at `0x023524`/`0x023528`, tail-jump `sub_231C8`.
- `sub_22E60` (entry `0x022E60`): same shape, **8-point implicit grid, step 0x2000**, gate
  `cmp/hs 0xE000` (`0x022E64`) → `mov.w @(0x0E,r4),r0` (`0x022E70`) = last of 8 cells; else
  `jmp` (`0x022E6A`) → `loc_234E8` (13 shift pairs).
- `sub_231C8`: endpoint interpolation `A + ((B-A)*f)>>16` (A = `R4`, B = `R5`, f = 16-bit fraction).

Consequence used below: for a query `q = v<<8` with `v < 0x10`, `q < 0xF000`, entry index
`= q>>12 = 0` and fraction `= q & 0x0FFF = v*256`; for `q = v<<8` fed to the 8-point helper, entry
`= q>>13 = 0` and fraction `= v*256`. Both helpers therefore read **entries 0 and 1 only** at this
callsite.

## 3. Caller: `sub_44FDA` (resolver `func_ea 0x44FDC` = the `sts.l pr` prologue)

Entry `0x044FDA`, first instruction `mov.l r14,@-r15` (`0x044FDA`); `0x044FDC` `sts.l pr,@-r15` —
i.e. the resolver's `0x44FDC` is the second instruction of the routine, not a distinct function.
Sole caller: `0x04685E` `mov.l off_468FC,r3 ; h'44FDA` + `0x046860 jsr @r3` from `sub_46744`
(dispatcher block `0x044654`-style call list); no register arguments on entry.

GBR setup: `0x044FE2` `mov.w word_4506C,r0 ; h'FFFF84B4`, `0x044FE4` `ldc r0,gbr`. GBR is not reloaded
inside the routine (next label is `sub_45114`/`sub_45160`), so all `gbr`-relative operands below refer
to base `0xFFFF84B4`.

### 3.1 Path gate A — `0x044FF6`/`0x044FFA`

- `0x044FF6` `mov.b @(3,gbr),r0` → byte `0xFFFF84B7`.
- `0x044FF2` `mov.l off_45098,r4 ; h'8EA0`, `0x044FF8` `mov.b @r4,r6` → ROM `0x008EA0 = 0x23`.
- `0x044FFA cmp/hi r6,r0`; `0x044FFC bf/s loc_4504A` with delay slot `mov.b r2,@r15`
  (`mem[r15] := extu.b(byte[0xFFFF84B8])`, i.e. the index byte is staged on the stack at `0x044FFE`).

So the 0X1064C block is entered only when **`byte[0xFFFF84B7] <= ROM[0x8EA0] = 0x23`**. The other
branch (`0x045000`) writes a different output through `0xFFFF8625`/`0xFFFF85A8` and never reaches
`0x0450C8`.

### 3.2 Path gate B — `0x04504A`–`0x045056`

- `0x04504A/0x04504C` `mov.l off_4509C,r4 ; h'8413` + `mov.b @r4,r6` → ROM `0x008413 = 0x10`.
- `0x04504C` `mov.w @(0x44,gbr),r0` → word `0xFFFF84F8`; `0x045050 extu.w r0,r5`;
  `0x045054 cmp/ge r6,r5`; `0x045056 bf loc_450A0`.

Block entered only when **`word[0xFFFF84F8] < 0x10`** (0…15). For `word[0xFFFF84F8] >= 16` control
goes to `0x045058`, which uses `0xFFFF1054+0x29E` (`mov.w @(r0,r7)` at `0x04505C`) and `mul.l r2,r5`
(`0x045062`) → `loc_450EE` without any table read: **0X1064C is not read on that branch**.

### 3.3 Arguments

- First helper, `0x0450A6`–`0x0450AE`: `R4 = h'1063C` (`0x0450A2 mov.l off_45268,r14 ; h'1063C`,
  `0x0450AA mov r14,r4`), `R5 = extu.b(byte[0xFFFF84B8]) << 8` (`0x0450A0` `mov.b @(4,gbr),r0` →
  `0xFFFF84B8`, `0x0450A4 extu.b`, `0x0450A8 shll8`, delay slot `0x0450AE extu.w r5,r5`);
  `0x0450AC jsr @r6 ; sub_22E60`. Return stored at `0x0450B0` `mov.w r0,@(4,r15)`.
- Root arguments, `0x0450C2`–`0x0450CA`: `0x0450C4 add #0x10,r14` → `R4 = 0x01064C`
  (`0x01063C + 0x10`), `R5 = min(0xFFFF, word[0xFFFF84F8] << 8)` (`0x0450B2 mov #0xFFFF,r5`;
  `0x0450B4` `mov.w @(0x44,gbr),r0`; `0x0450B8 extu.w`; `0x0450BA shll8 r2`;
  `0x0450BC cmp/hi r5,r2`; `0x0450BE bt loc_450C2`; `0x0450C0 mov r2,r5`; `0x0450C6 extu.w r5,r5`);
  `0x0450C8 jsr @r6 ; sub_22E7C` with delay slot `0x0450CA mov r14,r4`.

This is the resolver's claimed call `0x450C8 / caller 0x44FDC / helper 0x22E7C`, confirmed at the
instruction level. The two resolver pre-reads (`0x450A0` → `0xFFFF84B8` `b`, `0x450B4` →
`0xFFFF84F8` `w`) are confirmed; both are **RAM reads**, not pointer literals.

### 3.4 Post-call combination

- `0x0450CC extu.w r0,r5` — root result.
- `0x0450CE` `mov.w @(4,r15),r0`, `0x0450D0 extu.w r0,r6` — first-helper result.
- `0x0450D2 cmp/gt r6,r5`; `0x0450D4 bt loc_450D8`; `0x0450D6 mov r5,r6` → **`R6 = max(root,
  0xFFFF84B8-indexed 0x01063C lookup)`** (the 8-point helper result is a floor).
- `0x0450D8` `mov.l off_45274,r7 ; h'FFFF1054`; `0x0450DC` `mov.w word_451B6,r0 ; h'29E`;
  `0x0450DE mov.b @r15,r2` (index byte); `0x0450E0 mov.w @(r0,r7),r4` → **word `0xFFFF12F2`**;
  `0x0450E2 extu.b r2,r2`; `0x0450E4 extu.w r4,r5`; `0x0450E6 mul.l r2,r5`;
  `0x0450E8 sts macl,r2`; `0x0450EA shlr8 r2`; `0x0450EC mul.l r2,r6`.
- `loc_450EE` (`0x0450EE`): `sts macl,r6`; `0x0450F2 shlr8`; `shlr2`×3 (`0x0450F4`–`0x0450F8`);
  `0x0450FA shlr`; `0x0450FC cmp/hi #0x7F,r6`; `0x0450FE bf/s loc_45104` with delay
  `0x045100 mov r6,r2`; `0x045102 mov #0x7F,r2` → **clamp to 0x7F**.
- `loc_45104` (`0x045104`): `mov.w word_451B8,r0 ; h'469`; `0x045106 mov.b r2,@(r0,r7)`.

**Result store:** byte `0xFFFF1054 + 0x469 = 0xFFFF14BD` (`0x045106`). Epilogue `0x045108`–`0x045112`
restores GBR/MACL/PR/R14 and `rts`.

### 3.5 Effective value at this callsite

With `v = byte[0xFFFF84B8]` (0…15 accepted):

- root lookup `sub_22E7C(0x1064C, v<<8)` = `0x0000 + (0x0072-0x0000)*(v*256)>>12` = `114*v/16`
  (truncating) → v=0…15 ⇒ 0, 7, 14, 21, 28, 35, 42, 49, 57, 64, 71, 78, 85, 92, 99, 106.
- first-helper `sub_22E60(0x1063C, v<<8)` reads entries 0/1 of the constant row → **0x0100 = 256**
  for every accepted `v` (row is constant over its whole extent, so the entry-0 interpolation cannot
  change it).
- `R6 = 256` for every accepted `v`; i.e. the root row never wins the `max` and the 0X1064C *value*
  is provably inert on this path. The root's contribution is its **presence**: it forces the
  `max` operands and therefore the 256 scale factor.
- `out = min(0x7F, ((word[0xFFFF12F2] * v)>>8) * 256 >> 15)` = `min(0x7F, ((W*v)>>8)>>7)`.
  With `W = 0x8000` (the `sub_44F04` default constant) this reduces to `out = v` for v ≤ 15.

Exact-match note: `sub_231C8` returns `A` when `f = 0`, so `v = 0` returns the raw first element
`0x0000` — no divide, no denominator path.

## 4. Branch coverage

| # | Condition | Instruction | Outcome for 0X1064C |
|---|-----------|-------------|---------------------|
| B1 | `byte[0xFFFF84B7] > ROM[0x8EA0]=0x23` | `0x044FFC bf/s` not taken | falls to `0x045000`; root never read |
| B2 | `word[0xFFFF84F8] >= ROM[0x8413]=0x10` | `0x045056 bf` not taken | `0x045058`; root never read |
| B3 | `R5 >= 0xF000` in `sub_22E7C` | `0x022E82 bt` | **unreachable here** (max `R5` = `0x0F00`) |
| B4 | `v = 0` (exact first cell) | `sub_231C8` f=0 | returns `0x0000` raw |
| B5 | `v = 1…15` | interpolation | returns `114*v/16` |
| B6 | `max` tie/override | `0x0450D2 cmp/gt` | first-helper 256 always ≥ root ⇒ `R6 = 256` |
| B7 | post-scale `> 0x7F` | `0x0450FC cmp/hi` | clamped to `0x7F` |

Bounded negative: `R5 >= 0xF000` (`0x0450B2`–`0x0450C0`) would need `word[0xFFFF84F8] >= 0xF0`,
but B2 already limits the block to `< 0x10`; the helper's last-cell short path is dead at this
callsite.

## 5. Consumers of the result byte `0xFFFF14BD`

Whole-ROM search: the only two references to offset `0x469` from `0xFFFF1054` are the stores at
`0x045106` and the read at `0x045150`. No symbolic label exists for the cell (it is `.res.b` data),
so a symbolic reader search is empty by construction; the `0x469`/`0x468` pairs below are the exact
bounded evidence.

1. **`sub_45114`** (entry `0x045114`, called from `sub_46744` via `0x046866`):
   - `0x045132 mov #0x1F,r0`; `0x045134 mov.b @(r0,r6),r5` with `r6 = 0xFFFF1000` → `0xFFFF101F`:
     if `== 1` or `== 2` (`0x045138`/`0x04513C`) → `loc_45154` (`0x045154`–`0x04558`) reads
     offset `0x468` = `0xFFFF14BC`.
   - else, when `byte[0xFFFF99F0] & 0x40` is set (`0x045120`–`0x045126`, `r2 != 0`) → `loc_4514C`
     reads offset `0x469` = **`0xFFFF14BD`** (`0x04514E`/`0x045150`).
   - else checks `byte[0xFFFF860B] & 8`: non-zero → `loc_4514C` (`0x469`); zero → `loc_45154`
     (`0x468`).
   - both branches then `0x04515A mov.b r0,@((byte_FFFF1D4C - h'FFFF1D12),gbr)` with
     `gbr = 0xFFFF1D12` (`0x045116`/`0x045118`) → **store to byte `0xFFFF1D4C`**.
2. **`0xFFFF1D4C` readers** (2): `0x05AB24` in `sub_5AAE8`-block and `0x05B222` in `sub_5B1F4`.
   Both compute `r13 = byte[0xFFFF1D3B] - byte[0xFFFF1D4C]` (`sub r0,r13`), clamp the signed delta
   to `0…0xFF`, then `jsr sub_22F28(0xE2ED, 0xDE6E, delta)` and combine the interpolation with
   `byte[0xFFFF1054 + 0x491]`. This delta is the **first meaningful downstream use** of the 0X1064C
   byte: it is used as a *previous-value* term (delay/slew stage), not as a named quantity.

Dead-store audit: `0xFFFF14BD` has no other writer, so the value seen by `sub_45114` is always the one
produced at `0x045106` on the same pass (single writer, single producer path). No clamp, saturation or
blend sits between the store and the two `0xFFFF1D4C` consumers other than the `0x468`/`0x469` select.

## 6. Producers

### 6.1 Index byte `0xFFFF84B8` (the root's query-scale/index operand)

- Reads: 37 functions (resolver census) plus the three in-routine reads at `0x044FE8`, `0x0450A0`.
  Confirmed in target: both in-routine reads are `mov.b @(4,gbr)` with `gbr = 0xFFFF84B4`.
- Writes: **no confirmed writer in the target image.** Resolver attributes a write to `sub_5C470`
  (row `"note: sub_5C474 also writes"`); the full body `0x05C470`–`0x05C582` was read and contains no
  store to `0xFFFF84B8` (its stores are `0xFFFF1054+0x4FA`, `+0x50A`, `+0x4F0`, `0xFFFF1D12+0x3C`).
  ⇒ **resolver attribution unconfirmed; bounded negative.**
- Resolver block copy `0x020ECC` (helper `0x2245C`, 7 bytes, `dst 0xFFFF84B4`, `src 0xFFFF84BB`)
  is the only resolver evidence of a producer for the struct base. Target shows `0x020ECC jsr @r11`
  with delay `mov #7,r0` and `R4 = R14+0x1A`, `R2 = R14+0x27`; the resolver's src/dst pair is
  therefore consistent in shape (7-byte copy into the `0xFFFF84Bx` block) but the exact source byte
  differs from the listing's `R14+0x27` arithmetic. Alias `0xFFFF84B8 <- 0xFFFF84BF` is preserved as
  **resolver-only**, not target-proven.
- `0xFFFF84BF` itself: no symbolic reference anywhere in the listing (cell is `.res.b`) ⇒ its writer
  is outside the bounded search. **Producer unresolved.**

### 6.2 Struct gate byte `0xFFFF84B7`

33 reader functions; no symbol; no confirmed writer. The comparison `<= 0x23` against ROM
`0x008EA0 = 0x23` is recorded as observed; the meaning of the byte is **unknown**, and no attempt is
made to name it. (Resolver alias text mentions `0xFFFF84C1`/`0xFFFF9B20` for the neighbouring
`0xFFFF84B7` group; resolver-only, not used.)

### 6.3 Query word `0xFFFF84F8` (2-state gate + root query source)

- Reads: exactly two — `0x04504C` (gate B) and `0x0450B4` (query build). No other reader in the image.
- Writes: none found by resolver census or by the bounded symbolic search; the alias chain
  `0xFFFF84F8 <- 0xFFFF8558 <- 0xFFFF85DA` is **resolver-only** (`0xFFFF8558`/`0xFFFF85DA` appear
  nowhere in the target code as labels or operands). ⇒ **producer unresolved.**
- The resolver's `index_joins` row maps this word to Mode 01 PID `0x0C` ("Engine speed (RPM)",
  `(256*A+B)/4`) through that same alias chain. Because the alias chain is not target-proven and the
  resolver row carries `is_target_proof=false`, **no RPM identity, unit or SAE formula is imported**.
  The word is recorded only as an unproven 0…15-bounded selector/gate value.

### 6.4 Scale word `0xFFFF12F2` (`0xFFFF1054 + 0x29E`)

- Observed writers: `sub_44F04`
  - `0x04505E` (branch `loc_44F58`) `mov.w r2,@(r0,r6)` with `r6 = 0xFFFF1054`, `r0 = 0x29E`, where
    `r2` is either the ROM constant `0xFFFF8000` (`0x044F56 mov.w word_45064,r2 ; h'FFFF8000`) or
    the ROM word at `0x0094F0 = 0x5555` loaded at `0x044F42` (`mov.w @r6,r2`, `r6 = h'94F0`).
    Gate for the `0x94F0` branch: `byte[0xFFFF84B7] > byte[0xFFFFAE3B]-5` and
    `byte[0xFFFFA3A8] >= byte[0x8ABC]` (`0x044F34`–`0x044F3C`).
  - `0x044FCC` `mov.w r6,@(r0,r3)` — clamped write `min(byte[0xFFFF8626], …)` style path
    (`0x044FC2`–`0x044FCC`).
- Other observed writers of the same cell (offset `0x29E` from `0xFFFF1054`): `0x025DDE`, `0x025E06`,
  `0x0271FE` (all `mov.w rX,@(r0,rY)` with `r0 = 0x29E`), and `0x02627A` copies it into `+0x2A0`.
  These are additional producers; the cell is shared and **not dedicated** to this root.
- Therefore `W` is a multi-writer shared word; the `0x8000` default makes `out = v`, but that is a
  conditional numeric coincidence, not a semantic assignment.

### 6.5 `0xFFFF1D4C` (result consumer cell)

Single writer (`0x04515A`), two readers (`0x05AB24`, `0x05B222`) — a classic
current/previous delta cell. No unit, name or channel identity is assigned.

## 7. Unresolved boundary (explicit)

1. Producer of `byte[0xFFFF84B8]` (root index) — not found in bounded writer search; resolver claim
   for `sub_5C470` unconfirmed.
2. Producer of `word[0xFFFF84F8]` (gate + query) — no writer, no target-visible alias chain.
3. Meaning of gate bytes `0xFFFF84B7` (33 readers) and constants `ROM[0x8413]=0x10`,
   `ROM[0x8EA0]=0x23`.
4. Which of the multiple `0xFFFF12F2` writers is live at the `0x046860` dispatch tick.
5. Physical units, channel identity, and any OBD/PID or CAN origin for the three cells above.
   The resolver's PID `0x0C` join is explicitly **not** adopted.
6. Ordering between the `0x045106` store and the `0x045150` read is not proven by static order alone
   (both are in different routines of the same `sub_46744` dispatch block).
7. No 2-D structure: the root is a value row with an implicit grid; the adjacent `0x01063C` row is a
   separate root. The resolver's `2D_IMPL` label is retained only as its own classification.

## 8. Coverage statement

- Table: full 32-byte extent read, hashed, indexed; boundaries at `0x01064C` and `0x01066C` verified.
- Caller: full routine `0x044FDA`–`0x045112` read; all 4 branch sites resolved; both helper calls
  resolved; every register argument traced to its load.
- Helpers: gates, grid steps, last-cell paths and interpolation convention re-verified from target
  code (`0x022E60`–`0x022E8E`, `loc_234E8`/`loc_234EC`, `sub_231C8`).
- Result: single store, exact clamp, both consumers, and the second-order delta consumers traced.
- Producers: bounded searches performed (symbolic label search whole-ROM, resolver function census
  `1183` functions, alias and block-copy tables). Negative results are listed in §7 rather than
  filled by inference.
- No donor semantics, scaling transfer, XML/A2L edits or physical-unit claims were introduced.
