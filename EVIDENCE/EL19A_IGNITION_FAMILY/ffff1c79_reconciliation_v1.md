# FFFF1C79 reconciliation — one store, two gated feeds; not the WO90063 staged bytes

**Work order:** WO90076
**Status:** complete (investigation)
**Owner:** aistudio-sh705x-worker2-wo90076
**Date:** 2026-12-05
**Scope:** static reconciliation of `FFFF1C79`, its source word `FFFF10F8`, and its consumers against the WO90063 raw-UBYTE staged-byte trace. No Findings, XML, scanner or calibration-definition edits were made.

## 0. Verdict

`FFFF1C79` has exactly **one writer** (`0x42C14` in `loc_42994`) and exactly **two readers** (`0x46358` in `sub_4619C`, `0x46BF6` in `calculate_bounded_correction_1088`). It is **not** downstream of the WO90063 staged bytes `FFFF1324`/`FFFF1325`; it is fed by fresh `sub_22CB8` lookups of the same two placements `0x9C2E`/`0x9DAE`.

The single writer `0x42C14` sits on a **shared tail** entered at `0x42BF8`, and that tail is reached by **two different gated computations**:

1. **Differential feed** — reached only when `FFFF1D7F.bit7 = 1` **and** `FFFF1D82.bit5 = 0`. It computes `word[0xFFFF10F8] + 256·((v_9C2E & 0x7F) − (v_9DAE & 0x7F))`.
2. **Limiter feed** — reached otherwise (`FFFF1D82.bit5 = 1` **or** `FFFF1D7F.bit7 = 0`). It is a negative-only step/clamp that limits `word[0xFFFF10F8]` toward `word[0xFFFF1028+0xC]` and floors the magnitude with the staged byte `FFFF1C8A`; for positive targets it writes `0`.

Because the two 256-byte payloads at `0x9C2E`/`0x9DAE` are **byte-identical (0/256 differing)** and both calls pass identical axes and identical queries, the differential term is identically zero **on the differential feed**, so **only on that feed** `FFFF1C79` reduces to the signed high byte of `FFFF10F8`. FND-000003's numerical statement is therefore correct for the differential feed only; it is **not** a general property of `FFFF1C79`, and the limiter feed can produce `0` or a clamped magnitude instead. WO90063's raw-UBYTE / no-degree conclusion is untouched.

## 1. Pinned inputs and verification

| Item | Value | Result |
|---|---|---|
| ROM | `VERSA f501.bin` | size 1,048,576 B; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` — matches WO pin |
| Listing | Stage-16 `.lst` | size 27,045,080 B; SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549` — matches WO pin |
| Payload `0x9C2E` vs `0x9DAE`, 256 B | direct ROM compare | **0 differing bytes** |
| Constant `word[0x09056]` | ROM big-endian read | `0x000D` = 13 |
| Constant `word[0x0923A]` (`dword_9238+2`) | ROM big-endian read | `0x0500` = 1280 |
| `IVECT1` | listing symbol at `0x00000000` | `0` (so `mov #IVECT1,r2` writes `0`) |
| WO90063 report / trace | blobs `c2bd3867`, `eadefb0d` | match WO pins |
| FND-000003 / FND-000032 / REC-000041 | blobs `3c851ce2`, `1b9e1b7e`, `c7c2bc3e` | match WO pins |

Endianness note: the Stage-16 listing is SH-2 big-endian; a first little-endian read of `0x923A` was discarded. The verified value is `0x0500`.

## 2. Complete writer/reader enumeration

### 2.1 `FFFF1C79` (byte at `FFFF1C78 + 1`)

| Kind | PC | Function | Instruction | Width | Feed |
|---|---|---|---|---|---|
| write | `0x42C14` | `loc_42994` | `mov.b r0, @(1,r8)` with `r8 = 0xFFFF1C78` | byte | common tail; value from differential **or** limiter feed (§3) |
| read | `0x46358` | `sub_4619C` | `mov.b @(1,r4), r0` with `r4 = 0xFFFF1C78` | byte, sign-extended | reached unconditionally on its caller path |
| read | `0x46BF6` | `calculate_bounded_correction_1088` | `mov.b @(1,r6), r0` with `r6 = 0xFFFF1C78` | byte, sign-extended | reached unconditionally on its caller path |

