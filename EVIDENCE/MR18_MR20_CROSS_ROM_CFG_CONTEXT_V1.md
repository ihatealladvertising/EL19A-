# MR18 & MR20 Cross-ROM SH-2 CFG Context & V22 Query/Sink Bridge (V1)

**Scope:** `RECORD_ONLY` automated SH-2 CFG helper-call tracing across all 9 SH7058 MR18/MR20 images (`EL19A`, `EL13A`, `8W83B`, `EM43A`, `Qashqai 1TRKH1HN6`, `BB13D`, `9AH3E`, `4ME6B`, `9SA1A`, `3HN8A`) plus `EE310` (`SH705520N` control). No ROM, XML, Finding, or `CONTROL/` file was edited. Every cross-ROM donor link has `is_target_proof=false`.

## 1. EL19A V22 Query/Sink Reconciliation Delta
- **Total V22 tables:** `374` (`294` with resolved SH-2 query source; `211` with post-call `R0` RAM/GBR store).
- **V22 raw-axis roots:** `115` (`107 / 115` with resolved SH-2 query source; `82 / 115` with post-call `R0` store).
- **Unique active raw axes (`>=8B`):** `102` (`96 / 102` now carry resolved EL19A SH-2 query RAMs, reducing the prior `75` unresolved axes!).
- **EL19A V22 tables matched in >=1 MR20 CFG callsite (exact non-trivial payload):** `115` tables; `120` roots matched via exact CFG child axis.

## 2. Per-Image SH-2 CFG & Peripheral Telemetry (`MR18_MR20_CROSS_ROM_CFG_SUMMARY_V1.tsv`)

| ROM | Role | CPU | FID | Helpers | CFG Calls | Q1 Resolved | Post-Call Stores | V22 Linked Calls | V22 Tables / Axes Hit | Periph MMIO |
|---|---|---|---|---:|---:|---:|---:|---:|---|---|
| `EL19A` | `MR18DE_MT` | `SH705822N` | `8CMCKRN5` | 34 | 1074 | 680 (63.3%) | 470 (43.8%) | 785 | 224 / 131 | 261 |
| `EL13A` | `MR18DE_CVT` | `SH705822N` | `8CMCKRN5` | 34 | 1074 | 680 (63.3%) | 470 (43.8%) | 737 | 191 / 123 | 261 |
| `8W83B` | `MR18DE_AT` | `SH705822N` | `8CMCDVN3` | 34 | 1085 | 690 (63.6%) | 479 (44.1%) | 730 | 186 / 121 | 255 |
| `EM43A` | `MR18DE_07_VERSA` | `SH705822N` | `6CMCAZNP2` | 35 | 1082 | 690 (63.8%) | 474 (43.8%) | 742 | 200 / 116 | 265 |
| `Qashqai` | `MR20DE_2006` | `SH705828N` | `1TRKH1HN6` | 37 | 1286 | 1111 (86.4%) | 651 (50.6%) | 486 | 90 / 80 | 291 |
| `BB13D` | `MR20DE_MT` | `SH705828N` | `2TRKHB4N6` | 37 | 1299 | 1113 (85.7%) | 652 (50.2%) | 482 | 90 / 80 | 295 |
| `9AH3E` | `MR20DE_CVT` | `SH705828N` | `2TRKHB4N6` | 37 | 1299 | 1113 (85.7%) | 652 (50.2%) | 490 | 92 / 84 | 295 |
| `4ME6B` | `MR20DE_DAT` | `SH705828N` | `2XHK1Q4DP` | 38 | 1442 | 1236 (85.7%) | 738 (51.2%) | 474 | 76 / 83 | 313 |
| `9SA1A` | `MR20DE_DAT` | `SH705828N` | `5X11MUNN0` | 38 | 1389 | 1203 (86.6%) | 675 (48.6%) | 474 | 97 / 77 | 310 |
| `3HN8A` | `MR20DE_DISPUTED` | `SH705828N` | `4XH5EYFT3` | 37 | 1369 | 1160 (84.7%) | 667 (48.7%) | 410 | 69 / 73 | 327 |
| `EE310` | `MR18DE_MT_SH7055` | `SH705520N` | `4CMC2LPDA` | 0 | 0 | 0 (0.0%) | 0 (0.0%) | 0 | 0 / 0 | 0 |

## 3. Outputs & SHA-256 Pins
- `/app/applet/EVIDENCE/EL19A_V22_CFG_QUERY_SINK_JOIN_V1.tsv` — SHA-256 `5a520cd133091ecae87a0f7b468880cf70ce27e81edfd4e207313155d23d767d`
- `/app/applet/EVIDENCE/MR18_MR20_V22_LINKED_CFG_CONTEXT_V1.tsv` (`5025` donor-linked CFG callsites) — SHA-256 `26106f450fc193950264bca1421c3d94f0b987ab5d2c5a36c8977678c2d4662f`
- `/app/applet/EVIDENCE/MR18_MR20_CROSS_ROM_CFG_SUMMARY_V1.tsv` — SHA-256 `420625aeb744b7029e9c3594bf1c5e3ec65ea190c212abf33a71553319436734`
