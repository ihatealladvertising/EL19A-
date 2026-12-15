# WO90198 — Trace 0X108B4 (VERSA f501.bin, SH7058, big-endian, 1 MiB)

**Target:** `VERSA f501.bin` / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`
**Root:** 0X108B4 — `RAW_0x108B4_2D_IMPL_uint16_16x1` [RAW]; status retained **RAW/provisional**.
**Mode:** RECORD_ONLY. No ROM, LST, XML, A2L, findings or scanner/tool edits.

Resolver rows (`EVIDENCE/EL19A_SEMANTIC_CONTEXT_V3_AXIS_JOIN_V1.json`, `is_target_proof=false`) were
used only as search coordinates. Every claim marked *observed* was re-derived from target code/data.
Claims only the resolver supports are labelled **resolver-only**.

---

## 1. Table revalidation

`0X108B4` = 16 × uint16 big-endian, extent `0x0108B4`–`0x0108D3`, 32 bytes.
Payload `1900 1900 1900 1900 1900 1900 1E46 1E46 1E46 1E46 1E46 1E46 1E46 1E46 1E46 1E46`
SHA-256 `b8b53b31f1bde481f28ad768a54bc8d88008c98f2738156dc2717a4bec26472d`.

| idx | ROM | value |
|-----|-----|-------|
| 0–5 | 0x0108B4–0x0108BE | 0x1900 |
| 6–15 | 0x0108C0–0x0108D2 | 0x1E46 |

Observed structural notes:

- Two constant blocks with **one step at the 5→6 boundary**; the row is non-decreasing and has no
  internal ramp other than that step.
- Boundaries: `0x0108B4` starts the row; `0x0108D4` starts the next, unrelated 16-entry row
  (`01CA 01CA 030E 03F6 04EE 059F 0622 06A5 00C8 05D8 0893 0A23 0A23 …`), so the root is exactly 32
  bytes. The preceding row ends at `0x0108B3` (`… 0008 0020 0050 0064 0064 0064 0064`).
- No ROM axis pointer is passed to the helper (fixed-grid family, §2), so no axis object is invented.
- No units, names or scaling are assigned; the two constants are recorded as raw values only.

## 2. Helper geometry (reused prior completed findings, re-verified here)

`sub_22E7C` (entry `0x022E7C`): `R4` = data pointer, `R5` = uint16 query, **16-point implicit grid,
step 0x1000**. Gate `0x022E80 cmp/hs 0xF000,r5`; `R5 >= 0xF000` branches to `locret_22E8A` whose
delay slot `mov.w @(0x1E,r4),r0` (`0x022E8C`) returns the last cell. Otherwise `0x022E86 jmp @r6` →
`loc_234EC` → word path `0x023524`/`0x023528` → tail-jump `sub_231C8`
(`A + ((B-A)*f)>>16`, A=`R4`, B=`R5`, f = 16-bit fraction).

Consequence: for `q = b<<8` the entry index is `q>>12 = b>>4` and the fraction is
`(q & 0x0FFF) = (b & 0x0F)<<8`. All 16 cells are reachable by the 8-bit query; a value is
interpolated only for `b` in `0x50…0x5F` (between cell 5 and cell 6).

## 3. Caller: `sub_5B5AC` (resolver `caller 0x5B5B8` = the `sts.l pr` prologue)

Entry `0x05B5AC` (`mov.l r8,@-r15`); `0x05B5B8 sts.l pr,@-r15` is the 6th instruction, not a
distinct routine. The routine takes no register arguments.

Argument setup (observed):

- `0x05B5BC mov.w word_5B6BA,r6 ; h'FFFF859C` — struct base.
- `0x05B5BE mov.l off_5B6F4,r4 ; h'108B4` — **data pointer literal** (the only pointer, no axis).
- `0x05B5C0 mov.b @(0x0D,r6),r0` → **byte `0xFFFF85A9`** (`0xFFFF859C + 0x0D`). Resolver pre-read
  `0x5B5C0` → `0xFFFF85A9` `b` confirmed; it is a RAM read, not a pointer literal.