No other materialisation of the byte was found. Checks performed: all `@(1,rN)` accesses with register value resolved to `0xFFFF1C78`; all symbolic `byte_FFFF1C79` forms; all `@(1,gbr)` in functions that set `GBR = 0xFFFF1C78`; all word accesses to the `FFFF1C78` struct (offsets used are `0x14/0x24/0x26/0x36/0x4E`, never `0` or `1`, so no word load covers `FFFF1C79`). The only `.res.b`-style declaration is `FFFF1C79: .res.b 1`.

### 2.2 Companion word `FFFF100A` (`0xFFFF1000 + 0xA`)

| Kind | PC | Function | Instruction | Feed |
|---|---|---|---|---|
| write | `0x42C04` | `loc_42994` | `mov.w r0, @(h'A,r14)` with `r14 = 0xFFFF1000` (delay slot of `bt/s` at `0x42C02`) | low 16 bits of the same selected `r2` as `FFFF1C79` |
| read | — | — | **none** | no static reader anywhere in the image |

### 2.3 Base word `FFFF10F8` (`0xFFFF1054 + 0xA4`) — source of the sum

Enumerated for completeness; its own upstream semantics are out of scope.

| Kind | PC | Instruction | Value written/read |
|---|---|---|---|
| write | `0x42B2A` | `mov.w r2, @(r0,r3)` (`r3=FFFF1054`, `r0=0xA4`) | `clamp(word[FFFF1028+0xC] + 13, -32768, 32767)` |
| write | `0x42F08` | same form | `word[FFFF1028+6]` |
| write | `0x42F1A` | same form | `word[FFFF1028+8]` |
| write | `0x42F32` | same form | `word[FFFF1028+0xA]` |
| write | `0x42F40` | same form | `0` |
| write | `0x42F52` | same form | `byte[0x821F] << 8` |
| read | `0x42BF2` | `mov.w @(r0,r3), r2` | differential feed addend |
| read | `0x42F72` | `mov.w @(r0,r3), r7` | limiter feed (`0x42F66`) |

`42B2A` is the default writer; the five alternate writers at `0x42F08`–`0x42F52` are selected by the earlier gate cascade (`0x42AB2`–`0x42F56`) and each `bra loc_42B2C` back into the lookup block, so all of them complete at the same `0x42B2C` entry.

## 3. Producer / branch structure at `loc_42994` (exact, re-verified)

`GBR = 0xFFFF1D7C` for the whole function (`mov.l off_42C20,r0 ; ldc r0,gbr` at `0x429A8`/`0x429AA`; restored at `0x42E34`). Therefore `@(3,gbr) = 0xFFFF1D7F`, `@(6,gbr) = 0xFFFF1D82`.

**Gate 1 — `0x42B86`:** `mov.b @((byte_FFFF1D7F - h'FFFF1D7C),gbr),r0`, `tst #0x80,r0`; `bt 0x42B90` (bit clear) / `bra 0x42F58` (bit set).

**Correction to the prior annotation:** `0x42F58` does **not** skip the paired lookups. It loads `byte[0xE1B7 + r13]` into `FFFF1C8A` at `0x42F64` (delay slot of `bra loc_42B9C` at `0x42F62`) and **re-enters the lookup block at `0x42B9C`**. The bit-clear path instead loads `byte[0xE19C + r13]` into `FFFF1C8A` at `0x42B9A`. Gate 1 therefore only selects which ROM table fills `FFFF1C8A` (base `0xE1B7` vs `0xE19C`); both paths run both lookups.

