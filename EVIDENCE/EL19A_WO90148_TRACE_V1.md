# WO90148 - 0x08620 unresolved dynamic surface trace (bounded)

**WO:** WO90148 (owner `aistudio-sh705x-worker2-wo90148-20261206`)
**Target:** VERSA f501.bin, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**Listing:** `C:\Users\Vivian\AppData\Local\Temp\opencode\wo90076\stage16.lst` (SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`)
**Manifest row:** `EVIDENCE/EL19A_84_SURFACE_ASSIGNMENT_MANIFEST_V1.tsv` (WO90148 / 0X08620).

## Target bytes / geometry (revalidated)
- ROM 0x08620 (1D/uint8 per manifest context): byte `0x32`. Context bytes: `32 00 7D 50 5A 80 00 5A 37 FF 96 32 00 00 23 65 ...`

## Actual code read (verified)
- `0x00095EDC` (sub_95E?? / region around 0x95E74-0x95F14, GBR loaded from word_95F5A=0xFFFF84B4 in nearby flow): `mov.l off_96088,r5; mov.b @(1,gbr),r0; mov.b @r5,r2; cmp/hs r2,r0` — reads U8 ROM 0x00008620 and compares it against `U8[GBR+1]` (GBR base 0xFFFF84B4 => `0xFFFF84B5`).
- Pointer literal: `off_96088` at `0x00096088` = `.data.l h'8620` (`00 00 86 20`), not a read PC.

## Branch/use (bounded)
- Preceding guards (same path): checks involve U16[FFFFB5F2-related via r1/r4/r0 offsets], thresholds from 0x8EFE/0x8706/0x8701, and flag `U8[FFFF34C1+0xCF?]` bit3 test (`mov.b @(r0,r7),r0; tst #8,r0`).
- If `U8[0xFFFF84B5] >= U8[0x08620]` (cmp/hs r2,r0, bt loc_95EFE), takes loc_95EFE path: stores byte from `0x8705` to `U8[FFFF363C+0x26]`.
- If below threshold (`U8[FFFF84B5] < 0x32`): checks `U8[FFFF363C+0x26]`; if zero, sets bit6 (`or #0x40`) in `U8[FFFFB5F2+0x0C]` (`FFFFB5E6+0x0C` path) and stores/keeps local state; if nonzero branches to loc_95F08 without that set. (Exact path-sensitive store sequence per listing lines 0x95EE6-0x95F08.)

## Resolver cross-check
- Resolver scalar row (proof=false): pc `0x95EDC`, reads `FFFF84B5, FFFFB5F2`, writes `FFFFB5F2` — consistent with observed compare/use around 0x95EDC..95EFE. Additional observed touched RAM: FFFF363C+0x26 (read/write) and FFFF34C1 flag byte; bounded note.

## Classification / unresolved boundary
- **Bounded classification:** raw U8 scalar threshold/bitmask-candidate used as compare constant (`0x32`) against `U8[FFFF84B5]`; gates a bit-set on `FFFFB5F2+0x0C` and a fallback store to `FFFF363C+0x26`. Not a table-lookup root.
- **Unresolved:** physical meaning/name/unit of 0x08620 and of FFFF84B5/FFFFB5F2/FFFF363C semantics unproven. Full function entry/caller and all producers of FFFF84B5 not exhaustively traced (bounded to resolver PC + local path). No donor semantics. No XML/ROM/LST edits.
