# WO90191 — Trace 0x100DE in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90191.

## Root

`0x100DE`, 32 bytes / 16 big-endian uint16 entries:

```
00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00
00 00 00 00 00 2c 00 67 00 a1 01 16 01 68 01 e8
```

Values: `0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 44, 103, 161, 278, 360, 488`.

Extent/width/endian match the resolver's `uint16 16x1` (16 entries × 2 bytes, big-endian); no padding.

## Caller sub_4122C (entry 0x0004122C)

The function sets `gbr = 0xFFFF1054` from `off_412A0` at `0x00041230`. Two sequential table reads occur:

**First lane (different root 0x100BE, for context):**
- `r6 = 0xFFFF84B4` (`word_41294`), `r4 = 0x100BE` (`0x00041236`).
- `r5 = extu.b(byte @ FFFF84B4+4 = FFFF84B8)` then `shll8`; `jsr @r6` → `sub_22E7C` at `0x00041240`, delay-slot `extu.w r5,r5`.
- Result stored at `0xFFFF1860+0x18 = 0xFFFF1878` (`0x00041248`).

**Second lane — root 0x100DE:**
- `r6 = 0xFFFF859C` (`word_41296`), `r0 = byte @ FFFF859C+0xD = FFFF85A9` (`0x0004124A`).
- `r4 = 0x100DE` (`mov.l off_412B0,r4` at `0x0004124C`).
- `r5 = extu.b(r0)`; `shll8 r5` (`0x00041250`) → query = RAM byte × 256.
- `r6 = 0x22E7C`; `jsr @r6` at `0x00041254` with delay-slot `extu.w r5,r5` (query zero-extended).
- Result `r0` stored to `gbr+0x4A` = `0xFFFF109E` at `0x0004125A`; `r0` also copied to `r2` as `extu.w`.

This confirms the catalog row: reader `0x41254 (sub_411FC:sub_22E7C)`, query `r5 <- FFFF85A9`, destination `FFFF109E:w@4125A`.

## Helper sub_22E7C and table geometry

- `sub_22E7C` (`0x00022E7C`): `r5 = extu.w`; if `r5 >= 0xF000` it returns `mov.w @(0x1E,r4),r0` (entry 15) and exits.
- Otherwise it jumps to `loc_234EC`, which shifts the query and uses `r4` as a 16-bit table base, reading a pair of adjacent uint16 entries (`mov.w @r4,r1` / `mov.w @(2,r4),r0`) and interpolating through `sub_231C8`.
- With `query = byte<<8`, the integer table index is the top nibble of the 16-bit query (0..15) and the low 12 bits are the interpolation fraction; the `>=0xF000` gate clamps the top index to entry 15.
- Result lane therefore accesses one or two entries of the 16×uint16 root, depending on the RAM byte. Geometry is consistent with `16x1`; no 2-D shape is proven.

## Arithmetic chain and stores

At `0x0004125C`-`0x00041280`:
- `r2 = extu.w(result2)`.
- `r0 = word @ FFFF1860+0x18 = 0xFFFF1878` (first lane result), `r5 = extu.w(r0)`.
- `r5 = r5 + r2`; capped to `0xFFFF` via `cmp/hi 0xFFFF` at `0x00041268` (no add-carry extension; saturation at 0xFFFF).
- Store `gbr+0x48` = `0xFFFF109C` (`0x00041270`).
- `r0 = word @ gbr+0x76 = 0xFFFF10CA` (previous value), `r4 = extu.w(r0)`.
- `cmp/gt r2,r4` at `0x00041278`: when `FFFF10CA > sum`, the sum is kept; otherwise `FFFF10CA` is kept. Net effect: `FFFF10CC = min(FFFF10CA, capped sum)`.
- Store `gbr+0x78` = `0xFFFF10CC` (`0x00041280`), then `rts` (`0x00041286`).

## Consumers

- `0xFFFF10CC` is read at `0x00068916` (`mov.w @((word_FFFF10CC - h'FFFF1054),gbr),r0`) and feeds the bounded arithmetic producing `0xFFFF1630`/`0xFFFF1632` at `0x00068940`/`0x00068972` (existing audited chain; not re-derived here).
- No direct named reference to `0xFFFF109C` or `0xFFFF109E` exists elsewhere in the LST; their consumers are unresolved (bounded negative on direct literal references only).
- `0xFFFF1878` appears only as a RAM declaration in the LST; it is reached through the `0xFFFF1860` pointer base.

## Branch coverage

- First lane: always executed at function entry, query from `0xFFFF84B8`, root `0x100BE`.
- Second lane (0x100DE): always executed after the first; query from `0xFFFF85A9`, root `0x100DE`.
- Helper branch: `query >= 0xF000` → direct last entry; `query < 0xF000` → `loc_234EC` interpolation.
- No branch-bounded no-read path for the 0x100DE lane.

## Disposition

RECORD_ONLY. No XML, ROM, LST or scanner changes.

## Unresolved

- Physical meaning/units of the 16-entry root and of the 0xFFFF85A9 query byte; no physical name inferred.
- Provenance of the RAM bytes at `0xFFFF84B8` and `0xFFFF85A9` (not exhaustively traced; they are snapshot bytes in shared RAM).
- Identity of the first-lane root `0x100BE` and its relationship to `0x100DE` (separate roots; no semantic transfer made).
- Consumers of `0xFFFF109C` and `0xFFFF109E`.
- Exact interpolation arithmetic inside `sub_231C8` (only the table-index/fraction model is established).
