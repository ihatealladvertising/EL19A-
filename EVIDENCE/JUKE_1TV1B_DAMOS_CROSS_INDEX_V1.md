# Nissan Juke Nismo RS `1TV1B` Embedded DAMOS Catalog & Cross-ROM Leads (v1)

**Evidence Rule:** Every `1TV1B` symbol, scaling, unit, and cross-ROM match in this catalog is strictly **`DONOR_HYPOTHESIS_ONLY`** until verified in target `EL19A` SH-2 disassembly, query-RAM lineage, and arithmetic proof.

## 1. Container & Binary Parser Verification
- **Source:** `EVIDENCE/renault new/ren.zip!DKP_Nissan_Juke_Nissmo_RS_1.6_DIG-T__R4_1TV1B__Original.ols`
- **ROM Slice:** `0x4947A2`..`EOF` (`1,048,576` B `SH705828N`, SHA-256 `4bcde3a7cab646917509beea312aa15eedfb23a59e1e5c43526eae9b0fa3fba0`)
- **WinOLS DAMOS Header:** `4,802,466` B (`7267` / `7268` records parsed with 0 alignment/element-width errors, **`7267` unique symbols**)
- **Breakdown:** `SCALAR=4805` (`mem: ROM=7260, RAM=7`), `FLAG=1534`, `CURVE_1D=735`, `MAP_2D=193`

## 2. Cross-ROM Index Summary (`>= 8 B`, `>= 3` Unique Elements)
- **Total Cross-ROM Leads:** **130**
- **EL19A Verbatim Byte Matches:** **56** (`IN_V22_RAW=22`, `IN_V22_LABELED=22`, `UNCOVERED_EL19A_CAL=11`, `UNCOVERED_EL19A_CODE=0`)
- **EL19A Normalized Shape-Matched (`Pearson r >= 0.995`):** **27** (`PEARSON_V22_RAW=4`, `PEARSON_V22_LABELED=23`)
- **MR20 (`Qashqai` + `BB13D/9AH3E/4ME6B/9SA1A/3HN8A`):** **82** any match, **24** universal `6/6` match
- **GT-R R35 `1JF51A` Verbatim Matches:** **37**

