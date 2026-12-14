# WO90271-WO90275 Unresolved & Differing-Root Adjudication Queue v1

Priority ledger extracted from `EVIDENCE/EL19A_V22_CFG_QUERY_SINK_JOIN_V1.tsv` after 99/99 packet graph ingestion.

| Priority Tier | Count | Description |
|---|---:|---|
| `TIER1_EL13A_DIFF_RAW_AXIS_ROOT` | 15 | `EL19A != EL13A` differing raw-axis roots (`is_raw_axis_root=true`) |
| `TIER2_EL13A_DIFF_UNRESOLVED_QUERY` | 28 | `EL19A != EL13A` non-root rows still lacking a resolved query cell |
| `TIER3_UNRESOLVED_QUERY_NONCONST` | 47 | Non-constant V22 surfaces matching EL13A but missing a resolved query cell |
| **Total queued** | **90** | Across `WO90271`-`WO90275` |

## Breakdown by Work Order
| WO | Queued Surfaces |
|---|---:|
| `WO90271` | 53 |
| `WO90272` | 4 |
| `WO90273` | 10 |
| `WO90274` | 5 |
| `WO90275` | 18 |

## Tier 1: All `EL19A != EL13A` Differing Raw-Axis Roots (15)
| WO | Table | Type | Dims | Query Resolved | MR20 CFG Hits | V22 Label |
|---|---|---|---|---|---|---|
| `WO90271` | `0x0AFF2` | `3D` | `4x4` | `true` | `—` | RAW_0x0AFF2_3D_AXIS_uint8_4x4 [EL13A-DIFF] |
| `WO90271` | `0x0C0D6` | `3D` | `16x16` | `true` | `—` | RAW_0x0C0D6_3D_AXIS_uint16_16x16 [EL13A-DIFF] |
| `WO90271` | `0x0F0C2` | `2D` | `1x8` | `true` | `—` | RAW_0x0F0C2_2D_AXIS_uint8_8x1 [EL13A-DIFF] |
| `WO90271` | `0x0F276` | `2D` | `1x8` | `true` | `—` | RAW_0x0F276_2D_AXIS_uint8_8x1 [EL13A-DIFF] |
| `WO90271` | `0x0F326` | `2D` | `1x8` | `true` | `—` | RAW_0x0F326_2D_AXIS_uint8_8x1 [EL13A-DIFF] |
| `WO90271` | `0x10286` | `2D` | `1x16` | `true` | `—` | Q0.16 Blend Weight (Unitless; SH7058 Target) (0x10286) |
| `WO90271` | `0x10BC8` | `2D` | `1x8` | `true` | `—` | RAW_0x10BC8_2D_DATA_UWORD_8x1 [SH7058-TARGET; EFFECTIVE-ZERO; RAW |
| `WO90271` | `0x121C4` | `3D` | `16x16` | `true` | `—` | Weighted Correction Surface A Mirror [SH7058-CONSENSUS] (0x121C4) |
| `WO90271` | `0x123C4` | `3D` | `16x16` | `true` | `—` | Weighted Correction Surface B Mirror [SH7058-CONSENSUS] (0x123C4) |
| `WO90273` | `0x0B012` | `3D` | `16x16` | `true` | `—` | Knock Slice Map 1 (16x16) [SH7058-TARGET] (0B012) |
| `WO90273` | `0x0B112` | `3D` | `16x16` | `true` | `—` | Knock Slice Map 2 (16x16) [SH7058-TARGET] (0B112) |
| `WO90273` | `0x0B212` | `3D` | `16x16` | `true` | `—` | Knock Slice Map 3 (16x16) [SH7058-TARGET] (0B212) |
| `WO90273` | `0x0B756` | `3D` | `8x8` | `true` | `—` | Accumulator Correction Surface [SH7058-CONSENSUS] (0x0B756) |
| `WO90275` | `0x0D456` | `3D` | `16x16` | `true` | `—` | Weighted Correction Surface A [SH7058-CONSENSUS] (0x0D456) |
| `WO90275` | `0x0D656` | `3D` | `16x16` | `true` | `—` | Weighted Correction Surface B [SH7058-CONSENSUS] (0x0D656) |