**Lookups (same axes and queries for both):**
- `0x42BB2`: `jsr sub_22CB8`, map `r4 = 0x9C2E`, `r5 = 0xE4BC`, `r6 = 0xE4AC`, column query `byte[0xFFFF849A]`, row query `word[0xFFFF85B2]`. Return `r0`; `and #0x7F` at `0x42BB6`; retained in `r13` at `0x42BBA`.
- `0x42BC8`: `jsr sub_22CB8`, map `r4 = 0x9DAE`, same axes and same reloaded queries. Return `r0`; `and #0x7F` at `0x42BCC`; stored to `@(0xC,r15)` at `0x42BCE`.

**Gate 2 — `0x42BD0`/`0x42BD2`:** `mov.b @(6,gbr),r0` (`FFFF1D82`); `tst #0x20,r0`; `bt 0x42BDA` (bit clear) / `bra 0x42F66` (bit set). → limiter feed if **`FFFF1D82.bit5 = 1`**.

**Gate 3 — `0x42BDA`/`0x42BDC`:** `mov.b @(3,gbr),r0` (`FFFF1D7F`); `tst #0x80,r0`; `bf 0x42BE4` (bit set) / `bra 0x42F66` (bit clear). → limiter feed if **`FFFF1D7F.bit7 = 0`**.

So the **differential feed** (`0x42BE4`–`0x42BF6`) is reached exactly when `FFFF1D7F.bit7 = 1` **and** `FFFF1D82.bit5 = 0`; the **limiter feed** is taken when `FFFF1D82.bit5 = 1` or `FFFF1D7F.bit7 = 0`.

**Post-pass status write — important.** After `0x42C14`, control always continues at `0x42C16` and reaches `0x42CA0`, where `mov.b r0, @(6,gbr)` writes `FFFF1D82` (GBR is still `0xFFFF1D7C`; it is restored only at `0x42E34`). The value written sets `FFFF1D82.bit5` equal to `FFFF1D7F.bit7`: the `bit7 = 1` path (`0x42C8E` → `0x42FBC`, `or #0x20`) sets bit 5, and the `bit7 = 0` path (`0x42C92`, `and #0xDF`) clears bit 5. Therefore, if `FFFF1D7F.bit7` is stable across executions (no writer to `FFFF1D7F` was resolved in this analysis; external writes via other `0xFFFF1D7C`-based pointers are not excluded), `FFFF1D82.bit5` carries the previous pass's `bit7`, and the differential feed (`bit7 = 1`, `bit5 = 0`) can occur at most on the first pass after `bit5` was last cleared — the **limiter feed is the steady state**. The runtime values are still not statically decidable here because the source of `FFFF1D7F.bit7` is unresolved and other functions may also touch `FFFF1D82`; this is recorded as an explicit open boundary (§8).

**Both feeds write `FFFF1C79`.** This is the key correction to the prior annotation, which treats `0x42F66` as an "otherwise" exit. The limiter block `0x42F66`–`0x42FB8` has no exit that bypasses the tail: every path from it executes `bra loc_42BF8` (at `0x42FA2` or `0x42FB8`), and `0x42BF8`–`0x42C14` then stores `FFFF1C79`. Therefore `0x42C14` is **not** conditional on the differential gates; those gates only select the value fed to it.

`sub_22CB8` does not write `FFFF1D7F`/`FFFF1D82` (FND-000032; no such access in the reader), so the two `FFFF1D7F` reads (gate 1 and gate 3) observe the same value.

## 4. Feed arithmetic

Let:
- `v1` = `(sub_22CB8(0x9C2E, axes 0xE4BC/0xE4AC, col byte[FFFF849A], row word[FFFF85B2])) & 0x7F`, in `r13`.
- `v2` = `(sub_22CB8(0x9DAE, same axes/inputs)) & 0x7F`, at `@(0xC,r15)`.
- `F` = signed 16-bit `word[0xFFFF10F8]`.
- `X` = signed 16-bit `word[0xFFFF1028+0xC]`.
- `L` = `word[0x0923A]` (unsigned 16-bit) = `0x0500` = 1280.
- `staged` = unsigned `byte[0xFFFF1C8A]`.