## 3. Top `IN_V22_RAW` Hypotheses in `EL19A` (`DONOR_HYPOTHESIS_ONLY`)
| `1TV1B` Symbol | Dims | Unit | `1TV1B` EA | `EL19A` Match(es) | Current `v22` Name | MR20 | GT-R |
|---|---|---|---|---|---|---|---|
| `mTFDMAX_S` | `16x1` | `1N` | `0x164C4` | `0x10EAA;0x12B3E` | `0x10EAA:RAW_0x10EAA_2D_AXIS_uint16_16x1 [M4R-QUARANTINED:ip_tco_mes] | 0x12B3E:[PROVEN] Mirror Pedal-Ratio Upper Envelope (paired with 0x12B5E) (0x12B3E)` | `6/6` | `` |
| `mTTFDMAX` | `16x1` | `1N` | `0x15070` | `0x10EAA;0x12B3E` | `0x10EAA:RAW_0x10EAA_2D_AXIS_uint16_16x1 [M4R-QUARANTINED:ip_tco_mes] | 0x12B3E:[PROVEN] Mirror Pedal-Ratio Upper Envelope (paired with 0x12B5E) (0x12B3E)` | `6/6` | `` |
| `mTTRQRTO` | `16x1` | `1/1024-` | `0x15420` | `0x1109A;0x12D98` | `0x1109A:RAW_0x1109A_2D_IMPL_uint16_16x1 [M4R-QUARANTINED:ip_tia_mes] | 0x12D98:RAW_0x12D98_2D_IMPL_uint16_16x1 [M4R-QUARANTINED:ip_tia_mes]` | `0/6` | `` |
| `mTTRQRT_S` | `16x1` | `1/1024-` | `0x1675E` | `0x1109A;0x12D98` | `0x1109A:RAW_0x1109A_2D_IMPL_uint16_16x1 [M4R-QUARANTINED:ip_tia_mes] | 0x12D98:RAW_0x12D98_2D_IMPL_uint16_16x1 [M4R-QUARANTINED:ip_tia_mes]` | `0/6` | `` |
| `mTBASP1_S` | `16x1` | `0.125%` | `0x16454` | `0x10206;0x10CC2;0x12A4E;0x12D18` | `0x10206:RAW_0x10206_2D_AXIS_uint16_16x1 [EL13A-DIFF] | 0x10CC2:RAW_0x10CC2_2D_AXIS_uint16_16x1 [EL13A-DIFF] | 0x12A4E:RAW_0x12A4E_2D_AXIS_uint16_16x1 [EL13A-DIFF]` | `0/6` | `` |
| `mTBASPDL1` | `16x1` | `0.125%` | `0x13DDA` | `0x10206;0x10CC2;0x12A4E;0x12D18` | `0x10206:RAW_0x10206_2D_AXIS_uint16_16x1 [EL13A-DIFF] | 0x10CC2:RAW_0x10CC2_2D_AXIS_uint16_16x1 [EL13A-DIFF] | 0x12A4E:RAW_0x12A4E_2D_AXIS_uint16_16x1 [EL13A-DIFF]` | `0/6` | `` |
| `mTFDMIN_S` | `16x1` | `1N` | `0x164E4` | `0x10ECA;0x12B5E` | `0x10ECA:RAW_0x10ECA_2D_AXIS_uint16_16x1 [RAW] | 0x12B5E:RAW_0x12B5E_2D_AXIS_uint16_16x1 [RAW]` | `6/6` | `` |
| `mTSNWP1_S` | `16x1` | `0.125%` | `0x166CE` | `0x10206;0x10CC2;0x12A4E;0x12D18` | `0x10206:RAW_0x10206_2D_AXIS_uint16_16x1 [EL13A-DIFF] | 0x10CC2:RAW_0x10CC2_2D_AXIS_uint16_16x1 [EL13A-DIFF] | 0x12A4E:RAW_0x12A4E_2D_AXIS_uint16_16x1 [EL13A-DIFF]` | `0/6` | `` |
| `mTSNWPDL1` | `16x1` | `0.125%` | `0x14F30` | `0x10206;0x10CC2;0x12A4E;0x12D18` | `0x10206:RAW_0x10206_2D_AXIS_uint16_16x1 [EL13A-DIFF] | 0x10CC2:RAW_0x10CC2_2D_AXIS_uint16_16x1 [EL13A-DIFF] | 0x12A4E:RAW_0x12A4E_2D_AXIS_uint16_16x1 [EL13A-DIFF]` | `0/6` | `` |
| `mTTFDMIN` | `16x1` | `1N` | `0x15090` | `0x10ECA;0x12B5E` | `0x10ECA:RAW_0x10ECA_2D_AXIS_uint16_16x1 [RAW] | 0x12B5E:RAW_0x12B5E_2D_AXIS_uint16_16x1 [RAW]` | `6/6` | `` |
| `mTMAXPTQ` | `16x1` | `0.1Nm` | `0x14852` | `0x10954` | `0x10954:RAW_0x10954_2D_AXIS_uint16_16x1 [RAW]` | `4/6` | `` |
| `mTEBRTH_S` | `8x1` | `0.125%` | `0x164B4` | `0x104EC;0x12B0E` | `0x104EC:RAW_0x104EC_2D_AXIS_uint16_8x1 [M4R-QUARANTINED:Ctp_owe_toil] | 0x12B0E:RAW_0x12B0E_2D_AXIS_uint16_8x1 [M4R-QUARANTINED:Ctp_owe_toil]` | `6/6` | `0x105CE;0x12782` |
| `mTENBRTH` | `8x1` | `0.125%` | `0x1413A` | `0x104EC;0x12B0E` | `0x104EC:RAW_0x104EC_2D_AXIS_uint16_8x1 [M4R-QUARANTINED:Ctp_owe_toil] | 0x12B0E:RAW_0x12B0E_2D_AXIS_uint16_8x1 [M4R-QUARANTINED:Ctp_owe_toil]` | `6/6` | `0x105CE;0x12782` |
| `mTAFSFTR` | `8x1` | `0.002-` | `0x13D2A` | `0x1008E` | `0x1008E:RAW_0x1008E_2D_AXIS_uint16_8x1 [RAW]` | `3/6` | `` |
| `mTRATIOAT` | `5x1` | `25/262144倍` | `0x14D4C` | `0x10BAE` | `0x10BAE:RAW_0x10BAE_2D_DIRECT_INDEX_UWORD_8x1 [SH7058-TARGET] - Q15-style coefficient vector (selector U8[FFFF84AE]; physical role unresolved)` | `3/6` | `` |
| `mTINWFT` | `8x1` | `1.25X-200℃` | `0x1200C` | `0x0E9BC` | `0x0E9BC:RAW_0x0E9BC_2D_IMPL_uint8_8x1 [AN31 IAT QUERY; DEAD OUTPUT]` | `6/6` | `0x0EBF8` |
| `mTKCVSP` | `8x1` | `100/128%` | `0x120DC` | `0x0EA4C` | `0x0EA4C:RAW_0x0EA4C_2D_IMPL_uint8_8x1 [RAW]` | `2/6` | `` |
| `mTTMHOS` | `8x1` | `100/256%` | `0x12922` | `0x0F2A6` | `0x0F2A6:RAW_0x0F2A6_2D_AXIS_uint8_8x1 [RAW]` | `6/6` | `0x0E79B;0x0F300` |
| `mTTVBHOS` | `8x1` | `100/256%` | `0x129F2` | `0x0F39E` | `0x0F39E:RAW_0x0F39E_2D_AXIS_uint8_8x1 [RAW]` | `6/6` | `0x0E7A3;0x0F3E0` |
| `mTISCPAMB` | `8x1` | `100/128%` | `0x12014` | `0x0E9C4` | `0x0E9C4:RAW_0x0E9C4_2D_AXIS_uint8_8x1 [RAW]` | `2/6` | `0x0E82B;0x0EC00` |
| `mTISCTA` | `8x1` | `100/128%` | `0x1203C` | `0x0E9EC` | `0x0E9EC:RAW_0x0E9EC_2D_IMPL_uint8_8x1 [RAW]` | `6/6` | `0x0E83B;0x0EC18` |
| `mTSQASL` | `8x1` | `0.04*256g℃` | `0x1275E` | `0x0F0DE` | `0x0F0DE:RAW_0x0F0DE_2D_IMPL_uint8_8x1 [RAW]` | `2/6` | `` |