- `0x05B5C4 extu.b r0,r5`; `0x05B5C8 shll8 r5`; `0x05B5D0 extu.w r5,r5` (delay slot of the call).
- `0x05B5C6 mov.l off_5B6D0,r12 ; h'FFFF1054`; `0x05B5CA mov.l off_5B6FC,r8 ; h'FFFF1D12`;
  `0x05B5CC mov.w word_5B6BC,r10 ; h'7FFF` (clamp constant).
- `0x05B5C2 mov.l off_5B6F8,r2 ; h'22E7C`; `0x05B5CE jsr @r2 ; sub_22E7C`.

So `R5 = b<<8` with `b = byte[0xFFFF85A9]`, always `< 0xF000` for `b <= 0xFF` (`0xFF00`): the
helper's `0x022E8C` last-cell path is **dead** at this callsite.

## 4. Post-call: two-stage use of the table value

### 4.1 The table value is a filter coefficient

`0x05B5D2 extu.w r0,r2` (table result, 0x1900/0x1E46 or interpolation between),
`0x05B5D4 mov.w word_5B6BE,r0 ; h'2CA'`, `0x05B5D6 mov.w r2,@(r0,r12)` → word **`0xFFFF131E`**
(`0xFFFF1054 + 0x2CA`). This is the catalog dest `FFFF131E:w@5B5D6`.

Then, in the same pass (all observed):

- `0x05B5D8`–`0x05B5E0`: `r5 = extu.w(word[0xFFFF1D12+0x3C])` = `0xFFFF1D4E`,
  `r6 = extu.w(word[0xFFFF1D12+0x42])` = `0xFFFF1D54`.
- `0x05B5E2 mov.w word_5B6C0,r0 ; h'5EC'`; `0x05B5E6 mov.w @(r0,r12),r4` → word **`0xFFFF1640`**;
  `0x05B5E8 add r5,r4`; `0x05B5EA add r6,r4` → `x = word[0xFFFF1640] + word[0xFFFF1D4E] +
  word[0xFFFF1D54]`.
- `0x05B5EC cmp/gt r10,r4`; `0x05B5F0 mov r10,r4` → clamp `x <= 0x7FFF`; `0x05B5F2 exts.w r4,r4`.
- `0x05B5F4 mov.w word_5B6C2,r0 ; h'5CC'`; `0x05B5FC mov.w @(r0,r12),r7` → word **`0xFFFF1620`**
  (previous state `y`).
- `0x05B5F6 mul.l r2,r4` → `a*x`; `0x05B5F8 mov r2,r5`; `0x05B5FA mov #1,r2`; `0x05B5FE shll16 r2` →
  `0x10000`; `0x05B600 sub r5,r2` → `0x10000 - a`; `0x05B604 mul.l r2,r7` → `(0x10000-a)*y`;
  `0x05B606 sts macl,r2`; `0x05B608 add r2,r6`; `0x05B60A swap.w r6,r2`; `0x05B60C exts.w r2,r2`;
  `0x05B60E exts.w r2,r13`.

So `y_new = (a*x + (0x10000 - a)*y_prev) >> 16` with `a` = the 0X108B4 value used as a **16-bit
fraction** of `0x10000` (0x1900/0x10000 ≈ 0.0977, 0x1E46/0x10000 ≈ 0.1182). This is a first-order
recursive filter whose coefficient *is* the root's value.

### 4.2 State update and anti-stall

```
0x05B610 cmp/ge r4,r13           ; T when y_new >= x
0x05B612 bt/s loc_5B61E
0x05B614 mov.w r13,@(0x5CC,r12)  ; delay slot: always store y_new -> 0xFFFF1620
0x05B616 cmp/eq r7,r13           ; y_new == y_prev ?
0x05B618 bf loc_5B61E
0x05B61A add #1,r13
0x05B61C mov.w r13,@(0x5CC,r12)  ; 0xFFFF1620 := y_new+1
```