### 4.1 Differential feed (`0x42BE4`–`0x42BF6`)

```
0x42BE4  mov.b @(0xC,r15), r0     ; r0 = v2
0x42BE6  exts.w r13, r6           ; r6 = v1
0x42BE8  mov.l off_42C30, r3      ; r3 = 0xFFFF1054
0x42BEA  extu.b r0, r2            ; r2 = v2
0x42BEC  mov #0xFFFFFFA4, r0
0x42BEE  extu.b r0, r0            ; r0 = 0xA4
0x42BF0  sub r2, r6               ; r6 = v1 - v2
0x42BF2  mov.w @(r0,r3), r2       ; r2 = F
0x42BF4  shll8 r6                 ; r6 = (v1 - v2) << 8
0x42BF6  add r6, r2               ; r2 = F + ((v1 - v2) << 8)
```

Because the payloads are byte-identical and the axes/queries are identical, FND-000032 determinism gives `v1 == v2`, so `r2 = F` on this feed.

### 4.2 Limiter feed (`0x42F66`–`0x42FB8`)

```
0x42F66  mov.l off_430F8, r9      ; r9 = 0xFFFF1028
0x42F68  mov.l off_430FC, r3      ; r3 = 0xFFFF1054
0x42F6A  mov.w @(0xC,r9), r0      ; r0 = X
0x42F6C  mov r0, r2               ; r2 = X
0x42F6E  mov #0xFFFFFFA4, r0
0x42F70  extu.b r0, r0            ; r0 = 0xA4
0x42F72  mov.w @(r0,r3), r7       ; r7 = F
0x42F74  mov r7, r4               ; r4 = F
0x42F76  sub r2, r4               ; r4 = F - X
0x42F78  mov.l off_4310C, r2      ; r2 = 0x923A
0x42F7A  mov.w @r2, r6            ; r6 = L = 1280
0x42F7C  extu.w r6, r6
0x42F7E  cmp/gt r6, r4            ; F - X > L ?
0x42F80  bf  0x42FA6
0x42F82  mov.w @(0xC,r9), r0      ; r0 = X
0x42F84  add r6, r0               ; r0 = X + L
0x42F86  mov r0, r7               ; r7 = X + L
0x42F88  mov #0x12, r0
0x42F8A  mov.b @(r0,r8), r6       ; r6 = sign_extend8(staged)   [FFFF1C8A]
0x42F8C  mov #0xFFFFFFFF, r5
0x42F8E  shll8 r5                 ; r5 = 0xFFFFFF00
0x42F90  extu.b r6, r6            ; r6 = staged
0x42F92  mul.l r6, r5             ; macl = staged * -256
0x42F94  sts macl, r2             ; r2 = -256*staged
0x42F96  cmp/ge r2, r7            ; r7 >= -256*staged ?
0x42F98  bt  0x42FB4              ; -> r6 = r7
0x42F9A  mul.l r6, r5
0x42F9C  sts macl, r6             ; r6 = -256*staged
0x42F9E  cmp/pl r6                ; r6 > 0 ?
0x42FA0  bf  0x42FB8              ; -> r2 = r6
0x42FA2  bra 0x42BF8
0x42FA4  mov #IVECT1, r2          ; r2 = 0
0x42FB4  bra 0x42F9E
0x42FB6  mov r7, r6               ; r6 = r7
0x42FB8  bra 0x42BF8
0x42FBA  mov r6, r2               ; r2 = r6
```

with the `0x42FA6` alternative target:

```
0x42FA6  neg r6, r5               ; r5 = -L
0x42FA8  cmp/ge r5, r4            ; F - X >= -L ?
0x42FAA  bt  0x42F88              ; -> r7 = F
0x42FAC  mov.w @(0xC,r9), r0      ; r0 = X
0x42FAE  sub r6, r0               ; r0 = X - L
0x42FB0  bra 0x42F88
0x42FB2  mov r0, r7               ; r7 = X - L
```

