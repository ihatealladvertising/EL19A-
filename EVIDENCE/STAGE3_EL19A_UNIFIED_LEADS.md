# Stage 3 — EL19A Unified Multi-Axis Cross-Match Report

- **Schema:** `el19a-stage3-unified-leads-v1`
- **Target:** `EL19A` (FID `8CMCKRN5`, SHA-256 `bfe037e8e6c389e2...`)
- **Target Scope:** `291` `TARGET_CANDIDATE` tables (`208` non-constant, `167` unresolved non-constant, `32` missing from Release 1 XML / `30` unresolved missing from Release 1 XML)
- **LST Byte Verification:** `291` SHA-256 verified (`0` mismatches)
- **Stage-1 Expanded XML Corpus:** `319` XML docs (`11616` table payload rows)
- **Stage-1 Exact Identity Bindings:** `234` exact-FID-linked docs / `435` decoded image candidates
- **XML table-bearing subset:** `155` docs, `101` exact-linked docs, `455481` placement-crosswalk rows
- **WO70046 Monotonic Anchor Chains:** V6 `13` anchored points (`4614` V6 A2L objects); Juke `13` anchored points (`7676` Juke A2L objects)
- **Local Donor SH705x ROMs:** GTR_1JF51A (`8SMF9TDE`, 381 tables), Juke_1TV1B (`0KHDCFDZ7`, 584 tables)
- **EMS3110 / M4R Cross-Arch Vectors:** m4r746 (428 vectors), m4r712 (315 vectors), kangoo_rd89 (370 vectors)
- **541-ROM Full-Corpus Base Objects Attached:** `True` (`543` images, `156169` rows, `49` components)
- **Full-Corpus Target Link:** target image present=`True`, target rows=`291`, component=`NO_MULTI_IMAGE_COMPONENT`, source SHA-256=`654476338779af6dc76fd8cedd543d5d23a09344e161b1c154d651469d0e8bf0`

## Priority Tiers & Signal Coverage (Unresolved Non-Constant)

> **Tier terminology:** T1/T2 “multi-axis” means two or more independent evidence channels (A1–A4) are active; it does not describe the physical dimensions of the EL19A table. The table geometry remains in the separate Dim column.
> **Target self-match boundary:** the 541-corpus target-exact flag is a byte-coverage check against the pinned EL19A image. It is not counted as donor image/FID/component support and is not an independent corroboration signal.

- `T1A_MISSING_R1_MULTI_AXIS`: **13**
- `T1B_R1_UNRESOLVED_MULTI_AXIS`: **79**
- `T2A_MISSING_R1_SINGLE_AXIS`: **16**
- `T2B_R1_UNRESOLVED_SINGLE_AXIS`: **53**
- `T3_FINDINGS_QUALIFIED_OR_CONSTANT`: **43**
- `T4_UNMATCHED_OR_CONSTANT_QUEUE_TRACE`: **87**

Signal hits across the unresolved non-constant cohort:
- `Juke_1TV1B` exact payload matches: **38**
- `GTR_1JF51A` exact payload matches: **34**
- `V6` A2L exact payload symbol links: **13**
- Stage-1 XML pinned exact crosswalk matches: **3**
- Stage-1 XML same-address + compatible geometry leads: **0**
- `WO70046` tight V6 monotonic bracket candidates: **112**
- `WO70046` tight Juke monotonic bracket candidates: **67**
- `M4R`/`Kangoo` EMS3110 normalized shape / `r >= 0.990` leads: **34**
- 541-image exact payload donors: **165**
- 541-image structural-component support: **139** (multi-component: **65**)

## Top Missing-from-Release-1 Unresolved Leads (`is_target_proof=False`)

