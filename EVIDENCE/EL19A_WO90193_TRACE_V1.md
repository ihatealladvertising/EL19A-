# WO90193 — Trace 0x102FC in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058 / big-endian / 1 MiB
Target SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
Pinned LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`
Source WO: WO90193 (parent WO90043).

## Root 0x102FC — revalidated geometry

Sixteen big-endian `uint16` at `0x000102FC`–`0x0001031B`, no padding:

```
0x102FC  0x1388  5000
0x102FE  0x1950  6480
0x10300  0x1A7E  6782
0x10302  0x1C36  7222
0x10304  0x1C88  7304
0x10306  0x1CDB  7387
0x10308  0x1D32  7474
0x1030A  0x1D90  7568
0x1030C  0x1FA9  8105
0x1030E  0x21BE  8638
0x10310  0x23A2  9122
0x10312  0x2710  10000
0x10314  0x3A98  15000
0x10316  0x4E20  20000
0x10318  0x55F0  22000
0x1031A  0x7530  30000
0x1031C  0x0000        <- first word past the 16-entry extent
```

Strictly ascending; element width, endianness and `uint16 16x1` geometry match the resolver row.
The `0x0000` at `0x1031C` is **not** part of the root; it is read by the callsite as the pair
partner of index 15 (see below) but is multiplied by a zero fraction, so it cannot influence the
result. It is recorded as an out-of-extent read, not as donor data.

## Callsite

Single referencing code address for the root (`grep` of the whole LST returns only this function):

```
sub_39FB8   entry 0x00039FB8 (bra'd from loc_39FB4, 0x00039FB4)
0x39FC6  mov.w word_3A10C,r0        ; 0xFFFF86D4
0x39FC8  ldc   r0,gbr               ; caller gbr = 0xFFFF86D4
...
0x3A060  mov.l off_3A228,r12        ; r12 = 0x102FC   <- root
0x3A070  mov.l off_3A22C,r13        ; r13 = 0x112CA   <- query ladder
0x3A076  mov.w @(0x14,gbr),r0       ; r0 = word @0xFFFF86E8   (query 1)
0x3A078  mov   r12,r4               ; r4 = 0x102FC
0x3A07A  mov.l off_3A230,r7         ; r7 = sub_22F80
0x3A07C  mov   r13,r5               ; r5 = 0x112CA
0x3A07E  jsr   @r7                  ; sub_22F80(0x102FC, 0x112CA, word@FFFF86E8)
0x3A080  extu.w r0,r6               ; (delay slot) r6 = query 1
0x3A082  extu.w r0,r0
0x3A086  mov.l r0,@(0,gbr)          ; store long -> 0xFFFF86D4  (result 1)
0x3A088  mov   r12,r4
0x3A08A  mov.w @(0x16,gbr),r0       ; r0 = word @0xFFFF86EA   (query 2)
0x3A08C  mov   r13,r5               ; r5 = 0x112CA
0x3A08E  mov.l off_3A234,r13        ; r13 = 0xFFFF2150 (delay slot of jsr below)
0x3A090  jsr   @r7                  ; sub_22F80(0x102FC, 0x112CA, word@FFFF86EA)
0x3A092  extu.w r0,r6               ; (delay slot) r6 = query 2
0x3A096  mov.l r0,@(4,gbr)          ; store long -> 0xFFFF86D8  (result 2)
```

Both resolver calls (`0x3A07E`, `0x3A090`) are confirmed as real calls to the same helper with the
same root and the same ladder, differing only in the query word and the destination.

### Resolver row corrections

The resolver attributes to these calls the pre-reads `0xFFFF99CC`, `0xFFFF99CE`, `0xFFFF9860`,
`0xFFFF9862`, `0xFFFFA338`, `0xFFFF86E8`, and transforms at `0x3A01E`–`0x3A078`. Target check:

- `0x3A03C`/`0x3A042` (`0xFFFF99CC`, `0xFFFF99CE`) and `0x3A046`/`0x3A04E` (`0xFFFF9860`,
  `0xFFFF9862`) belong to the **bound-pair setup**, not to the table read. They are written into
  `gbr+0x10` / `gbr+0x12` (= `0xFFFF86E4` / `0xFFFF86E6`) and consumed by `sub_3A178`, which is
  called *before* either table read.
- The `extu.b`/`cmp/ge`/`add #1` transforms at `0x3A01E`–`0x3A032` are a one-pass byte-flag loop on
  `gbr+0x19`, not table indexing.
- The resolver's `post-writes` `0xFFFF86D4:w@0x3A086` and `0xFFFF86D8:w@0x3A096` are correct in
  address but are **long** stores (`mov.l r0,@(0,gbr)`, `mov.l r0,@(4,gbr)`).
- The alias rows `0xFFFF99CC->0xFFFF86E4`, `0xFFFF99CE->0xFFFF86E6`, `0xFFFF9860<-0xFFFF9916`,
  `0xFFFF9862<-0xFFFF9918`, `0xFFFFA338<-0xFFFFA360` are read-path aliases only; no physical or
  semantic propagation is made from them.

## Helper sub_22F80 — how the root is actually read

```
sub_22F80  entry 0x00022F80
0x22F82  mov.l r4,@-r15           ; push root base (0x102FC)
0x22F84  mov   r5,r0              ; r0 = 0x112CA (ladder)  -> arg0 of the search
0x22F86  extu.w r6,r5             ; r5 = query
0x22F88  mov.l off_22FA8,r7       ; sub_2340C
0x22F8A  jsr   @r7                ; sub_2340C(r0=0x112CA, r4=0x1E, r5=query)
0x22F8C  mov   #0x1E,r4           ; (delay slot) count/offset = 30 = index 15 * 2
0x22F8E  mov.l @r15+,r6           ; r6 = 0x102FC
0x22F90  add   r4,r6              ; r6 = 0x102FC + 2*i   (i = matched index from sub_2340C)
0x22F92  mov.w @(2,r6),r0         ; r0 = word @(0x102FC + 2*i + 2)   -> B
0x22F94  extu.w r0,r2             ; r2 = B
0x22F96  mov   r5,r3              ; r3 = fraction (0..0xFFFF)
0x22F98  mov.w @r6,r1             ; r1 = word @(0x102FC + 2*i)       -> A
0x22F9C  mov.l off_22FA4,r6       ; sub_231C8
0x22F9E  jmp   @r6                ; tail call: sub_231C8(A=r0, B=r2, f=r3)
0x22FA0  extu.w r1,r0             ; (delay slot) r0 = A
```

So the root is read as the **adjacent pair** `(word[i], word[i+1])` at the index `i` returned by the
ladder search, and the returned value is the interpolation between them. Every entry of the 16-entry
ramp is reachable: `i` spans 0..15, and at `i = 15` the pair partner is `0x1031C` (out of extent,
value `0x0000`) with fraction forced to 0 (see clamping below), so the out-of-extent word never
reaches the result arithmetic as a non-zero term.

`sub_2340C` (`0x0002340C`) — descending breakpoint search over the *ladder* (`0x112CA`, 16 u16:
`0,502,643,808,844,880,902,924,1011,1089,1156,1274,1620,1791,1838,1960`), starting at byte offset
`0x1E` and stepping `-2`:

- `0x2340E mov.w @(r0,r4),r1` (`r0 = 0x112CA`) — exact match → `rts`, `mov #0,r5` (fraction 0);
- `0x23416 cmp/hi r1,r5` — query above the breakpoint → `0x2341A cmp/eq r4,r3`; at the top entry
  (`r4 == r3 == 0x1E`) it returns `r4 = 0x1E`, `r5 = 0` → **index 15, fraction 0** (saturation);
- otherwise `0x2341E sub r1,r5` / `0x23420 shll16 r5` (fraction) and `0x23432 jsr sub_23700` with
  `r1 = fraction<<16`, `r0 = next−cur` → `r5 = fraction/span`.
- query below the lowest breakpoint falls out of the loop at `0x2343E cmp/pz r4` / `0x23442
  mov #0,r4` → index 0, `r5 = 0`.

`sub_231C8` (`0x000231C8`) — endpoint interpolation, `mul.l` high word, no rounding:

- `0x231C8 cmp/hs r0,r2` (`B >= A`) → `loc_231E4`: `r0 = A + ((B−A)·f)>>16` (ascending branch);
- `B < A` → fall-through: `r2 = B − ((A−B)·f)>>16` (the inverted "descending" branch already noted in
  the LST annotation; not exercised with a non-zero fraction from this callsite).

Because the root ramp is strictly ascending, only the ascending branch can be reached here, and the
result lies in `[word[i], word[i+1]]` ⊆ `[5000, 30000]`.

### Reachable geometry summary

| query | index | fraction | value |
|---|---|---|---|
| `< 502` | 0 | 0 | 5000 |
| `502 … 1959` | 1..14 | interpolated | between ramp entries |
| `>= 1960` (incl. all `> 1960`) | 15 | 0 | 30000 |
| `0` | exact at index 0 (`0x2340E`) | 0 | 5000 |

## Query producers

- **Query 1 `word @0xFFFF86E8`** — `0x3A076`. Byte `0xFFFF86E8` is written by `sub_3A178`
  (`0x0003A178`, called from `0x3A072` with `r7 = 0xFFFF86E8` passed as stack arg):

  ```
  0x3A190  extu.w r6,r8             ; r6 = word @0xFFFFA338 (arg)
  0x3A194  mov  r8,r2 / shlr8 / swap.w / exts.b / xtrct / extu.b  ; byte select from r8
  0x3A1AA  jsr  @r2                 ; sub_22F28(r4=0xE934, r5=0xE082, r6=<byte>)
  0x3A1B4  mov.b r2,@(0x5C8,r14)    ; byte @0xFFFF2718 (r14 = 0xFFFF2150)
  0x3A1B6  mov.l @(0x34+arg_0,r15),r6  ; r6 = stack arg = 0xFFFF86E8
  0x3A1B8  mov.b r2,@r6             ; byte @0xFFFF86E8 = sub_22F28 result byte
  ```

  The word read by the callsite therefore combines a byte written from the `sub_22F28` lookup with
  byte `0xFFFF86E9`, for which **no writer is established** (see Unresolved). Width boundary kept
  explicit: only the low byte of query 1 has target-side provenance.
- **Query 2 `word @0xFFFF86EA`** — `0x3A08A`. No absolute literal reference exists anywhere in the
  LST (`0xFFFF86EA`/`0xFFFF86EB` occur only inside ROM data, never as a pool constant); a writer, if
  any, addresses it `gbr`-relative. **Bounded negative**, not a claim of "no writer".
- **Bound pair `0xFFFF86E4`/`0xFFFF86E6`** (not a query) — written at `0x3A03E`/`0x3A042` from
  `word @0xFFFF99CC`/`@0xFFFF99CE` when `extu.b(byte @0xFFFF34D5) >= 1` (`0x3A036 cmp/ge` against
  `r11 = 1`), otherwise at `0x3A048`–`0x3A052` from `word @0xFFFF9860`/`@0xFFFF9862` shifted left by
  one (`shll`) — i.e. the two branches produce *different scales*, kept as separate paths.
- **Gate byte `0xFFFF86ED`** — the one-pass loop `0x3A01A`–`0x3A032` writes
  `byte @0xFFFF86ED = (byte @0xFFFF34D5 & 1)` before either read.
- **`0xFFFFA338`** — read at `0x3A06A` (`mov.w @(0x14,0xFFFFA324)`) and passed to `sub_3A178`. The
  address also appears as a pointer literal in the calibration descriptor block at `0x00016D98`
  (`FFFFA338`), which is recorded as a descriptor coordinate only, with no semantics transferred.

## Result stores, overwrite and first consumers

Both results are stored as **longs** through `gbr = 0xFFFF86D4`, although the interpolator returns a
`u16`, so `0xFFFF86D6` / `0xFFFF86DA` always receive zero.

Consumed inside the same function, immediately after the two stores:

```
0x3A0D6  mov #0x2C,r0 / mov.w @(r0,r7),r6   ; r7 = 0xFFFFA378 -> word @0xFFFFA3A4
0x3A0DA  mov.l @(0,gbr),r0                  ; result 1 (0xFFFF86D4)
0x3A0DE  mov   r0,r2
0x3A0E0  mov.w @(0x0E,gbr),r0               ; word @0xFFFF86E2 (from sub_22CF8 @0x39FE6)
0x3A0E2  add   r6,r2
0x3A0E4  extu.w r0,r6
0x3A0E6  mov #0x7F,r0 / shll2 r0            ; 0x1FC
0x3A0EA  add   r6,r2
0x3A0EC  mov.w @(r0,r13),r6                 ; r13 = 0xFFFF2150 -> word @0xFFFF234C
0x3A0EE  add   r6,r2
0x3A0F0  cmp/gt r5,r2                       ; r5 = 0x17FFF
0x3A0F6  bf/s  loc_3A100
0x3A0F8  mov.l r0,@(8,gbr)                  ; 0xFFFF86DC = running sum (1st of 2 stores)
```

- `word @0xFFFF234C` / `word @0xFFFF234E` are written earlier in the same function
  (`0x3A0B2`–`0x3A0BE` and `0x3A0C8`–`0x3A0D4`) as `word @0x9050` (= `0xFFFE`) when the gate byte is
  non-zero, and as `0` at `loc_3A0B8` / `loc_3A0CE` when it is zero. Gate 1 uses
  `byte @0xFFFF86ED` (written above); gate 2 uses `byte @0xFFFF86EE`, whose writer is not
  established. Both gates compare the byte against `r11 = 1`, so the `0` arm is reachable (the
  resolver's implied constant `0xFFFE` is **not** unconditional).
- Clamp/fold: `0x3A0F0 cmp/gt r5,r2` with `r5 = 0x17FFF` → on overflow `r0 = -1` (`0x3A0FE
  mov #0xFFFFFFFF,r0`) and `bra loc_3A128`; otherwise `0x3A100 cmp/ge 0x8000,r6` folds the value
  into signed 16-bit (`0x3A120 sub 0x10000`), with the plain path keeping `r0 = 0`.
- `0x3A128 mov.w r0,@(2,r4)` with `r4 = 0xFFFF3454` → **`word @0xFFFF3456` = clamp(sum1)**.
- Second accumulator `0x3A12E`–`0x3A164` is identical in shape with `word @0xFFFFA3A6`,
  `word @0xFFFF86E0`, `word @0xFFFF234E`, terminating at `0x3A164 mov.w r0,@(4,r4)` →
  **`word @0xFFFF3458`**.
- **Dead store:** `0xFFFF86DC` is written at `0x3A0F8` (sum 1) and overwritten at `0x3A14E`
  (sum 2) before any reader in this function; no reader of `0xFFFF86DC` follows the second store in
  this path. Recorded as a dead first store.
- **Echo stores:** `0x3A09E shll8 r0` (= 0x800) then `0x3A0A0 mov.w r14,@(r0,r13)` →
  `word @0xFFFF2950` = query 1, and `0x3A0A8` with `r0 = 0x802` → `word @0xFFFF2952` = query 2.
  These carry no LST symbol (`UNDEFINED .res.b`), so direct-literal consumer searches are bounded
  negatives by construction.

## Dispatch context

`sub_39FB8` is not called directly. Its entry is published in the callback table at `0x21948`
(`.data.l loc_39FB4`), which is entry `(0x21948−0x2187C)/4 = 51` of the 122-entry (`r13 = 0x7A`)
pointer table starting at `0x2187C`, invoked by the registration loop at `0x21210`–`0x21218`
(`mov.l @r14,r2` / `jsr @r2` / `add #4,r14` / `dt r13`). The root is therefore consumed by a
periodic registered handler, not by an inline caller; no additional argument setup exists beyond the
`gbr` frame above.

Literal pool verified: `off_3A228 = 0x102FC`, `off_3A22C = 0x112CA`, `off_3A230 = sub_22F80`,
`off_3A234 = 0xFFFF2150`, `off_3A238 = 0x9050`, `off_3A23C = 0x17FFF`, `off_3A240 = 0xFFFF3454`,
`off_3A244 = 0x8000`, `off_3A250 = sub_22F28`, `word_3A10C = 0xFFFF86D4`, `word_3A112 = 0xFFFF99CC`,
`word_3A114 = 0xFFFF9860`, `word_3A116 = 0xFFFF84D4`, `word_3A118 = 0xFFFFA324`,
`word_3A11A = 0x802`, `word_3A11C = 0x1FE`, `word_3A206 = 0xFFFF86F0`.

## Branch coverage

- Bound-pair select `0x3A036`: flag `< 1` → `0xFFFF9860/62` pair (`<<1`), flag `>= 1` →
  `0xFFFF99CC/CE` pair. Both paths reach the same `sub_3A178` call.
- Query-1 read is unconditional; query-2 read is unconditional.
- Helper: exact-match return (`0x2340E`), above-top saturation (`0x2341A`, index 15, fraction 0),
  below-bottom fall-out (`0x23442`, index 0), and interior interpolation (`0x2341E`–`0x23430`).
  The last ladder span (index 15 with a non-zero fraction) is unreachable because the top-entry
  branch returns fraction 0; consequently the `0x1031C` pair partner cannot contribute.
- `sub_231C8` descending branch (`B < A`) is unreachable from this ascending ramp.
- Overflow clamp (`0x3A0F0` / `0x3A146`) and signed-16 fold (`0x3A100` / `0x3A154`) each have both
  arms live; the `-1` arm is the only path that skips the fold.
- Gate arms for `0xFFFF234C`/`0xFFFF234E` are both live.
- No branch-bounded no-read path exists for the root itself: both callsites always read the pair.

## Disposition

RECORD_ONLY. No ROM, LST, XML, A2L, findings or scanner-source edits. No physical names or units
inferred from shape, scaling, resolver aliases or M4R correlation.

## Unresolved

- Physical meaning, units and permitted range of the 5000…30000 ramp, and of the `0x17FFF` clamp.
- Writer of `word @0xFFFF86EA` (query 2) — bounded negative (no absolute reference in the LST).
- Writer of byte `0xFFFF86E9` (high byte of query 1) — not established; query 1 is only partially
  initialised by the traced dataflow.
- Writer of byte `0xFFFF86EE` (gate 2), and semantics of the values `0`, `0xFFFE` added into the
  accumulators.
- Semantics of `sub_22F28` (`r4 = 0xE934`, `r5 = 0xE082`), `sub_23700` (fraction divide),
  `sub_22CF8` (produces `0xFFFF86E0`/`0xFFFF86E2` from `0xB756`/`0xB7D6` with `0xFCFC`/`0xFD3C`).
- Producers of `0xFFFF99CC`/`0xFFFF99CE`, `0xFFFF9860`/`0xFFFF9862`, `0xFFFF852C`
  (`word @(0x58,0xFFFF84D4)`), `0xFFFFA338`, `0xFFFFA3A4`/`0xFFFFA3A6` and `0xFFFF34D5`.
- Semantic consumers of `word @0xFFFF3456` / `@0xFFFF3458`; the surrounding block at `0xFFFF3454`
  is bulk-copied at `0x21248`–`0x2124E` (`r0 = 0x5C`, source `0xFFFF3454`, destination `0xFFFF33F8`)
  rather than read field-by-field on the traced path.
- Whether the `0x16D98` descriptor pointer to `0xFFFFA338` denotes the same subsystem's parameter
  block (recorded as a coordinate only).