## 4. Top Uncovered `EL19A` Calibration Flash Leads (`UNCOVERED_EL19A_CAL`)
| `1TV1B` Symbol | Dims | Unit | `1TV1B` EA | `EL19A` Candidate EA(s) | MR20 | GT-R |
|---|---|---|---|---|---|---|
| `mINV_NDM` | `9x5` | `1-` | `0x0C80E` | `0x0B6A2;0x0B6FC` | `1/6` | `` |
| `mTQH0L` | `16x1` | `1/65536-` | `0x14C12` | `0x10AA4` | `4/6` | `0x10B86` |
| `mTTNKAS` | `16x1` | `1/64倍` | `0x1292E` | `0x0F2B2` | `4/6` | `` |
| `mTKNL1200` | `16x1` | `1count` | `0x1219C` | `0x0EB32` | `6/6` | `0x0ED10` |
| `mTKWCT1` | `8x1` | `100/256/256%` | `0x147F2` | `0x108D4` | `2/6` | `` |
| `mTRATIO` | `5x1` | `1/1024-` | `0x14D32` | `0x10BA4;0x12D0E` | `1/6` | `` |
| `mTRATIO_S` | `5x1` | `1/1024-` | `0x166C4` | `0x10BA4;0x12D0E` | `1/6` | `` |
| `mMKLMRTH` | `3x3` | `1deg` | `0x11937` | `0x0E19C;0x0E1B7` | `2/6` | `0x0E6F2` |
| `mMKLMRTR` | `3x3` | `1deg` | `0x11940` | `0x0E19C;0x0E1B7` | `2/6` | `0x0E6F2` |
| `mTLBLRC` | `8x1` | `1/8ms` | `0x1223C` | `0x0EBF8` | `2/6` | `` |
| `mFCPTN1` | `8x1` | `1-` | `0x1162F` | `0x0DF4C` | `6/6` | `` |

