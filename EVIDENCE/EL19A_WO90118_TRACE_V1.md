# WO90118 - UNM_083 paired-byte reader trace (closure by existing WO97 evidence)

**WO:** WO90118 (owner `aistudio-sh705x-worker2-wo90118-20261206`)
**Target:** VERSA f501.bin, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**Listing:** `C:\Users\Vivian\AppData\Local\Temp\opencode\wo90076\stage16.lst` (SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`)

## Disposition
**CLOSED as already satisfied by existing evidence (no-repeat / no duplicate analysis).**

WO97 (`CONTROL/WO97.md`, CLOSED by `buffy-local-wo97-20261206`) covered the exact same target: UNM_083 at 0x09687. Existing evidence read back on `main`:
- `EVIDENCE/EL19A_WO97_TRACE_V1.md`
- `EVIDENCE/EL19A_WO97_TRACE_V1.tsv`

## Independent verification (bounded, this WO)
- Target bytes verified against pinned ROM: `0x09686: 00 80` (UWORD_BE 0x0080), `0x09688: 00 20` (UWORD_BE 0x0020), context `0x09680: 00 5B 00 64 06 00 00 80 00 20 0C 00 FF FF 00 00`.
- The byte named by WO/WO90043 (`0x09687 = 0x80`) is the low byte of UWORD[0x09686]=0x0080.
- Actual data-read PCs (per WO97, consistent with listing/ROM): `0x00059FA8` in `sub_59FA2` reads UWORD `@0x09686` via `mov.w @r4,r6` (r4 loaded from `off_5A018` = `0x00009686`); `0x00039B18` in `sub_39B10` reads UWORD `@0x09688` via `mov.w @r5,r2` (r5 loaded from `off_39BB0` = `0x00009688`). Pointer-literal locations `0x0005A018` / `0x00039BB0` are not read PCs.
- Base/selector: not GBR-indexed byte reads; these are absolute pointer-literal word loads. No direct UBYTE read of `0x09687` found; 0x80 is used as part of UWORD 0x0080 (additive term into U16[FFFF1D36] path in sub_59FA2 case 3) and adjacent 0x0020 is a threshold against U16[FFFF8534+0x24] in sub_39B10.
- No-repeat boundary honored: UNM_082 not re-traced; WO97 analysis not duplicated.

## Unresolved (unchanged from WO97)
Callers/reachability of sub_59FA2 case-3 path and sub_39B10; no proven direct UBYTE access to 0x09687; downstream physical meaning of FFFF1D36/FFFF1EBD consumers not established. No XML/ROM/LST edits.