This reduces to:

```
r7 = X + L   if F - X >  L
   = F       if -L <= F - X <= L
   = X - L   if F - X < -L
r6 = max_signed(r7, -256*staged)
r2 = 0       if r6 > 0
   = r6      if r6 <= 0
```

i.e. the limiter feed is a **negative-only magnitude-limited step**: positive targets collapse to `0`, and negative magnitudes are floored at `256*staged`. It does **not** in general equal `F`. A 65,536-input simulation of the exact sequence reproduces this rule with the constants above; representative outputs:

| F | X (=F−13 default) | staged | r7 | r2 | `FFFF1C79` |
|---|---|---|---|---|---|
| 256 | 243 | 1 | 256 | 0 | `0x00` |
| 32767 | 32754 | 1 | 32767 | 0 | `0x00` |
| −256 | −269 | 1 | −256 | −256 | `0xFF` |
| −1000 | −1013 | 1 | −1000 | −256 | `0xFF` |
| −1000 | −1013 | 4 | −1000 | −1000 | `0xFD` |
| −32768 | −32768 | 1 | −32768 | −256 | `0xFF` |

### 4.3 Shared tail (`0x42BF8`–`0x42C14`)

Both feeds arrive at `0x42BF8` with a 32-bit `r2`. The tail then:

```
0x42BF8  exts.w r2, r12
0x42BFA  mov.l off_42C74, r14     ; r14 = 0xFFFF1000
0x42BFC  mov r2, r0               ; r0 = r2
0x42BFE  exts.w r12, r2           ; r2 = W = sign_extend16(r2 & 0xFFFF)
0x42C00  cmp/pz r2
0x42C02  bt/s 0x42C0C            ; if W >= 0 skip correction
0x42C04  mov.w r0, @(h'A,r14)     ; FFFF100A = r2 & 0xFFFF   (delay slot, always)
0x42C06  mov #0xFFFFFFFF, r6
0x42C08  extu.b r6, r6            ; r6 = 0xFF
0x42C0A  add r6, r2               ; W += 0xFF when negative
0x42C0C  shlr8 r2                 ; logical >> 8
0x42C0E  swap.w r2, r0
0x42C10  exts.b r0, r6
0x42C12  xtrct r6, r0
0x42C14  mov.b r0, @(1,r8)        ; FFFF1C79 = low byte(r0)
```

A full 65,536-value simulation of `0x42BF8`–`0x42C14` gives **0 mismatches** against `trunc_toward_zero(W/256) & 0xFF`, i.e. the signed high byte of the 16-bit value with truncation toward zero (not floor). Representative values: `W=-1 → 0x00`, `W=-255 → 0x00`, `W=-256 → 0xFF`, `W=-32768 → 0x80`, `W=32767 → 0x7F`.

**Therefore, conditionally:**

```
FFFF1C79 =
  high_byte_trunc( F )                                   differential feed (bit7=1, bit5=0)
  high_byte_trunc( limiter(F, X, L=1280, staged) )       limiter feed (bit5=1 or bit7=0)
```

and `FFFF100A` receives the low 16 bits of the corresponding selected `r2`.

## 5. Forward consumers

### 5.1 `0x46358` in `sub_4619C`

`GBR = 0xFFFF1054` (set at `0x461A4`). At `0x46350`–`0x4635C`:

```
0x46350 mov.l off_46398, r2   ; r2 = 0xFFFF1D12
0x46352 mov #0x1C, r0
0x46354 mov.l off_463DC, r4   ; r4 = 0xFFFF1C78
0x46356 mov.b @(r0,r2), r5    ; r5 = byte[0xFFFF1D2E]
0x46358 mov.b @(1,r4), r0     ; r0 = sign_extend(FFFF1C79)
0x4635C add r0, r5            ; r5 = byte[0xFFFF1D2E] + sign_extend(FFFF1C79)
```

