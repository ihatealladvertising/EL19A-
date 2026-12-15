# WO90262 Final 8-Row Closure — Bounded Target ROM and LST Verification

**Status:** CLOSED — BOUNDED COMPLETE (RECORD_ONLY). No XML, ROM, LST, A2L, or calibration edits.
**Target ROM:** `VERSA f501.bin` (SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`).
**Pinned LST:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip` member LST (SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`).
**Updated TSV:** `EVIDENCE/EL19A_V20_COMPU_AUDIT/v20_candidate_callsite_dispositions_remaining73_v1.tsv` (`73/73` rows audited; `0` remaining `NOT_RECHECKED`).

## Verified Results for the Final 8 Rows

| Table | Type / Extent | Verified ROM Payload | Caller / Helper / Call PC | Verified Target Z-Result Arithmetic & First Store | Audit Disposition |
|---|---|---|---|---|---|
| `0x0A452` | `8x8` `uint8` | `80..100` (`7` unique, `VARIABLE_NONZERO`) | `sub_AEE10` / `sub_22C00` @ `0xAEE4C` (`Y=FFFF85A4`, `X=FFFF84BA`) | Staged raw `U8[FFFF130B+arg_R4]` (`0xAEE5C`), `extu.b` (`0xAEE5E`), `mul.l` by `(U8[FFFF1012]-128)`, `<<8`, `/100` via `sub_21AC0` (`0xAEE66`), `+0x8000`, clamped `[0,0xFFFF]`, stored `U16[FFFF16FC]` (`0xAEE86`). Falsifies `mTAMADRET` (`raw-128`) on `0x0A452`. | Keep raw; unsigned `/100` ratio factor; no `%` or `deg` promotion. |
| `0x0B756` | `8x8` `uint16` | `32776..32868` (`31` unique, `VARIABLE_NONZERO`) | `sub_39FB8` / `sub_22CF8` @ `0x39FE2` (`X=FFFF85B2`, `Y=FFFF8494`) | Stored direct U16 to `U16[FFFF86E2]` (`0x39FE6`, `GBR=FFFF86D4`); sibling `0x0B7D6` -> `U16[FFFF86E0]` (`0x39FFA`). Values sit `0x8008..0x8064`; no caller `*0.002` transform. | Keep raw; offset-centered UWORD, unit unresolved. |
| `0x0E4D4` | `4x1` `uint8` | `[255, 144, 102, 83]` (`VARIABLE_NONZERO`) | `sub_76736` / `sub_22DE0` @ `0x7694C` (`GBR=FFFF1054`) | Staged `U8[FFFF1092]` (`0x76950`), `extu.b` (`0x76954`), `mul.l` with `U8[FFFF12D5]` (`0x76962`), five `shar r2` (`>>5 = /32 = *0.03125`) at `0x7696A-0x76972`, clamped `[0,255]`, stored `U8[FFFF1093]` (`0x769F0`). | Target-proven dimensionless Q3.5 gain ratio `raw/32`; keep raw in V19 (0 physical unit promotion). |
| `0x0E708` | `8x1` `uint8` | `[255,255,255,255,178,143,127,79]` (`VARIABLE_NONZERO`) | `sub_45160` / `sub_22DF8` @ `0x452EE` (`query=U8[FFFF11BC]`) | **Erratum fixed:** NOT a dead store. `extu.b r2, r5` (`0x452F6`) passes result into `r12 * U8[FFFF11B9] * r5` (`0x45308 mul.l`), `/0x1400` (`5120`) via `sub_21AC0` (`0x4530A`), clamped `<=255`, stored `U8[FFFF14F7]` (`0x4531E`), staged `U8[FFFF11BD]` (`0x452F8`). | Keep raw; M4R-quarantined, composite `/5120` product only. |
| `0x0F12E` | `8x1` `uint8` | `[154,145,137,130,123,118,113,108]` (`VARIABLE_NONZERO`) | `sub_76736` / `sub_22DF8` @ `0x7689E` (`query=U8[FFFF851E]`) | Stored `U8[FFFF14C4]` (`0x768A8`), multiplied into 3-factor product `(0x0E9FC * 0x0F12E * 0x0EE96)` (`0x768D2-0x768D6`), shifted `>>14` (`shlr8 + 3*shlr2` at `0x768DA-0x768E0`), clamped `<=255`, stored `U8[FFFF12EC]` (`0x768EE`). | Keep raw; M4R-quarantined, composite `>>14` scaling only. |
| `0x10954` | `16x1` `uint16` | `34341..35009` (`12` unique, `VARIABLE_NONZERO`) | `sub_6FBF6` / `sub_22F80` @ `0x6FC18` (`axis=0x0F912`, `query=U16[FFFF13D8]`) | `exts.w` (`0x6FC64`) minus `0x8000` (`0x6FC6C`) stored at `U16[FFFF27DA]` (`0x6FC70`); consumed by `sub_6FADC` as envelope ceiling. Offset matches `raw-32768`; `*0.1` Nm scale unproven. | Keep raw with signed-centering metadata only; do not promote Nm. |
| `0x1109A` | `16x1` `uint16` | `2048..1024` (`16` unique, `VARIABLE_NONZERO`) | `sub_6AEC8` / `sub_22E7C` @ `0x6AF50` (`query` via `sub_21BE4`) | Stored direct U16 to `U16[FFFF1054+0x5D0]=U16[FFFF1624]` (`0x6AF58`); no downstream direct LST reader found, no `/1024` conversion proven. | Keep raw; M4R-quarantined. |
| `0x12D98` | `16x1` `uint16` | `2048..1024` (`16` unique, `VARIABLE_NONZERO`, twin of `0x1109A`) | `sub_6A01C` / `sub_23128` @ `0x6A0A0` (`query` via `sub_21BE4`) | Stored direct U16 to `U16[FFFF1054+0x72E]=U16[FFFF1782]` (`0x6A0A8`); no downstream direct LST reader found, no `/1024` conversion proven. | Keep raw; M4R-quarantined. |

## Updated Denominator Accounting (`73/73` Remaining Active Candidates)
- Remaining active candidates audited: **73 / 73** (`41 UBYTE` + `32 UWORD`, `0 NOT_RECHECKED`).
- Target-proven dimensionless ratios identified across the 73-row batch: **3** (`0x10286` Q0.16 blend weight `raw/65536`, `0x108B4` Q0.16 IIR weight `raw/65536`, and `0x0E4D4` Q3.5 gain multiplier `raw/32` — dimensionless gain only; XML integration unchanged).
- Signed-centering metadata only (`raw - 32768`, no physical unit): **1** (`0x10954`).
- Physical engineering-unit promotions (`%`, `deg`, `ms`, `RPM`, `L/min`, `°C`, `Nm`, `N`): **0**.