## 5. Top `Pearson r >= 0.995` Displacement-Scaled Leads (`EL19A` `v22`)
| `1TV1B` Symbol | Dims | Unit | `r` | `1TV1B` EA | `EL19A` `v22` Candidate |
|---|---|---|---:|---|---|
| `mTTGTVO` | `32x1` | `0.0275deg` | 1.000000 | `0x151E0` | `0x10F8A:TVO angle (deg) [P; 0.025 deg/count] @ 0x10f8a` |
| `mTTGTVO_S` | `32x1` | `0.0275deg` | 1.000000 | `0x1671E` | `0x10F8A:TVO angle (deg) [P; 0.025 deg/count] @ 0x10f8a` |
| `mTGTVGALL` | `16x1` | `0.09765%/ms` | 0.999983 | `0x11EDC` | `0x0F51E:Y Axis Raw @ 0x0F51E` |
| `mTQH0H` | `16x1` | `1/65536-` | 0.999939 | `0x14BF2` | `0x10A84:RAW_0x10A84_2D_IMPL_uint16_16x1 [RAW]` |
| `mQTBL` | `64x1` | `1倍` | 0.999932 | `0x13984` | `0x0FEE0:RAW_0x0FEE0_2D_IMPL_uint16_64x1 [RAW]` |
| `mTNQD` | `16x1` | `2l/min` | 0.999817 | `0x12444` | `0x0EE28:Throttle Correction Rate Curve B [SH7058-CONSENSUS] (0x0EE28)` |
| `mTNQN` | `16x1` | `2l/min` | 0.999817 | `0x12464` | `0x0EE28:Throttle Correction Rate Curve B [SH7058-CONSENSUS] (0x0EE28)` |
| `mTSQRTTAN` | `16x1` | `1/2048-` | 0.999531 | `0x14F70` | `0x0FC10:Y Axis Raw @ 0x0FC10` |
| `mTLAMHOS` | `16x1` | `64/256deg` | 0.999406 | `0x1222C` | `0x0E4AC:Absolute Load (%)` |
| `mTTOIL` | `32x1` | `X-50℃` | 0.999183 | `0x1293E` | `0x0F406:NTC Temperature Linearization Curve (ECT AN27 & IAT PID 0x0F; x-50 degC) [SH7058-TARGET] (0x0F406)` |
| `mTQBCV` | `16x1` | `4L/min` | 0.998457 | `0x125C4` | `0x0E291:Engine Speed (RPM) [SH7058-TARGET]` |
| `mTNQDB` | `16x1` | `2L/min` | 0.998218 | `0x12454` | `0x0E0E2:Raw Query Index (U16[FFFF8494] >> 8) @ 0x0E0E2` |
| `mTNQNB` | `16x1` | `2L/min` | 0.998218 | `0x12474` | `0x0E0E2:Raw Query Index (U16[FFFF8494] >> 8) @ 0x0E0E2` |
| `mTRTT` | `16x1` | `1deg` | 0.997259 | `0x12722` | `0x0E2C9:Y Axis query: U16[FFFF13D8] (snap FFFF85B0 clamped >=0x20), or FFFF85AC at 0x6B6E0 (raw; physical unit unresolved) @ 0x0e2c9` |
| `mTMFPA3` | `16x1` | `1/8ms` | 0.997121 | `0x122E4` | `0x0EE28:Throttle Correction Rate Curve B [SH7058-CONSENSUS] (0x0EE28)` |
| `mTTPMF1` | `16x1` | `1/8ms` | 0.997121 | `0x1297E` | `0x0EE28:Throttle Correction Rate Curve B [SH7058-CONSENSUS] (0x0EE28)` |
| `mTNC` | `16x1` | `25rpm` | 0.997061 | `0x1238C` | `0x0ED64:Coolant-Temperature Strict Plausibility Threshold Curve [SH7058-TARGET] (0x0ED64)` |
| `mTNQNCN` | `16x1` | `4L/min` | 0.996752 | `0x12484` | `0x0EE28:Throttle Correction Rate Curve B [SH7058-CONSENSUS] (0x0EE28)` |
| `mTCAR` | `16x1` | `1/65536-` | 0.996288 | `0x13E9A` | `0x0FB02:Y Axis Raw @ 0x0FB02` |
| `mTICTMPN` | `16x1` | `0.125X-50℃` | 0.996112 | `0x145EA` | `0x1109A:RAW_0x1109A_2D_IMPL_uint16_16x1 [M4R-QUARANTINED:ip_tia_mes]` |
| `mTTWGLST` | `16x1` | `0.0000003125m` | 0.996029 | `0x15440` | `0x1133A:X Axis query: U16[FFFF84FE] (snap FFFF84D4+0x2A, Consult 0x121A) (raw; physical unit unresolved) @ 0x1133a` |
| `mPIADVAT` | `16x1` | `1/256倍` | 0.996019 | `0x119C8` | `0x0E2ED:AXIS_0x0E2ED` |
| `mTKTETX` | `16x1` | `1/65536NULL` | 0.995731 | `0x147D2` | `0x0FA42:Y Axis Raw @ 0x0FA42` |
| `mTPDLE1_S` | `16x1` | `0.125%` | 0.995669 | `0x165C4` | `0x0F6F2:Curved pedal-demand input (internal count; U16[FFFF1000], nominal 0..800) @ 0x0f6f2` |
| `mTPDLECO1` | `16x1` | `0.125%` | 0.995669 | `0x149E2` | `0x0F6F2:Curved pedal-demand input (internal count; U16[FFFF1000], nominal 0..800) @ 0x0f6f2` |

## 6. Notable Discrepancy / Cross-Architecture Highlights (`SH-2 Audit Priorities`)
- **4-Modal Anchor Overlap (`EL19A` + `MR20 6/6` + `1JF51A`):** 15 shared tables (`mTAPTR1`/`mTAPTR2`/`mTTQH0ST`/`mTTQH0STH`/`mTTFDMAX`/`mTTFDMIN`/`mTENBRTH`, etc.).
- **Universal `6/6` MR20 `1TV1B` Curves/Maps:** 24 tables appear verbatim across all 6 MR20 ROMs.
- **Audit Target (`0x0AC62`/`0x0ACE2`):** `v22` labels these `Fuel Compensation Map (Transient Throttle) 1A/2A`, whereas `1TV1B` DAMOS matches `0x0BD3E`/`0x0BD7E` verbatim as `mMTEX1`/`mMTEX2` (`TP × RPM → 4℃`, temperature map). Verify consumer arithmetic in `EL19A` before trusting either label.