The sum then selects, at `0x4635E`–`0x46376`, either the previously computed limit `r6` or `0` (when `r5 < 0` and `|r5| > r6`), and stores the byte to `GBR+0xBE = 0xFFFF1112` at `0x46376`. So `FFFF1C79` acts as a sign-extended additive term on `byte[0xFFFF1D2E]` that gates a bounded byte store.

### 5.2 `0x46BF6` in `calculate_bounded_correction_1088` (`0x46BC8`)

`GBR = 0xFFFF1990` (set at `0x46BD4`). At `0x46BF4`–`0x46C06`:

```
0x46BF4 mov.l off_46DFC, r6   ; r6 = 0xFFFF1C78
0x46BF6 mov.b @(1,r6), r0     ; r0 = sign_extend(FFFF1C79)
0x46BF8 cmp/gt r5, r0         ; signed: r0 > r5 ?
0x46BFA bf/s 0x46C00
0x46BFC mov r0, r2            ; delay: r2 = r0
0x46BFE mov r5, r2            ; taken when r0 > r5
0x46C00 mov r2, r5
0x46C02 mov r2, r0
0x46C06 mov.w r0, @((word_FFFF1994 - h'FFFF1990),gbr)  ; 0xFFFF1994 = min(r0, r5)
```

So `FFFF1994` receives the signed minimum of `sign_extend(FFFF1C79)` and `r5` (where `r5` is derived from `byte[0xFFFF85C4+0x1B]`, with the `0xFFFF1E54` flag branches at `0x46BE0`/`0x46BEC`). `FFFF1C79` is thus used as a signed comparison bound.

## 6. Reconciliation with WO90063

WO90063 traced nine `sub_22CB8` call sites in the `loc_472DC` family that store raw result bytes at `FFFF1324`/`FFFF1325` (base `FFFF1054 + 0x2D0/0x2D1`) and feed `sub_4410E` (`and #0x7F`, subtract, clamp) → `FFFF108E`/`FFFF108F`/`FFFF1D13`. No static reader of `FFFF1324`/`FFFF1325` exists; a computed-pointer read is not excluded.

This WO's two call sites (`0x42BB2`, `0x42BC8`) are **different call sites** that do **not** store to `FFFF1324`/`FFFF1325`. Their results live in `r13` and `@(0xC,r15)` and feed the `0x42BE4` differential (or the `0x42F66` limiter) → `FFFF100A`/`FFFF1C79`. Therefore:

- `FFFF1C79` is **not** a reinterpretation or downstream of the staged raw bytes; it is a parallel consumer of the same reader and the same two placements.
- The two paths share only the reader (`sub_22CB8`), the two placements, and the fixed axes; they diverge immediately after the `and #0x7F` mask.
- WO90063's raw-UBYTE / no-signed-reinterpretation / no-degree conclusion applies to the staged path and is preserved. This path adds a downstream high-byte extraction of a gated sum/limit; that is a derivative of `FFFF10F8`, not a unit conversion of the map bytes, and no degree/knock/MBT/physical-unit claim is made.

**WO-flagged downstream consumers are WO90063-path, not `FFFF1C79`.** The four consumers named in the WO all read the WO90063 derived bytes, never `FFFF1C79`:

| Consumer | GBR base | Instruction / address read |
|---|---|---|
| `0x44E74` (read at `0x44E8A`) | `0xFFFF1D12` (`0x44E78`/`0x44E7A`) | `mov.b @(1,gbr)` = `byte[0xFFFF1D13]` |
| `0x59F46` | `0xFFFF1D12` | `byte[0xFFFF1D13]` |
| `0x5BFE0` | `0xFFFF1054` | `byte[0xFFFF108E]` |
| `0x5C3B0` | `0xFFFF1054` | `byte[0xFFFF108E]` |

`FFFF108E` is written at `0x44144` in the WO90063 `sub_4410E` path; `FFFF1D13` is the WO90063 derived neighbour. Thus these four consumers belong to the WO90063 staged/derived chain (`FFFF1324`/`FFFF1325` → `sub_4410E` → `FFFF108E`/`FFFF1D13`), and none reads `FFFF1C79`. This strengthens the separation: `FFFF1C79` is a parallel consumer of the same `sub_22CB8` reader and the same two placements, and the WO90063 raw-UBYTE conclusion governs those four consumers untouched.