Observed: the delay slot executes unconditionally, so `0xFFFF1620 := y_new`; when `y_new == y_prev`
and `y_new < x` the state is incremented by 1 — a minimum one-LSB rise per call (anti-stall). No
downward enforcement exists on that branch.

### 4.3 Sample selection, history ring, published outputs

- `0x05B61E mov.l off_5B700,r11 ; h'FFFF1D99`; `0x05B620 mov #0x86,r0`; `extu.b`; `0x05B624
  mov.b @(r0,r11),r7` → byte `0xFFFF1E1F`; `0x05B628 tst #0x20,r0`.
  When bit 0x20 is set: `0x05B62C`–`0x05B644` write `r13` into **10 consecutive words starting
  `0xFFFF165C`** (`0x05B62E word_5B6C4 = h'608'`, `0x608 + 0xFFFF1054 = 0xFFFF165C`, loop r5 = 0…9,
  `mov.w r13,@(2*r5 + 0xFFFF165C)`), then `0x05B646`–`0x05B64E` set bit 0x20 again at `0xFFFF1E1F`.
  This is a bulk re-seed of the history ring, not a single-sample push.
- `0x05B650 mov.l off_5B704,r2 ; h'8E16`; `mov.b @r2,r6` → **ROM byte `0x008E16`** = sample-delay
  selector. If 0: `r6 = r13` (current). If `n != 0`: `i = min(9, n-1)` is used to read
  `word[0xFFFF165C + 2*i]` (`0x05B670`–`0x05B67A`), i.e. a delayed sample from the ring.
- `0x05B67C mov.w word_5B6C4,r14 ; h'608'`; `0x05B680 mov.w word_5B6C6,r0 ; h'5CE'`;
  `0x05B686 mov.w r6,@(r0,r12)` → word **`0xFFFF1622`** (selected output).
- `0x05B67C`–`0x05B6A4`: ring rotation — `r7 = 0xFFFF165C - 2`, r4 from 9 down to 1,
  `r5 = word[2*r4 + 0xFFFF165A]`, then `mov.w r5,@(2*r4 + 0xFFFF165C)` (each element moves one slot
  up), terminating with `cmp/pl`/`bt/s`; then `0x05B6A6`–`0x05B6AA` write `r13` at `0xFFFF165C`
  (newest). Net effect: 10-word shift register `0xFFFF165C`–`0xFFFF166E`, newest at `0xFFFF165C`.
- `0x05B6A8 mov.l off_5B708,r2 ; h'8405`; `0x05B6AC mov.b @r2,r0`; `0x05B6AE tst #0x20,r0`.
  If **`byte[0x008405] & 0x20` is set** → `0x05B6B2/0x05B6B4 mov #5,r0; shll8` → `r7 = word
  [0xFFFF1054+0x500] = 0xFFFF1554`; else → `0x05B70C` `r7 = word[0xFFFF1622]`.
- `0x05B710 mov.l off_5B94C,r2 ; h'FFFF2150`; `0x05B712 mov.w word_5B836,r0 ; h'A5C'`;
  `0x05B714 mov.w r7,@(r0,r2)` → word **`0xFFFF2BAC`** (`0xFFFF2150 + 0xA5C`).
- `0x05B716`–`0x05B75C`: when `word[0xFFFF1054+0x5F2] != 0x7FFF`, computes
  `(r7 * (word[0xFFFF1D4E] + word[0xFFFF1D54] + word[0xFFFF1054+0x5F2]))` via `sub_21AC0`, clamps the
  result to a signed byte (`cmp/gt #0xFF` then `cmp/pl`), and finally `0x05B75C mov.w
  word_5B83A,r0 ; h'49A'` + `0x05B75E mov.b r2,@(r0,r12)` → byte **`0xFFFF14EE`**.
- Note the `0x05B71A cmp/eq r10,r4` (`r4 = word[0xFFFF1054+0x5F2]`) path: when it equals `0x7FFF`,
  `0x05B75A mov #0xFF,r2` seeds the byte without the multiply.

