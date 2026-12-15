# EL19A — WO90194 trace: root 0X1033C (RAW_0x1033C_2D_IMPL_uint16_16x1)

**Disposition:** RECORD_ONLY. No XML, ROM, LST, A2L, findings, scanner or tool changes.
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB / SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` (re-hashed this run).
**LST:** pinned annotated disassembly, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
**Owner:** local-worker-wo90194-2026-12-06 (taken over from `aistudio-sh705x-worker3`, stale, no published claim evidence).

## 1. Root revalidation (target bytes, not resolver)

`0x0001033C` is a **ROM** table. The only reference in the image is the pointer literal `off_75D94`
(`DATA .data.l dword_102E4+h'58`), loaded at `0x75C2C` (`D4 59  mov.l off_75D94,r4`). No other
`0x1033C` reference exists in the LST (whole-image literal scan, single hit).

Extent: **16 × big-endian u16**, `0x1033C`–`0x1035B`, followed by `FF FF FF FF` at `0x1035C`–`0x1035F`.

| idx | EA | bytes | u16 | descending? |
|----|----|----|----|---|
| 0 | 0x1033C | 00 00 | 0 | — |
| 1 | 0x1033E | 64 B1 | 25777 | |
| 2 | 0x10340 | 64 32 | 25650 | -127 |
| 3 | 0x10342 | 6A A3 | 27299 | +1649 |
| 4 | 0x10344 | 6C 20 | 27680 | +381 |
| 5 | 0x10346 | 70 BF | 28863 | +1183 |
| 6 | 0x10348 | 74 D2 | 29906 | +1043 |
| 7 | 0x1034A | 73 CF | 29647 | -259 |
| 8 | 0x1034C | 73 26 | 29478 | -169 |
| 9 | 0x1034E | 7C C6 | 31942 | +2464 |
| 10 | 0x10350 | 7A 91 | 31377 | -565 |
| 11 | 0x10352 | 7D 96 | 32150 | +773 |
| 12 | 0x10354 | 82 4B | 33355 | +1205 |
| 13 | 0x10356 | 83 B1 | 33713 | +358 |
| 14 | 0x10358 | 79 63 | 31075 | -2638 |
| 15 | 0x1035A | 71 C6 | 29126 | -1949 |

The vector is **not monotonic**; it is not a breakpoint/interpolation axis in the usual sense but a
16-point non-monotone lookup vector indexed by the top nibble of the query. Entry 0 is the only zero.
`0x1035C`/`0x1035E` (`0xFFFF, 0xFFFF`) are out of extent and never read (see §4, index bound).

## 2. Callsite and caller chain

```
entry 100 (0-based) of the 122-entry handler table at 0x2187C, run by the loop at 0x21210
  loc_70788  (SDK-style task prologue; 0x70790 ldc r0,gbr  -> gbr = 0xFFFF34C1)
    0x70796 jsr sub_AAAE0
    0x7079C jsr sub_756A8
    0x707A2 jsr sub_8AD7C
    0x707A6 jsr sub_7FFCC
sub_756A8 -> sub_756B8 -> { sub_75E7C, sub_75E04, sub_756E0, sub_75796, sub_75CB4 }
sub_75CB4 (0x756CA bsr from sub_756B8)
    0x75CB6 bsr sub_75BF8   <-- this root's callee
    0x75CBA bsr sub_75CD2
    0x75CBE bsr sub_75C8E
sub_75BF8 : sts.l pr,@-r15 (0x75BF8) .. rts (0x75C8A), single exit path via 0x75C70/0x75C76/0x75C78
```
`sub_75BF8` has exactly one caller (`0x75CB6`) and no return-value consumer: at `rts` (0x75C8A)
`r0` holds `0x24` (the store displacement), and the delay slot `0x75C8C mov.b r6,@(r0,r2)` is the
only result channel. Table pointer setup is `0x75C2C mov.l off_75D94,r4 = 0x0001033C`, i.e. `r4` is a
**ROM data pointer**, not a RAM structure.

## 3. Gate before the read (resolver missed this)