**Correction proposed for `conversion_trace_v1.tsv` rows C06/C10:** those rows list `staged_output = 0xFFFF1324`, but the `0x42BB2`/`0x42BC8` calls do not store to `0x2D0/0x2D1`. The values are held in `r13`/stack+`0xC` and consumed by the `0x42BE4` differential or `0x42F66` limiter. Proposed replacement: `staged_output = none (held in r13 / stack+0xC; consumed by 0x42BE4 differential / 0x42F66 limiter)`; `downstream_use = FFFF100A word + FFFF1C79 byte (gated)`. This does not alter WO90063's raw-UBYTE conclusion for the staged rows C01–C05/C07–C09/C11–C13.

## 7. FND-000003 disposition — correct only on the differential feed

FND-000003 line 18 states: *"Each result is masked with `0x7F`, so the signed difference is zero under the identical-payload condition. The resulting `FFFF1C79` byte is the signed high-byte conversion of base word `FFFF10F8`, not a differential correction."*

- **Numerically on the differential feed:** correct. `v1 == v2` (byte-identical payloads + identical operands), so on that feed `FFFF1C79 = signed high byte (trunc toward zero) of word[FFFF10F8]`.
- **Mechanically incomplete:** "not a differential correction" is true only because the differential is identically zero, and the reduction ignores the **second (limiter) feed** that also writes `0x42C14`. The instructions **do** compute `256·((v_9C2E&0x7F) − (v_9DAE&0x7F))` on the differential feed, and on the limiter feed they compute a clamped/stepped negative-only value that is not `high_byte(F)` in general (e.g. `F=256 → 0`, `F=−1000, staged=1 → 0xFF`). The claim should be scoped to the `FFFF1D7F.bit7 = 1` **and** `FFFF1D82.bit5 = 0` branch and to the identical-payload condition.
- **Gate wording:** "`FFFF1D7F.bit7` gates entry to this path" is directionally right but incomplete: `FFFF1D7F.bit7 = 1` selects the `0xE1B7` variant and is required for the differential feed, and `FFFF1D82.bit5 = 0` is additionally required. The `0x42F58` branch does not skip the lookups, and the `0x42F66` branch is not an exit — it rejoins at `0x42BF8` and writes `FFFF1C79`. The `FFFF1D7D.bit7` selector mentioned in the same line belongs to the dynamic `loc_472DC` selector path, not this fixed paired path (which always calls both maps).

**Proposed FND-000003 replacement text (not applied):**

> `0x9C2E` and `0x9DAE` have byte-identical payloads. The fixed paired path at `0x42BB2`/`0x42BC8` reads both with the same axes (`0xE4BC`/`0xE4AC`) and the same queries (`byte[0xFFFF849A]`, `word[0xFFFF85B2]`), masks each result with `0x7F`, and stores to `FFFF1C79` at `0x42C14` from one of two gated feeds. On the **differential feed** (`FFFF1D7F.bit7 = 1` and `FFFF1D82.bit5 = 0`), `0x42BE4`–`0x42BF6` computes `word[0xFFFF10F8] + 256·(v_9C2E − v_9DAE)`; because the payloads and operands are identical the differential is zero in this image and `FFFF1C79` equals the signed high byte (truncation toward zero) of `FFFF10F8`. On the **limiter feed** (otherwise), `0x42F66`–`0x42FB8` computes a negative-only step of `FFFF10F8` toward `word[0xFFFF1028+0xC]`, bounded by `word[0x0923A] = 1280` and floored by `256·byte[0xFFFF1C8A]`, then re-joins the shared tail at `0x42BF8`; on this feed `FFFF1C79` is not generally the high byte of `FFFF10F8`. This path is a separate consumer of fresh lookups, not the raw staged bytes `FFFF1324`/`FFFF1325` of WO90063.