### 4.4 Effective values (numeric)

`b = byte[0xFFFF85A9]`:

| b | cells used | result `a` |
|---|---|---|
| 0x00–0x4F (idx 0–4) | 0x1900 ↔ 0x1900 | 0x1900 |
| 0x50–0x5F (idx 5→6) | interpolation | `0x1900 + 0x546*(b&0xF)*256/4096` → 0x1900…0x1DF1 |
| 0x60–0xFF (idx 6–15) | 0x1E46 ↔ 0x1E46 | 0x1E46 |

Because the row is piecewise constant, the filter has exactly **two coefficient states** (plus the
16-value ramp between them). No unit or physical meaning is attached.

## 5. Consumers of `0xFFFF131E`

Symbolic search for `0xFFFF131E` is empty (cell is `.res.b`), so the bounded search used the
`0x2CA`/`0x31E` offset forms against every base register:

- **Same cell (`base 0xFFFF1054`)**: store `0x05B5D6` (this root), **second store `0x046998`
  `mov.w r2,@(0x31E,r6)` with `r6 = off_46B88 = h'FFFF1054`**, and reads `0x046A50`, `0x046B02`,
  `0x046B34` (`mov.w @(0x31E,r5/r4/r3)`), all inside `sub_46744` (entry `0x046744`).
  `0x046992`–`0x046998` load `r2 = word[0xFFFF859C+0x10]` and store it to `0xFFFF131E`; the readers
  then form `word[0xFFFF859C+0x10] - word[0xFFFF131E]` (`0x046B02`–`0x046B06`) and compare it with
  `byte[0xFFFF1054+0x1C0]`-derived values.
- **Offset collision, NOT the same cell**: `h'2CA` at `0x09E60E` and `0x09E75C` uses base
  `0xFFFF2150` → `0xFFFF241A`. `h'5CC`/`h'5CE`/`h'608` at `0x08E1B8`, `0x08FA40`, `0x08FFCE`,
  `0x0A3D88`, `0x0A4FC2`, `0x096264`, `0x09654A` use bases `0xFFFF2150`, `r9`, `r11`, `r10`, `r14`
  and are likewise different cells. Offset equality is not cell equality.

Consequence (recorded, not resolved): `0xFFFF131E` is a **shared cell with two writers**, and the
memory-backed readers in `sub_46744` see the `0x046998` producer, not the `0x05B5D6` coefficient.
The coefficient itself is consumed **in-register** at `0x05B5F6` in the same pass. Store-to-read
ordering between the two writers is not proven by static order.

## 6. Producers

### 6.1 Query byte `0xFFFF85A9` (`0xFFFF859C + 0x0D`)

- 79 reader functions in the resolver census; the LST shows 39 `mov.b`/`mov.x @(0x0D,...)`-family
  sites against a `0xFFFF859C` base (e.g. `0x0A3D88`-family paths, `0x044C04` in `sub_44BEE`,
  `sub_44C60`, `sub_44CAE`, and this routine).
- **No writer found.** Resolver census: 0 functions write `0xFFFF85A9`. Bounded LST search of every
  `+0x0D` byte store against a candidate base found only `0x29DB0` (`base 0xFFFF3A66`) and
  `0x344FA`-family (`base 0xFFFF85C4`), neither of which is `0xFFFF859C`.
  ⇒ **producer unresolved; bounded negative recorded.**
- The resolver alias `0xFFFF85A9 <- 0xFFFF85D1` is **rejected as an offset coincidence**: both cells
  sit at `+0x0D` of *different* bases (`0xFFFF859C` vs `0xFFFF85C4`). `0xFFFF85D1` is written only by
  `0x344FA`, which maintains a *word* IIR pair at `0xFFFF85C6`/`0xFFFF85C8` and stores
  `0xFFFF85D0`/`0xFFFF85D1`/`0xFFFF85D2` from that word (high/low bytes) — no instruction copies
  `0xFFFF85D1` into `0xFFFF85A9`. No shared-reader grouping is inferred across the two bases.