```
0x75BFA mov.w word_75CC8,r6 ; 0xFFFF860B
0x75BFC mov.b @r6,r0
0x75BFE tst   #h'20,r0
0x75C00 bf    loc_75C12          ; bit0x20 SET -> path A
   path B (bit0x20 clear):
0x75C02 mov.l off_75D90,r2 ; sub_224EC
0x75C04 mov   #h'FF86,r4        ; sign-extended -> index 0x86
0x75C06 jsr   @r2 ; sub_224EC
0x75C08 extu.b r4,r4            ; delay slot
0x75C0A tst   r0,r0
0x75C0C bt    loc_75C76         ; table absent -> r6 = 0
0x75C0E bra   loc_75C70         ; table present -> r6 = -1
   path A (bit0x20 set):
0x75C12 jsr sub_224EC(idx 0x85) ; 0x75C1C bf loc_75C76  (present -> 0)
0x75C1E jsr sub_224EC(idx 0x87) ; 0x75C28 bf loc_75C76  (present -> 0)
0x75C2A mov.w word_75CCA,r2 ; 0xFFFF859C  -> falls through to the table read
```
`sub_224EC` (0x224EC) reads a 3-byte RAM status record at `0xFFFFA074 + 3*idx`
(`0x224F6 shll r7; 0x224FA add r0,r7; 0x224FE mov.b @(2,r2),r0`) and returns
`1` if flag bit `0x40` or bit `0x20` of byte `+2` is set, else `0`; `idx = -1` returns `0`
(`0x224F0 cmp/eq #-1`). So the three calls are "record present" predicates, not query transforms.

`0xFFFF860B` is shared with unrelated bit-0x08 readers (e.g. `0x403EC`, noted in LST annotations);
only bit `0x20` is read here.

## 4. Query and helper geometry

```
0x75C2C mov.l off_75D94,r4 ; 0x0001033C      (table base, ROM)
0x75C2E mov.b @(h'D,r2),r0                   ; r2 = 0xFFFF859C -> byte 0xFFFF85A9  (QUERY, u8)
0x75C30 mov.l off_75D98,r2 ; sub_22E7C
0x75C32 extu.b r0,r5
0x75C34 shll8  r5                            ; query << 8
0x75C36 jsr @r2 ; sub_22E7C
0x75C38 extu.w r5,r5                         ; delay slot
```
`sub_22E7C` (0x22E7C): `mov.l off_22E94,r0 ; 0xF000`; `cmp/hs r0,r5`; if `r5 >= 0xF000` ->
`rts` **returning `0xF000`** (clamp, no table access). Otherwise `jmp loc_234EC` with `r3 = 0`
(`0x22E88 mov #0,r3`).

`loc_234EC` (0x234EC) does 12 × (`shlr r5` / `rotcr r3`), then `swap.w r3,r3` (0x2351C).
Result: `r3 = ((q & 0x0FFF) << 4) << 16`, i.e. the interpolation fraction is
`f = r3 / 65536 = (q & 0x0FFF) / 4096`. `0x2351E shlr8 r0` reduces the `0xF000` constant to `0xF0`
for the `0x23520 tst r0,r0` width selector, which always takes the **u16** branch here
(`0x23528 mov.w @r4,r1` / `0x2352A mov.w @(2,r4),r0` / `0x23530 extu.w r1,r0` / `0x2352C extu.w r0,r2`).

Effective read: `A = u16[0x1033C + 2*(q>>12)]` in `r0`, `B = u16[0x1033C + 2*(q>>12) + 2]` in `r2`,
`r3 = fraction`, then `0x2353C jmp sub_231C8`.

`sub_231C8` (0x231C8): `cmp/hs r0,r2`
- `B >= A` (0x231E4): `r2 -= r0`; `mul.l r3,r2`; `swap.w` (high word, truncation, no rounding);
  `0x231F4 add r2,r0` -> `A + floor((B-A)*f)`.
- `B < A` (0x231CE): `r0 -= r2`; `mul.l r3,r0`; `swap.w`; `0x231DE sub r0,r2` ->
  `A - floor((A-B)*f)`.

Both branches are the same linear form `A + (B-A)*f` with truncation toward zero; MACL is saved and
restored around the product (`0x231D0 sts macl,r1` / `0x231D6 lds r1,macl`).

**Index bound:** because `q >= 0xF000` returns early, `q <= 0xEFFF`, so `idx = q>>12` is `0..14` and
only entries 0..15 are read (14 and 15 as the A/B pair). Index 15's would-be neighbour at `0x1035C`
(`0xFFFF`) is unreachable. `q = 0` gives `A = 0`, `B = 25777`, `f = 0` -> value 0 (§5, div-guard).

## 5. Second-axis divide, rescale, clamp and store