**Proposed REC-000003 / REC-000041 note (not applied):** record that `FFFF1C79` is a separate consumer of `0x9C2E`/`0x9DAE` (not the WO90063 staged path), that its differential is zero in the pinned image, that it has a second negative-only limiter feed, and that `FFFF100A` has no reader. No units are promoted.

## 8. Confidence and unresolved boundary

- **HIGH:** writer/reader enumeration; differential-feed arithmetic and 16-bit wrap; signed high-byte/trunc-toward-zero characterisation (65,536-case simulation); limiter-feed branch structure and reduction (`L = 1280`, staged-byte magnitude floor, positive→0); the fact that `0x42F66` re-joins `0x42BF8` and therefore also writes `0x42C14`; payload identity (0/256 differing); gate polarities; distinctness from the WO90063 staged path; consumer PCs and operations.
- **RESOLVED:** the prior annotation's "gate 1 skips the lookups" error; the prior annotation's inverted gate-2/gate-3 polarities; the prior annotation's framing of `0x42F66` as an exit (it writes the same byte); the in-function latch `FFFF1D82.bit5 := FFFF1D7F.bit7` at `0x42CA0`; the `conversion_trace` C06/C10 `staged_output` mislabel; FND-000003's scope (differential feed only).
- **OPEN (explicit):**
  - Runtime values of `FFFF1D7F.bit7` and `FFFF1D82.bit5` — no writer to `FFFF1D7F` was resolved (external writes via other `0xFFFF1D7C`-based pointers are not excluded), while `FFFF1D82.bit5` is written in-function at `0x42CA0` to equal the current `FFFF1D7F.bit7`; the active feed is therefore still undecidable statically (and, if `bit7` is stable, the limiter feed is the steady state).
  - Physical identity and units of `FFFF10F8`/`FFFF1C79` (none inferred).
  - Upstream source selection of `FFFF10F8` (the gate cascade at `0x42AB2`–`0x42B2A` / `0x42EF0`–`0x42F56`).
  - No reader of `FFFF100A`.

## 9. Commands / method

- ROM and listing SHA-256 recomputed; both match the WO pins.
- Direct ROM byte compare of `[0x9C2E, 0x9C2E+256)` vs `[0x9DAE, 0x9DAE+256)` → 0 differing.
- Big-endian ROM reads: `word[0x9056] = 0x000D`, `word[0x923A] = 0x0500`; `IVECT1 = 0` from the listing symbol table.
- Register/GBR-tracking scanner over the listing resolved `@(disp,rN)` and `@(disp,gbr)` targets to `FFFF1C79`, `FFFF100A`, `FFFF1C8A`, `FFFF1C78`; cross-checked with textual searches for `1C79`, `FFFF1C78`, `FFFF100A`, `1D7F`, `1D82`, `1D7C`.
- Exact instruction-sequence simulation of `0x42BF8`–`0x42C14` over all 65,536 16-bit inputs: 0 mismatches vs `trunc_toward_zero(W/256)&0xFF`.
- Exact simulation of the `0x42F66`–`0x42FB8` limiter feed over representative inputs (including staged-byte sensitivity and clamp extremes) confirms the negative-only, magnitude-floored rule.
- Post-store status block traced from `0x42C16` through `0x42CA0`: `FFFF1D82.bit5` is written at `0x42CA0` to equal the current `FFFF1D7F.bit7` (set via `or #0x20` on the `bit7 = 1` path at `0x42FBC`; cleared via `and #0xDF` on the `bit7 = 0` path at `0x42C92`).
- Branch targets and delay slots re-derived from the raw opcodes (`tst`, `bt`, `bf`, `bf/s`, `bt/s`, `bra`, `cmp/ge`, `cmp/gt`, `cmp/pl`, `mul.l`) at `0x42B86`–`0x42C16`, `0x42F58`–`0x42FB8`, and `0x42C78`–`0x42CA2`.
