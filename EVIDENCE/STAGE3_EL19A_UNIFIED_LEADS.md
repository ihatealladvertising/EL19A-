# Stage 3 — EL19A Unified Multi-Axis Cross-Match Report

- **Schema:** `el19a-stage3-unified-leads-v1`
- **Target:** `EL19A` (FID `8CMCKRN5`, SHA-256 `bfe037e8e6c389e2...`)
- **Target Scope:** `291` `TARGET_CANDIDATE` tables (`208` non-constant, `167` unresolved non-constant, `30` missing from Release 1 XML)
- **LST Byte Verification:** `291` SHA-256 verified (`0` mismatches)
- **Stage-1 Expanded XML Corpus:** `312` XML docs (`6876` tables)
- **WO70046 V6 Monotonic Anchor Chain:** `13` anchored EL19A<->V6 points across `4614` V6 A2L objects
- **Local Donor SH705x ROMs:** GTR_1JF51A (`8SMF9TDE`, 379 tables), Juke_1TV1B (`0KHDCFDZ7`, 581 tables)
- **EMS3110 / M4R Cross-Arch Vectors:** m4r746 (428 vectors), m4r712 (315 vectors), kangoo_rd89 (370 vectors)
- **541-ROM Full-Corpus Base Objects Attached:** `False` (`0` images, `0` rows)

## Priority Tiers & Signal Coverage (Unresolved Non-Constant)

- `T1_UNRESOLVED_MULTI_AXIS_HIGH_PRIORITY`: **6**
- `T2_UNRESOLVED_SINGLE_AXIS_LEAD`: **14**
- `T3_RESOLVED_OR_RELEASE1_BASELINE`: **180**
- `T4_UNMATCHED_OR_CONSTANT_QUEUE_TRACE`: **91**

Signal hits across the unresolved non-constant cohort:
- `Juke_1TV1B` exact payload matches: **38**
- `GTR_1JF51A` exact payload matches: **34**
- `V6` A2L exact payload symbol links: **13**
- Stage-1 XML pinned exact crosswalk matches: **0**
- Stage-1 XML same-address + compatible geometry leads: **0**
- `WO70046` tight monotonic bracket candidates: **112**
- `M4R`/`Kangoo` EMS3110 normalized shape / `r >= 0.990` leads: **34**

## Top 25 Unresolved Multi-Axis & Priority Leads (`is_target_proof=False`)

| Addr | Dim | R1? | Score | Tier | Exact Donors / V6 / 1TV1B / 1JF51A | Top XML Lead | Top WO70046 Bracket | Top M4R Lead |
|------|-----|-----|-------|------|------------------------------------|--------------|---------------------|--------------|
| `0x0DE6E` | `16x1` (uint8) | `False` | **58.0** | `T1` | R=0, 1TV1B=1, 1JF51A=1, V6=mADVPIAT | - | DIRECT_ANCHOR_NODE | - |
| `0x1074C` | `8x1` (uint16) | `False` | **55.0** | `T1` | R=57, 1TV1B=2, 1JF51A=2 | - | mTVTBASE (0x0DCCA) | - |
| `0x1075C` | `8x1` (uint16) | `False` | **55.0** | `T1` | R=57, 1TV1B=2, 1JF51A=2 | - | mTVTBASE (0x0DCCA) | - |
| `0x10AC4` | `16x1` (uint16) | `False` | **55.0** | `T1` | R=95, 1TV1B=1, 1JF51A=1 | - | mTVSTHH (0x0DCAA) | - |
| `0x0F952` | `8x1` (uint16) | `False` | **43.0** | `T1` | R=95, 1TV1B=0, 1JF51A=1 | - | mTVTBASE (0x0DCCA) | - |
| `0x1063C` | `8x1` (uint16) | `False` | **30.0** | `T1` | R=0, 1TV1B=1, 1JF51A=1 | - | mTVTBASE (0x0DCCA) | - |
| `0x1108A` | `8x1` (uint16) | `False` | **47.0** | `T2` | R=57, 1TV1B=2, 1JF51A=1 | - | UNBRACKETED | - |
| `0x0E8B0` | `8x1` (uint8) | `False` | **26.0** | `T2` | R=0, 1TV1B=0, 1JF51A=0 | - | mTFLTW (0x0D0CE) | Ctp_tco_pinj_fim (r=1.0) |
| `0x0BB56` | `16x16` (uint16) | `False` | **22.0** | `T2` | R=0, 1TV1B=4, 1JF51A=2 | - | UNBRACKETED | - |
| `0x0E9E4` | `8x1` (uint8) | `False` | **22.0** | `T2` | R=0, 1TV1B=0, 1JF51A=0 | - | mTISCCTP (0x0D2A2) | - |
| `0x11744` | `16x16` (uint16) | `False` | **22.0** | `T2` | R=0, 1TV1B=4, 1JF51A=2 | - | UNBRACKETED | - |
| `0x10CC2` | `16x1` (uint16) | `False` | **20.0** | `T2` | R=0, 1TV1B=3, 1JF51A=0 | - | mTVSTHH (0x0DCAA) | - |
| `0x0E2ED` | `16x1` (uint8) | `False` | **16.0** | `T2` | R=0, 1TV1B=0, 1JF51A=0 | - | mCALID (0x0C8B7) | - |
| `0x0E434` | `8x1` (uint8) | `False` | **16.0** | `T2` | R=0, 1TV1B=0, 1JF51A=0 | - | mCDLYNEJ (0x0C911) | - |
| `0x0E43C` | `16x1` (uint8) | `False` | **16.0** | `T2` | R=0, 1TV1B=0, 1JF51A=0 | - | mCALID (0x0C8B7) | - |
| `0x0E590` | `8x1` (uint8) | `False` | **16.0** | `T2` | R=0, 1TV1B=0, 1JF51A=0 | - | mCDLYNEJ (0x0C911) | - |
| `0x0EB78` | `16x1` (uint8) | `False` | **16.0** | `T2` | R=0, 1TV1B=0, 1JF51A=0 | - | mTITAC0WO (0x0D2FA) | - |
| `0x10FFA` | `8x1` (uint16) | `False` | **16.0** | `T2` | R=0, 1TV1B=0, 1JF51A=0 | - | mTTGTGIN (0x0F33E) | - |
| `0x12A4E` | `16x1` (uint16) | `False` | **12.0** | `T2` | R=0, 1TV1B=3, 1JF51A=0 | - | UNBRACKETED | - |
| `0x12D18` | `16x1` (uint16) | `False` | **12.0** | `T2` | R=0, 1TV1B=3, 1JF51A=0 | - | UNBRACKETED | - |

> **Epistemic Boundary:** All donor XML/A2L/ROM/WO70046/M4R entries are strictly non-authoritative leads (is_target_proof=False). Stage 4 disassembly/reader verification is required before promoting any semantic name, scaling, or axis meaning into EL19A Release 2.