```
0x75C3A mov.w word_75CCC,r5 ; 0xFFFF8494
0x75C3C extu.w r0,r0                          ; interpolated table value -> r0 (divisor)
0x75C3E mov.l off_75D9C,r4 ; sub_21BE4
0x75C40 mov.w @r5,r2                          ; word 0xFFFF8494
0x75C42 extu.w r2,r1
0x75C44 jsr @r4 ; sub_21BE4
0x75C46 shll8 r1                              ; delay slot: numerator = word<<8
0x75C48 mov.l off_75DA0,r5 ; byte_87C8+2 -> 0x000087CA  (ROM config byte)
0x75C4A mov   r0,r6                           ; r6 = quotient
0x75C4C mov.b @r5,r0
0x75C4E tst   #h'10,r0
0x75C50 bt    loc_75C78                       ; bit0x10 clear -> use quotient unmodified
0x75C52 mov.l off_75DA4,r2 ; 0xFFFF2150
0x75C54 mov.w word_75CCE,r0 ; 0x848
0x75C56 mov.b @(r0,r2),r7                     ; byte 0xFFFF2998
0x75C5A tst   r0,r0
0x75C5C bt    loc_75C70                       ; zero -> r6 = -1
0x75C5E shll2 r6 (x3) ; 0x75C66 shll r6       ; r6 = quotient * 128
0x75C68 jsr sub_21BE4                         ; r0 = byte 0xFFFF2998 (divisor), r1 = quotient*128
0x75C6C bra loc_75C78 ; 0x75C6E mov r0,r6
loc_75C70 0x75C70 mov #-1,r2 ; 0x75C74 extu.b r2,r6     -> 255
loc_75C76 0x75C76 mov #0,r6                             -> 0
loc_75C78 0x75C78 mov #-1,r2 ; extu.b -> 255
          0x75C7C cmp/hi r2,r6                          ; unsigned clamp to 255
          0x75C80 mov r6,r2
          0x75C82 mov r2,r6
0x75C84 mov.l off_75DA8,r2 ; 0xFFFF3454
0x75C86 mov #h'24,r0
0x75C88 lds.l @r15+,pr
0x75C8A rts
0x75C8C mov.b r6,@(r0,r2)     ; -> byte 0xFFFF3478
```
`sub_21BE4` (0x21BE4) is an unsigned divide: `tst r0,r0` -> `0x21BE8 bt loc_21C6E`; zero divisor
writes `0x44E` to `0xFFFF983C` (`0x21C6E`–`0x21C74`) and returns `0`. Otherwise `div0u` + 8 × `div1`
with divisor `r0<<8` against `r1`, returning the quotient (`0x21C0E extu.b r1,r0` on the short path,
`0x21C64 extu.w r1,r0 / 0x21C66 add r2,r0` on the wide path). Both the table value and
`word 0xFFFF8494` are pre-scaled by `<<8` (0x75C46 and 0x21BF2), so the first quotient is
`word 0xFFFF8494 / table_value`, 0..255.

Static configuration: ROM byte `0x87CA = 0x34` -> bit `0x10` **set**, so the rescale branch is the
statically-taken path; the runtime test is only `byte 0xFFFF2998 != 0`, in which case
`result = (quotient * 0x80) / byte 0xFFFF2998`, then the `0..255` clamp.

**No value is returned to the caller**: at `rts` `r0 = 0x24`; only `byte 0xFFFF3478`
(`0xFFFF3454 + 0x24`) carries the result. `0xFFFF3478` also lies inside the 0x5C-byte block that the
task body copies at `0x21248`–`0x2124E` (`r2 = 0xFFFF3454`, `r1 = 0xFFFF33F8`, `r0 = 0x5C`), so the
shadow slot is `0xFFFF341C = 0xFFFF33F8 + 0x24`.

## 6. Reachable branches / values (see TSV)

| path | condition | result |
|---|---|---|
| P1 | `bit0x20(0xFFFF860B)` clear, `sub_224EC(0x86)==0` | `r6 = 0` -> `0xFFFF3478 = 0` |
| P2 | `bit0x20` clear, `sub_224EC(0x86)!=0` | `r6 = -1` -> `255` |
| P3 | `bit0x20` set, `sub_224EC(0x85)!=0` | `0` (0x75C1C) |
| P4 | `bit0x20` set, `0x85==0`, `sub_224EC(0x87)!=0` | `0` (0x75C28) |
| P5 | `bit0x20` set, `0x85==0`, `0x87==0` | table path (§4–§5) |
| P6 | `q >= 0xF000` | `r0 = 0xF000` clamp; no table read; quotient = `word 0xFFFF8494 / 61440` |
| P7 | `q = 0` | `A=0,B=25777,f=0` -> value `0` -> `sub_21BE4(0)` -> div-guard, `0xFFFF983C = 0x44E`, result `0` |
| P8 | `0x87CA bit0x10` set (static) and `byte 0xFFFF2998 != 0` | `(quotient*128)/byte 0xFFFF2998` |
| P9 | `0x87CA bit0x10` set, `byte 0xFFFF2998 == 0` | `255` (0x75C5C -> 0x75C70) |
| P10 | `0x87CA bit0x10` clear | quotient used unmodified (statically unreachable: ROM byte is 0x34) |