- The existing header findings in the pinned LST (offsets `+0x08`, `+0x0D`, `+0x16` of `0xFFFF859C`
  are distinct fields with unresolved producers) are consistent with this result and are not
  contradicted.

### 6.2 Inputs of the filter sum

`word[0xFFFF1640]` (offset `0x5EC`), `word[0xFFFF1D4E]` (`0xFFFF1D12+0x3C`) and
`word[0xFFFF1D54]` (`0xFFFF1D12+0x42`) have no symbolic writers in the bounded search (offset forms
elsewhere use different bases). Their producers remain **unresolved**.

### 6.3 Selector constants

- `byte[0x008E16]` — ROM sample-delay selector (0 ⇒ current sample, `n` ⇒ ring index `min(9,n-1)`).
- `byte[0x008405] & 0x20` — ROM selector between `word[0xFFFF1622]` and `word[0xFFFF1554]`.
- `word[0xFFFF1054+0x5F2] == 0x7FFF` — bypass of the final scaling multiply.
- `byte[0xFFFF1E1F] & 0x20` — ring re-seed pulse, set by this routine at `0x05B64E`.

## 7. Scheduling context

`sub_5B5AC` is called from `loc_5BE56` inside `sub_5BD7C` at `0x05BE5E` (`bsr sub_5B5AC`, after
`0x05BE5A` sets `gbr = 0x008CCC`). `loc_5BE56` is itself an entry in the task pointer table at
`0x00021980` (`… loc_5BE56, locret_5A01C, loc_5EF00, …`), so the root is evaluated by a scheduled
task, not by a call from the `sub_46744` block that reads its stored cell.

## 8. Unresolved boundary (explicit)

1. Producer of `byte[0xFFFF85A9]` (the only query input) — unresolved; resolver `0xFFFF85D1` alias
   rejected.
2. Producers of `word[0xFFFF1640]`, `word[0xFFFF1D4E]`, `word[0xFFFF1D54]` — unresolved.
3. Ordering/priority between the two writers of `0xFFFF131E` (`0x05B5D6`, `0x046998`).
4. Meaning and unit of the coefficient values `0x1900`/`0x1E46`; the 0…0x7FFF clamp (`0x05B5EC`)
   and the 16-bit fraction interpretation are recorded as arithmetic only, not as a calibration.
5. Readers of `word[0xFFFF2BAC]` (`0xFFFF2150+0xA5C`) and `byte[0xFFFF14EE]` (`0x49A`): none found
   under the bounded search (all other `h'A5C`/`h'49A` sites use different bases) ⇒ possible
   write-only outputs at pinned ROM, recorded as bounded negatives.
6. `0xFFFF1D4E`/`0xFFFF1D54` reuse between the `gbr = 0xFFFF1D12` struct and other paths is not
   established; no semantic propagation across roots.
7. The resolver's `2D_IMPL` label is retained only as that classification; the root is one 16-entry
   value row with an implicit grid and no ROM axis.

## 9. Coverage statement

- Table: full 32-byte extent read, hashed, both boundary rows inspected, all 16 cells reachable.
- Caller: full routine `0x05B5AC`–`0x05B770` read; every register argument traced to its load; the
  sole callsite confirmed instruction-exact (including both delay slots).
- Helper: gate, grid step, last-cell path and interpolation convention re-verified from target code;
  last-cell path proven dead for an 8-bit query.
- Result: both in-pass uses (coefficient, state filter), all five output stores/rotations, all three
  branch sites (`0x05B612`, `0x05B618`, `0x05B6AE`) and the bypass path `0x05B75A` recorded.
- Consumers: bounded offset-form search over every base for `0x2CA`, `0x31E`, `0x5CC`, `0x5CE`,
  `0x608`, `0xA5C`, `0x49A`, `0x5EC`; same-cell and collision cases separated explicitly.
- Producers: resolver function census (1183 functions) plus LST writer search; negatives listed in §8.
- No donor semantics, scaling transfer, unit/name claims, XML or A2L changes were introduced.