| Addr | Dim | R1 Name | Score | Tier | Exact Donors / V6 / 1TV1B / 1JF51A | Top XML Lead | Top WO70046 Bracket | Top M4R Lead |
|------|-----|---------|-------|------|------------------------------------|--------------|---------------------|--------------|
| `0x0DE6E` | `16x1` (uint8) | - | **86.0** | `T1A` | 541=28 donors/7 comps, R=0, 1TV1B=1, 1JF51A=1, V6=mADVPIAT | - | DIRECT_ANCHOR_NODE | - |
| `0x1074C` | `8x1` (uint16) | - | **79.0** | `T1A` | 541=62 donors/13 comps, R=57, 1TV1B=2, 1JF51A=2 | - | mTVTBASE (0x0DCCA) | - |
| `0x1075C` | `8x1` (uint16) | - | **79.0** | `T1A` | 541=62 donors/13 comps, R=57, 1TV1B=2, 1JF51A=2 | - | mTVTBASE (0x0DCCA) | - |
| `0x10AC4` | `16x1` (uint16) | - | **79.0** | `T1A` | 541=94 donors/20 comps, R=95, 1TV1B=1, 1JF51A=1 | - | mTVSTHH (0x0DCAA) | - |
| `0x0F952` | `8x1` (uint16) | - | **67.0** | `T1A` | 541=94 donors/20 comps, R=95, 1TV1B=0, 1JF51A=1 | - | mTVTBASE (0x0DCCA) | - |
| `0x1063C` | `8x1` (uint16) | - | **54.0** | `T1A` | 541=26 donors/6 comps, R=0, 1TV1B=1, 1JF51A=1 | - | mTVTBASE (0x0DCCA) | - |
| `0x0E8B0` | `8x1` (uint8) | - | **42.0** | `T1A` | 541=4 donors/1 comps, R=0, 1TV1B=0, 1JF51A=0 | - | mTFLTW (0x0D0CE) | Ctp_tco_pinj_fim (r=1.0) |
| `0x0E9E4` | `8x1` (uint8) | - | **38.0** | `T1A` | 541=4 donors/1 comps, R=0, 1TV1B=0, 1JF51A=0 | - | mTISCCTP (0x0D2A2) | - |
| `0x0E43C` | `16x1` (uint8) | - | **35.0** | `T1A` | 541=5 donors/1 comps, R=0, 1TV1B=0, 1JF51A=0 | - | mCALID (0x0C8B7) | - |
| `0x0E590` | `8x1` (uint8) | - | **35.0** | `T1A` | 541=5 donors/1 comps, R=0, 1TV1B=0, 1JF51A=0 | - | mCDLYNEJ (0x0C911) | - |
| `0x0E2ED` | `16x1` (uint8) | - | **32.0** | `T1A` | 541=4 donors/1 comps, R=0, 1TV1B=0, 1JF51A=0 | - | mCALID (0x0C8B7) | - |
| `0x0F536` | `8x1` (uint8) | - | **32.0** | `T1A` | 541=17 donors/5 comps, R=0, 1TV1B=0, 1JF51A=0 | - | mTVTBASE (0x0DCCA) | - |
| `0x10A34` | `16x1` (uint16) | - | **32.0** | `T1A` | 541=39 donors/6 comps, R=0, 1TV1B=0, 1JF51A=0 | - | mTVSTHH (0x0DCAA) | - |
| `0x1108A` | `8x1` (uint16) | - | **71.0** | `T2A` | 541=60 donors/12 comps, R=57, 1TV1B=2, 1JF51A=1 | - | UNBRACKETED | - |
| `0x0BB56` | `16x16` (uint16) | - | **46.0** | `T2A` | 541=21 donors/4 comps, R=0, 1TV1B=4, 1JF51A=2 | - | UNBRACKETED | - |
| `0x11744` | `16x16` (uint16) | - | **46.0** | `T2A` | 541=21 donors/4 comps, R=0, 1TV1B=4, 1JF51A=2 | - | UNBRACKETED | - |
| `0x0E434` | `8x1` (uint8) | - | **26.0** | `T2A` | 541=2 donors/0 comps, R=0, 1TV1B=0, 1JF51A=0 | - | mCDLYNEJ (0x0C911) | - |
| `0x0EB78` | `16x1` (uint8) | - | **26.0** | `T2A` | 541=2 donors/0 comps, R=0, 1TV1B=0, 1JF51A=0 | - | mTITAC0WO (0x0D2FA) | - |
| `0x103AC` | `8x1` (uint16) | - | **26.0** | `T2A` | 541=6 donors/1 comps, R=0, 1TV1B=0, 1JF51A=0 | - | mTVTBASE (0x0DCCA) | - |
| `0x10FFA` | `8x1` (uint16) | - | **26.0** | `T2A` | 541=2 donors/0 comps, R=0, 1TV1B=0, 1JF51A=0 | - | mTTGTGIN (0x0F33E) | - |
| `0x10266` | `16x1` (uint16) | - | **23.0** | `T2A` | 541=5 donors/1 comps, R=0, 1TV1B=0, 1JF51A=0 | - | mTVSTHH (0x0DCAA) | - |
| `0x102FC` | `16x1` (uint16) | - | **23.0** | `T2A` | 541=9 donors/0 comps, R=0, 1TV1B=0, 1JF51A=0 | - | mTVSTHH (0x0DCAA) | - |
| `0x10CC2` | `16x1` (uint16) | - | **23.0** | `T2A` | 541=2 donors/1 comps, R=0, 1TV1B=3, 1JF51A=0 | - | mTVSTHH (0x0DCAA) | - |
| `0x1037C` | `4x1` (uint16) | - | **20.0** | `T2A` | 541=4 donors/0 comps, R=0, 1TV1B=0, 1JF51A=0 | - | mTVTCNK (0x0DD0A) | - |
| `0x1064C` | `16x1` (uint16) | - | **20.0** | `T2A` | 541=4 donors/1 comps, R=0, 1TV1B=0, 1JF51A=0 | - | mTVSTHH (0x0DCAA) | - |