## 7. Corrections to the attached resolver rows

- `pre-reads` are confirmed: `0x75BFC` -> byte `0xFFFF860B` (gate), `0x75C2E` -> byte `0xFFFF85A9`
  (query). No other effective reads belong to this call.
- Three of the six reported `transforms` are **not** query transforms: `0x75C08`, `0x75C18`,
  `0x75C24` are `extu.b r4,r4` delay slots clamping the diagnostic **index** operand (`0x85/0x86/0x87`)
  for `sub_224EC`. Only `0x75BFE tst #0x20` (gate) and `0x75C32/0x75C34 extu.b r0,r5 + shll8 r5`
  (query) act on the query path.
- `kind = 2D_IMPL` is not a 2-D table: the root is a **1-D 16-point u16 vector**, and the second
  contributor is a runtime divide by `word 0xFFFF8494` plus a conditional rescale by
  `byte 0xFFFF2998`. Resolver `query join = no_exact_map_and_callsite_row` is superseded:
  the callsite query field is `0xFFFF85A9` (`0xFFFF859C + 0x0D`).
- Resolver `post-writes = []` is superseded: the only result store is `0x75C8C -> byte 0xFFFF3478`.

## 8. First meaningful consumers and bounded negatives

- `0xFFFF3478` has **no** `mov.l` pointer literal anywhere in the image and no `mov.b @(0x24,rN)`/
  `mov.b rN,@(0x24,rM)` site based on `0xFFFF3454` (full scan of all 85 `@(h'24,` sites: the only
  byte-width ones are the gbr-relative `0xC4 24`/`0xC0 24` forms at `0x1006`, `0x1012`, `0x744B6`,
  `0x7938A`, `0x7C498`, `0x7C4B4`, `0x8EF4C`, none of which establishes `gbr = 0xFFFF3454`).
  Consumer resolution is therefore bounded, not resolved.
- Known consumer surface: the periodic-copy at `0x21248`–`0x2124E` moves the 0x5C-byte
  `0xFFFF3454` block to `0xFFFF33F8`, so the value also appears at `0xFFFF341C`. `0xFFFF341C`
  occurs in the RAM-address list at `0x159B4` (image-wide address inventory table); the semantics of
  that list are not target-proven here.
- Query writer: `byte 0xFFFF85A9` is `UNDEFINED .res.b` in the LST; every `@(h'D,rN)` site near a
  `0xFFFF859C` base load is a **load** (`0x3653A`, `0x365C0`, `0x37828`, `0x3E48A`, `0x3F8F2`,
  `0x4124A`, `0x4462A`, `0x449FA`, `0x44C04`, `0x44C78`, …), not a store. No absolute-literal writer
  found; producer remains UNRESOLVED (bounded negative, approximate — the byte is read widely).
- `word 0xFFFF8494`: `UNDEFINED .res.b`-class slot; many readers (`0x20E1E`, `0x352C6`, `0x3532C`,
  `0x368F8`, `0x3691C`, `0x375C4`, `0x39FCC`, `0x3A38A`, …). Writer not established here.
- `byte 0xFFFF2998` (`0xFFFF2150 + 0x848`): `UNDEFINED .res.b`; the only in-image write to that
  offset is `0x29984 mov.b r6,@(r0,r7)` with `r0 = 0x8F` (a **different** base/offset pair); the
  `0x848` slot writer remains UNRESOLVED.
- `0xFFFF860B` bit `0x20` writer: not established (the byte is `UNDEFINED .res.b`, gbr-relative
  elsewhere as `byte_FFFF352F`-style neighbours; bit `0x08` readers annotated in the LST are a
  different consumer set).
- Physical meaning, units, and any correlation to a physical quantity: **not established**. The
  vector's non-monotonicity and the `/0xFFFF2998` rescale are recorded as target facts only.

## 9. Acceptance

- Target bytes/geometry revalidated from the BIN: 16 × BE u16 at `0x1033C`–`0x1035B`, `0xFFFF` tail
  at `0x1035C` out of extent. [x]
- Every resolver call checked at the target PC; the three mis-attributed `extu.b` "transforms" and the
  missing gate/divide/rescale/store are corrected above. [x]
- Caller arguments, branches, query field, output store and first consumer surface traced or
  explicitly bounded. [x]
- Shared readers grouped by address only; no semantic propagation across roots. [x]
- No units, names, donor semantics or XML changes. [x]
