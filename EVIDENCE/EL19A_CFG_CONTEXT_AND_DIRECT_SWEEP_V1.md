# EL19A Stage-1 CFG 1,074-Call Context, Direct-Reader, and Peripheral Sweep (V1)

**Scope:** `RECORD_ONLY` automated target-side extraction from pinned `VERSA f501.bin`, Stage-16 `.lst`, and `EL19A_SH7058_tunable_v22.xml`. No ROM, XML, Finding, or `CONTROL/` files were edited.

## Pinned Inputs & Outputs
- **Target ROM:** `/app/applet/VERSA f501.bin` (`1,048,576` B), SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` (pinned match: `True`)
- **V22 XML:** `/app/applet/CALIBRATIONS/EL19A_SH7058_tunable_v22.xml`, SHA-256 `82a279cafe45fe5313ae3c14b7bdf275e36f34debb62a1d1d36de4b241f9b553` (pinned match: `True`)
- **Outputs:**
  - `/app/applet/EVIDENCE/EL19A_CFG_1074_CONTEXT_SWEEP_V1.tsv` — SHA-256 `d20c97bfdec882ff042e72344061f047a5f705e8ff9f5d6f45c2e3e201c420fe`
  - `/app/applet/EVIDENCE/EL19A_DIRECT_READER_AND_PERIPHERAL_SWEEP_V1.tsv` — SHA-256 `cdc75041e5f6ed9112de9697023f08ea5dbe6b9f61d84a1e1edbc76548209590`

## 1. Stage-1 CFG 1,074-Call Context Expansion
- **Total helper calls traced:** `1074` across `213` routines (`376` unique ROM tables).
- **Query1 (R5/R6/R7) resolved beyond bare arg:** `680 / 1074` (`63.3%`).
- **Query2 (3D R6 / stack arg5) resolved:** `81 / 93` (`87.1%` of 3D calls).
- **Path branch gates captured:** `604 / 1074` (`56.2%`).
- **Post-call `R0` RAM/GBR result stores captured:** `470 / 1074` (`43.8%`).

### Stage-4 7-Row Ground-Truth Parity Check (`lookup_callsite_matrix_v2.tsv`)
- Callsites matched: **`7 / 7`**; query RAM overlap verified: **`7 / 7`**.

| Table | Call PC | Expected Query RAMs | Recovered RAMs | Post-Call Store | Overlap OK |
|---|---|---|---|---|---|
| `0x0A452` | `0xAEE4C` | `FFFF84BA,FFFF85A4` | `FFFF84BA,FFFF85A4` | `0xFFFF130B+extu.b(arg_R4)@AEE5C` | `True` |
| `0x0A0E2` | `0x43F02` | `FFFF849A,FFFF85A4` | `FFFF849A,FFFF85A4` | `0xFFFF1207@43F0A` | `True` |
| `0x0A272` | `0x37CEA` | `FFFF84A4,FFFF85DA` | `FFFF84A4,FFFF85DA` | `0xFFFF8567@37CF2` | `True` |
| `0x0A342` | `0x37BF8` | `FFFF857A,FFFF85DA` | `FFFF857A,FFFF85DA` | `0xFFFF1852@37C00;0xFFFF185A@37C0C` | `True` |
| `0x0A382` | `0x37BF8` | `FFFF857A,FFFF85DA` | `FFFF857A,FFFF85DA` | `0xFFFF1852@37C00;0xFFFF185A@37C0C` | `True` |
| `0x0B756` | `0x39FE2` | `FFFF8494,FFFF85B2` | `FFFF8494,FFFF85B2` | `0xFFFF86E2@39FE6` | `True` |
| `0x0B7D6` | `0x39FF4` | `FFFF8494,FFFF85B2` | `FFFF8494,FFFF85B2` | `0xFFFF86E0@39FFA` | `True` |

### Top 15 Query RAM Sources Across the 1,074 Calls
| RAM Address | Call Count |
|---|---:|
| `0xFFFF84B8` | 69 |
| `0xFFFF85A9` | 34 |
| `0xFFFF85A4` | 28 |
| `0xFFFF1640` | 28 |
| `0xFFFF85B2` | 20 |
| `0xFFFF849A` | 16 |
| `0xFFFF8494` | 14 |
| `0xFFFF85A8` | 12 |
| `0xFFFF84FE` | 12 |
| `0xFFFF9878` | 12 |
| `0xFFFF1000` | 10 |
| `0xFFFF84BF` | 9 |
| `0xFFFF1D3B` | 9 |
| `0xFFFF13D8` | 9 |
| `0xFFFF85DA` | 8 |

### Top 15 Post-Call Staging/Sink RAM Destinations
| RAM / GBR Target | Store Count |
|---|---:|
| `0xFFFF161A` | 27 |
| `0xFFFF115A` | 13 |
| `0xFFFF2A58` | 12 |
| `0xFFFF110E` | 9 |
| `0xFFFF1324` | 9 |
| `0xFFFF33C0` | 6 |
| `0xFFFF154A` | 6 |
| `0xFFFF285D` | 5 |
| `0xFFFF18CE` | 4 |
| `0xFFFF857A` | 4 |
| `0xFFFF8548` | 4 |
| `0xFFFF138C` | 4 |
| `0xFFFF13F0` | 4 |
| `0xFFFF1ACE` | 4 |
| `0xFFFF85C4` | 4 |

## 2. Direct-ROM-Reader & V22 Non-Helper Reconciliation
- **Full `sh705x_direct` CFG scan executed:** `False`
- **V22 1D scalars matched via direct/displaced ROM reads:** **`40 / 40`** (`100.0%`).
- **V22 non-constant 2D/3D tables absent from helper CFG matched directly:** **`18 / 18`** (`100.0%`).

## 3. Whole-ROM SH7058 Peripheral MMIO Access Map (`0xFFFFE000–0xFFFFFFFF`)
- **Distinct peripheral registers observed:** `261`

| SH7058 Peripheral Subsystem | Distinct Registers |
|---|---:|
| `SH7058_ONCHIP_REG` | 178 |
| `PORT_PFC_IO` | 28 |
| `ATU_II_TIMER` | 22 |
| `SCI` | 15 |
| `DMAC` | 7 |
| `HCAN_OR_PERIPH` | 5 |
| `INTC` | 4 |
| `ADC` | 2 |