## Top Release-1 Semantic-Unresolved Multi-Axis Leads (`is_target_proof=False`)

| Addr | Dim | R1 Name | Score | Tier | Exact Donors / V6 / 1TV1B / 1JF51A | Top XML Lead | Top WO70046 Bracket | Top M4R Lead |
|------|-----|---------|-------|------|------------------------------------|--------------|---------------------|--------------|
| `0x0F426` | `16x1` (uint8) | [P] Engine Speed Threshold Curve [S] mTTXN | **141.0** | `T1B` | 541=92 donors/20 comps, R=92, 1TV1B=1, 1JF51A=1, V6=mTTXNEL | - | DIRECT_ANCHOR_NODE | - |
| `0x0E9BC` | `8x1` (uint8) | [P] Engine Operating Correction Curve (0E9 | **119.0** | `T1B` | 541=97 donors/20 comps, R=97, 1TV1B=1, 1JF51A=1, V6=mTINWFT | - | DIRECT_ANCHOR_NODE | Ctp_owe_toil (r=0.99525) |
| `0x0E7D0` | `8x1` (uint8) | [P] Engine Operating Correction Curve (0E7 | **117.6** | `T1B` | 541=34 donors/5 comps, R=32, 1TV1B=1, 1JF51A=1, V6=mTFLTSP | - | DIRECT_ANCHOR_NODE | Ctp_ajs_etc_coup_clos (r=1.0) |
| `0x0E9EC` | `8x1` (uint8) | [P] Engine Operating Correction Curve (0E9 | **111.0** | `T1B` | 541=96 donors/20 comps, R=96, 1TV1B=1, 1JF51A=2, V6=mTISCTA | - | DIRECT_ANCHOR_NODE | - |
| `0x0F062` | `16x1` (uint8) | [P] Ambient Pressure Reference Curve [S] m | **111.0** | `T1B` | 541=78 donors/17 comps, R=77, 1TV1B=1, 1JF51A=1, V6=mTRPAMB | - | DIRECT_ANCHOR_NODE | - |
| `0x0F39E` | `8x1` (uint8) | [P] Engine Operating Correction Curve (0F3 | **111.0** | `T1B` | 541=89 donors/19 comps, R=89, 1TV1B=1, 1JF51A=1, V6=mTTVBHOS | - | DIRECT_ANCHOR_NODE | - |
| `0x10F2A` | `32x1` (uint16) | [P] Engine Operating Correction Curve (10F | **111.0** | `T1B` | 541=67 donors/13 comps, R=65, 1TV1B=2, 1JF51A=1, V6=mTTGADNVH | - | DIRECT_ANCHOR_NODE | - |
| `0x1100A` | `32x1` (uint16) | [P] Engine Operating Correction Curve (110 | **111.0** | `T1B` | 541=111 donors/21 comps, R=112, 1TV1B=2, 1JF51A=2, V6=mTTQH0ST | - | DIRECT_ANCHOR_NODE | - |
| `0x1104A` | `32x1` (uint16) | Y Axis Raw @ 0x1104A | [P] Engine Operatin | **111.0** | `T1B` | 541=111 donors/21 comps, R=112, 1TV1B=2, 1JF51A=2, V6=mTTQH0STH | - | DIRECT_ANCHOR_NODE | - |
| `0x0E708` | `8x1` (uint8) | [P] Engine Operating Correction Curve (0E7 | **108.5** | `T1B` | 541=21 donors/4 comps, R=20, 1TV1B=0, 1JF51A=1 | - | mCDLYNEJ (0x0C911) | ip_cur_ad_sp (r=0.99136) |
| `0x0F2A6` | `8x1` (uint8) | [P] Engine Operating Correction Curve (0F2 | **101.0** | `T1B` | 541=83 donors/18 comps, R=83, 1TV1B=1, 1JF51A=0, V6=mTTMHOS | - | DIRECT_ANCHOR_NODE | - |
| `0x0EA90` | `8x1` (uint8) | [P] Engine Operating Correction Curve (0EA | **99.0** | `T1B` | 541=43 donors/9 comps, R=42, 1TV1B=0, 1JF51A=0 | - | mTKADVA (0x0D30A) | - |
| `0x0F12E` | `8x1` (uint8) | [P] Engine Operating Correction Curve (0F1 | **87.0** | `T1B` | 541=48 donors/10 comps, R=46, 1TV1B=0, 1JF51A=1 | - | mTSATMP (0x0D8AA) | Ctp_tco_ini_i_sta (r=0.99432) |
| `0x0E7E0` | `8x1` (uint8) | [P] Engine Operating Correction Curve (0E7 | **79.0** | `T1B` | 541=87 donors/20 comps, R=88, 1TV1B=0, 1JF51A=1 | - | mTFLTW (0x0D0CE) | - |
| `0x0E924` | `16x1` (uint8) | [P] Engine Operating Correction Curve (0E9 | **79.0** | `T1B` | 541=62 donors/13 comps, R=62, 1TV1B=0, 1JF51A=1 | - | mTFVAPO (0x0D0EE) | - |
| `0x0E954` | `16x1` (uint8) | [P] Engine Operating Correction Curve (0E9 | **79.0** | `T1B` | 541=69 donors/15 comps, R=69, 1TV1B=0, 1JF51A=1 | - | mTFVAPO (0x0D0EE) | - |
| `0x0EE96` | `8x1` (uint8) | [P] Engine Operating Correction Curve (0EE | **79.0** | `T1B` | 541=48 donors/10 comps, R=46, 1TV1B=0, 1JF51A=1 | - | mTKADVA (0x0D30A) | - |
| `0x0EEDE` | `8x1` (uint8) | [P] Engine Operating Correction Curve (0EE | **79.0** | `T1B` | 541=45 donors/9 comps, R=43, 1TV1B=0, 1JF51A=1 | - | mTKADVA (0x0D30A) | - |
| `0x0E9C4` | `8x1` (uint8) | [P] Engine Operating Correction Curve (0E9 | **72.0** | `T1B` | 541=51 donors/11 comps, R=0, 1TV1B=1, 1JF51A=2 | - | mTISCCTP (0x0D2A2) | - |
| `0x0E700` | `8x1` (uint8) | [P] Engine Operating Correction Curve (0E7 | **70.5** | `T1B` | 541=21 donors/4 comps, R=20, 1TV1B=0, 1JF51A=1 | - | mCDLYNEJ (0x0C911) | - |
| `0x0F256` | `16x1` (uint8) | [P] Engine Operating Correction Curve (0F2 | **69.0** | `T1B` | 541=62 donors/13 comps, R=62, 1TV1B=0, 1JF51A=0 | - | mTRPBOST1 (0x0D872) | - |
| `0x10BE8` | `16x1` (uint16) | [P] Engine Operating Correction Curve (10B | **67.0** | `T1B` | 541=73 donors/16 comps, R=74, 1TV1B=0, 1JF51A=1 | - | mTVSTHH (0x0DCAA) | - |
| `0x10D12` | `4x1` (uint16) | [P] High-Branch Operating Gain (10D12) | **67.0** | `T1B` | 541=52 donors/11 comps, R=52, 1TV1B=0, 1JF51A=1 | - | mTVTCNK (0x0DD0A) | - |
| `0x0E4D4` | `4x1` (uint8) | [P] Idle Operating Correction Gain Curve ( | **64.75** | `T1B` | 541=32 donors/6 comps, R=30, 1TV1B=0, 1JF51A=0 | - | mDMPN (0x0C926) | - |
| `0x104EC` | `8x1` (uint16) | [P] Engine Operating Correction Curve (104 | **62.0** | `T1B` | 541=24 donors/5 comps, R=0, 1TV1B=2, 1JF51A=2 | - | mTVTBASE (0x0DCCA) | Ctp_owe_toil (r=0.99356) |

## WO70103 Additive Evidence Dimensions

The five dimensions below are additive. They never alter `composite_stage3_score`; missing or conflicting evidence stays visible.

- **call_site_state:** PARTIAL=291
- **typed_ram_access:** PARTIAL=291
- **consumer_path:** PARTIAL=3, PROVEN=3, UNAVAILABLE=285
- **exact_donor_identity:** PARTIAL=17, PROVEN=30, UNAVAILABLE=244
- **target_transform_agreement:** PARTIAL=2, UNAVAILABLE=289

- **1D preview gate:** 0 of 246 one-dimensional candidates eligible; 291 records total.
- **Hold status counts:** HOLD_EVIDENCE_CONFLICT=1, HOLD_MISSING_AXIS_LOOKUP_CONVENTION=243, HOLD_MISSING_READER_MECHANICS=1, HOLD_MISSING_STORAGE_TYPE=1, HOLD_NOT_ONE_DIMENSIONAL_PREVIEW_SCOPE=45
- 0 records have no per-call static-flow row.
- 0 records have no typed RAM/query record.
- 285 records have no bounded consumer path.
- 289 records have no target-transform evidence.
- 246 one-dimensional candidates are held by the strict WO70103 preview gate.

> **Epistemic Boundary:** All donor XML/A2L/ROM/WO70046/M4R entries are strictly non-authoritative leads (is_target_proof=False). Stage 4 disassembly/reader verification is required before promoting any semantic name, scaling, or axis meaning into EL19A Release 2.
