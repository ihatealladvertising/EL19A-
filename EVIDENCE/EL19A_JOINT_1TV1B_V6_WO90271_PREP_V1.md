# EL19A Joint `1TV1B + V6` Rail Bracket Pack for `WO90271–WO90275` (v1)

**Evidence Rule:** All `1TV1B`, `V6`, `MR20`, `M4R`, and `1JF51A` symbols/units/brackets below are strictly **`DONOR_HYPOTHESIS_ONLY`** until verified against `EL19A` SH-2 callers, query RAM, arithmetic, and output sinks in `WO90272–WO90275`.

## 1. Joint Calibration Coverage Summary (`385` Rows = `374` `v22` + `11` Uncovered `1TV1B` Cal Leads)
- **Strict Monotonic `1TV1B ↔ EL19A` Verbatim LIS Spine:** `40` anchors spanning `0x0AC62..0x1109A` (paired with the earlier `34`-point V6 LIS).
- **Direct External Hitachi Anchor (`1TV1B` verbatim/`r>=0.995` or `V6`):** **99** rows
- **Tight `1TV1B` Monotonic Bracket (`gap <= 0x1000`):** **213** rows (**50** narrowed to `1–5` same-width `1TV1B` tables)
- **Exact Double-Confirmed Intersection (`1TV1B ∩ V6`):** **134** tables collapse directly onto shared Hitachi `m*` symbol(s)
- **High-Leverage Narrowed Raw/Uncovered Targets:** **189** targets ready for immediate `WO90272–WO90275` falsification

## 2. Exact `1TV1B ∩ V6` Double-Confirmed Consensus Leads
| `EL19A` EA | Loop | Size | `EL13A` Same | `EL19A` Caller/Query | `1TV1B ∩ V6` Symbol(s) | Current `v22` Name |
|---|---|---:|:---:|---|---|---|
| `0x0E434` | `WO90274_SPARK` | `8x1` (8B) | `True` | `` | **`mTA5TP`** | `RAW_0x0E434_2D_IMPL_uint8_8x1 [RAW]` |
| `0x0E43C` | `WO90274_SPARK` | `16x1` (16B) | `True` | `` | **`mTADVC1`** | `RAW_0x0E43C_2D_IMPL_uint8_16x1 [CONST]` |
| `0x0E44C` | `WO90274_SPARK` | `16x1` (16B) | `True` | `` | **`mTADVC1`** | `RAW_0x0E44C_2D_IMPL_uint8_16x1 [CONST]` |
| `0x0E45C` | `WO90274_SPARK` | `16x1` (16B) | `True` | `` | **`mTADVC1`** | `RAW_0x0E45C_2D_IMPL_uint8_16x1 [CONST]` |
| `0x0E46C` | `WO90274_SPARK` | `16x1` (16B) | `True` | `` | **`mTADVC1`** | `RAW_0x0E46C_2D_IMPL_uint8_16x1 [CONST]` |
| `0x0E47C` | `WO90274_SPARK` | `16x1` (16B) | `True` | `` | **`mTADVC1`** | `RAW_0x0E47C_2D_IMPL_uint8_16x1 [CONST]` |
| `0x0E4CC` | `WO90274_SPARK` | `8x1` (8B) | `True` | `` | **`mTA5TP`** | `RAW_0x0E4CC_2D_IMPL_uint8_8x1 [RAW]` |
| `0x0E520` | `WO90274_SPARK` | `8x1` (8B) | `True` | `0x6137A` | **`mTAVCD1;mTAVCN1;mTAVCNL;mTCNGM;mTDATDPRE;mTDLMFD;mTDVDG`** | `RAW_0x0E520_2D_AXIS_uint8_8x1 [RAW]` |
| `0x0E548` | `MISC_UNRESOLVED_DOMAIN` | `16x1` (16B) | `True` | `` | **`mTBLATM2;mTDECMX`** | `RAW_0x0E548_2D_IMPL_uint8_16x1 [CONST]` |
| `0x0E580` | `WO90274_SPARK` | `8x1` (8B) | `True` | `` | **`mTAVCD1;mTAVCN1;mTAVCNL;mTCNGM;mTDATDPRE;mTDLMFD;mTDVDG`** | `RAW_0x0E580_2D_IMPL_uint8_8x1 [CONST]` |
| `0x0E590` | `WO90274_SPARK` | `8x1` (8B) | `True` | `` | **`mTAVCD1;mTAVCN1;mTAVCNL;mTCNGM;mTDATDPRE;mTDLMFD;mTDVDG`** | `RAW_0x0E590_2D_IMPL_uint8_8x1 [RAW]` |
| `0x0E5C0` | `WO90274_SPARK` | `8x1` (8B) | `True` | `0x6F318` | **`mTAVCD1;mTAVCN1;mTAVCNL;mTCNGM;mTDATDPRE;mTDLMFD;mTDVDG`** | `RAW_0x0E5C0_2D_AXIS_uint8_8x1 [CONST]` |
| `0x0E5E8` | `WO90274_SPARK` | `8x1` (8B) | `False` | `` | **`mTAVCD1;mTAVCN1;mTAVCNL;mTCNGM;mTDATDPRE;mTDLMFD;mTDVDG`** | `RAW_0x0E5E8_2D_IMPL_uint8_8x1 [EL13A-DIFF]` |
| `0x0E624` | `MISC_UNRESOLVED_DOMAIN` | `16x1` (16B) | `True` | `` | **`mTBLATM2;mTDECMX`** | `RAW_0x0E624_2D_IMPL_uint8_16x1 [CONST]` |
| `0x0E634` | `WO90275_ETC_TORQUE_AIRFLOW_IVT` | `8x1` (8B) | `True` | `` | **`mTAVCD1;mTAVCN1;mTAVCNL;mTCNGM;mTDATDPRE;mTDLMFD;mTDVDG`** | `RAW_0x0E634_2D_IMPL_uint8_8x1 [M4R-QUARANTINED:Ctp_a` |
| `0x0E64C` | `WO90274_SPARK` | `8x1` (8B) | `True` | `` | **`mTAVCD1;mTAVCN1;mTAVCNL;mTCNGM;mTDATDPRE;mTDLMFD;mTDVDG`** | `RAW_0x0E64C_2D_IMPL_uint8_8x1 [CONST]` |
| `0x0E654` | `WO90273_FUEL` | `4x1` (4B) | `True` | `` | **`mTDATRETP;mTDRYDUTY`** | `RAW_0x0E654_2D_IMPL_uint8_4x1 [CONST]` |
| `0x0E658` | `WO90274_SPARK` | `8x1` (8B) | `False` | `` | **`mTAVCD1;mTAVCN1;mTAVCNL;mTCNGM;mTDATDPRE;mTDLMFD;mTDVDG`** | `RAW_0x0E658_2D_IMPL_uint8_8x1 [EL13A-DIFF]` |
| `0x0E668` | `WO90274_SPARK` | `8x1` (8B) | `True` | `0x5FB80` | **`mTAVCD1;mTAVCN1;mTAVCNL;mTCNGM;mTDATDPRE;mTDLMFD;mTDVDG`** | `RAW_0x0E668_2D_AXIS_uint8_8x1 [CONST]` |
| `0x0E678` | `MISC_UNRESOLVED_DOMAIN` | `16x1` (16B) | `False` | `` | **`mTBLATM2;mTDECMX`** | `QDSPT Basic Value Table (Drive) - mTDSHPTD [SH7058-T` |
| `0x0E688` | `MISC_UNRESOLVED_DOMAIN` | `16x1` (16B) | `False` | `` | **`mTBLATM2;mTDECMX`** | `QDSPT Basic Value Table (Neutral) - mTDSHPTN [SH7058` |
| `0x0E6F8` | `WO90274_SPARK` | `8x1` (8B) | `True` | `` | **`mTAVCD1;mTAVCN1;mTAVCNL;mTCNGM;mTDATDPRE;mTDLMFD;mTDVDG`** | `RAW_0x0E6F8_2D_IMPL_uint8_8x1 [M4R-QUARANTINED:Ctp_o` |
| `0x0E748` | `WO90273_FUEL` | `8x1` (8B) | `True` | `` | **`mTFCSOKTP;mTFLFA`** | `RAW_0x0E748_2D_IMPL_uint8_8x1 [RAW]` |
| `0x0E7B8` | `WO90273_FUEL` | `8x1` (8B) | `True` | `0x4845C` | **`mTFCSOKTP;mTFLFA`** | `RAW_0x0E7B8_2D_AXIS_uint8_8x1 [CONST]` |
| `0x0E7D8` | `WO90273_FUEL` | `8x1` (8B) | `True` | `` | **`mTFLTW`** | `RAW_0x0E7D8_2D_IMPL_uint8_8x1 [RAW]` |
| `0x0E828` | `WO90273_FUEL` | `8x1` (8B) | `True` | `` | **`mTGNSTST2;mTGOVCLCH;mTGOVL;mTGZAS`** | `RAW_0x0E828_2D_IMPL_uint8_8x1 [RAW]` |
| `0x0E830` | `WO90273_FUEL` | `8x1` (8B) | `True` | `` | **`mTGNSTST2;mTGOVCLCH;mTGOVL;mTGZAS`** | `RAW_0x0E830_2D_IMPL_uint8_8x1 [CONST]` |
| `0x0E838` | `WO90273_FUEL` | `8x1` (8B) | `True` | `` | **`mTGNSTST2;mTGOVCLCH;mTGOVL;mTGZAS`** | `RAW_0x0E838_2D_IMPL_uint8_8x1 [CONST]` |
| `0x0E840` | `WO90273_FUEL` | `8x1` (8B) | `False` | `` | **`mTGNSTST2;mTGOVCLCH;mTGOVL;mTGZAS`** | `RAW_0x0E840_2D_IMPL_uint8_8x1 [EL13A-DIFF]` |
| `0x0E848` | `WO90273_FUEL` | `8x1` (8B) | `False` | `` | **`mTGNSTST2;mTGOVCLCH;mTGOVL;mTGZAS`** | `RAW_0x0E848_2D_IMPL_uint8_8x1 [P: TARGET READER; RAW` |
| `0x0E850` | `WO90273_FUEL` | `8x1` (8B) | `True` | `` | **`mTGNSTST2;mTGOVCLCH;mTGOVL;mTGZAS`** | `RAW_0x0E850_2D_IMPL_uint8_8x1 [CONST]` |
| `0x0E858` | `WO90273_FUEL` | `8x1` (8B) | `False` | `` | **`mTGNSTST2;mTGOVCLCH;mTGOVL;mTGZAS`** | `RAW_0x0E858_2D_IMPL_uint8_8x1 [P: TARGET READER; RAW` |
| `0x0E898` | `WO90273_FUEL` | `8x1` (8B) | `True` | `` | **`mTGNSTST2;mTGOVCLCH;mTGOVL;mTGZAS`** | `RAW_0x0E898_2D_IMPL_uint8_8x1 [M4R-QUARANTINED:ip_pw` |
| `0x0E8B0` | `WO90272_SENSORS` | `8x1` (8B) | `True` | `` | **`mTGNSTST2;mTGOVCLCH;mTGOVL;mTGZAS`** | `RAW_0x0E8B0_2D_IMPL_uint8_8x1 [AN27 ECT QUERY; RAW Z` |
| `0x0E8C0` | `WO90273_FUEL` | `8x1` (8B) | `True` | `0x58414` | **`mTGNSTST2;mTGOVCLCH;mTGOVL;mTGZAS`** | `RAW_0x0E8C0_2D_AXIS_uint8_8x1 [CONST]` |
| `0x0E974` | `WO90273_FUEL` | `16x1` (16B) | `False` | `` | **`mTIDELAY;mTINLDTE`** | `Correction Chain Enable Gate (low-input detect) [SH7` |
| `0x0E9AC` | `WO90273_FUEL` | `16x1` (16B) | `True` | `0x56006` | **`mTIDELAY;mTINLDTE`** | `RAW_0x0E9AC_2D_AXIS_uint8_16x1 [RAW]` |
| `0x0EA0C` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (8B) | `True` | `` | **`mTKADVA;mTKADVR;mTKANBAKU`** | `RAW_0x0EA0C_2D_IMPL_uint8_8x1 [CONST]` |
| `0x0EA14` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (8B) | `False` | `` | **`mTKADVA;mTKADVR;mTKANBAKU`** | `RAW_0x0EA14_2D_IMPL_uint8_8x1 [EL13A-DIFF]` |
| `0x0EA98` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (8B) | `True` | `` | **`mTKMFAS;mTKMFN;mTKMRTQ`** | `RAW_0x0EA98_2D_IMPL_uint8_8x1 [CONST]` |
| `0x0EAA0` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (8B) | `True` | `` | **`mTKMFAS;mTKMFN;mTKMRTQ`** | `RAW_0x0EAA0_2D_IMPL_uint8_8x1 [CONST]` |
| `0x0EAB8` | `MISC_UNRESOLVED_DOMAIN` | `16x1` (16B) | `True` | `` | **`mTKMRTPH;mTKMRTPR;mTKMRTRQH`** | `RAW_0x0EAB8_2D_IMPL_uint8_16x1 [CONST]` |
| `0x0EAC8` | `MISC_UNRESOLVED_DOMAIN` | `16x1` (16B) | `True` | `` | **`mTKMRTPH;mTKMRTPR;mTKMRTRQH`** | `RAW_0x0EAC8_2D_IMPL_uint8_16x1 [CONST]` |
| `0x0EAD8` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (8B) | `True` | `0x5C33E` | **`mTKMFAS;mTKMFN;mTKMRTQ`** | `RAW_0x0EAD8_2D_AXIS_uint8_8x1 [CONST]` |
| `0x0EB30` | `MISC_UNRESOLVED_DOMAIN` | `16x1` (16B) | `True` | `` | **`mTKMRTPH;mTKMRTPR;mTKMRTRQH`** | `RAW_0x0EB30_2D_IMPL_uint8_16x1 [RAW]` |
| `0x0EB78` | `WO90273_FUEL` | `16x1` (16B) | `True` | `0x5FBB4` | **`mTKNST`** | `RAW_0x0EB78_2D_AXIS_uint8_16x1 [RAW]` |
| `0x0EC08` | `WO90273_FUEL` | `8x1` (8B) | `True` | `0xA3D82` | **`mTMKAVN;mTMKAVP;mTMKN;mTMKTP;mTNBLRC`** | `RAW_0x0EC08_2D_AXIS_uint8_8x1 [M4R-QUARANTINED:Ctp_o` |
| `0x0EC30` | `WO90273_FUEL` | `8x1` (8B) | `True` | `0xA3E56` | **`mTMKAVN;mTMKAVP;mTMKN;mTMKTP;mTNBLRC`** | `RAW_0x0EC30_2D_AXIS_uint8_8x1 [M4R-QUARANTINED:Ctp_s` |
| `0x0EC38` | `MISC_UNRESOLVED_DOMAIN` | `16x1` (16B) | `True` | `0xA4982` | **`mTMFPA1;mTMFPA3;mTMFPC1;mTMFPC2;mTMFPC3;mTMFPC4;mTNC;mTNMEMDH;mTNMEMDL;mTNQND;mTNR`** | `RAW_0x0EC38_2D_AXIS_uint8_16x1 [CONST]` |
| `0x0ECEE` | `MISC_UNRESOLVED_DOMAIN` | `16x1` (16B) | `True` | `` | **`mTMFPA1;mTMFPA3;mTMFPC1;mTMFPC2;mTMFPC3;mTMFPC4;mTNC;mTNMEMDH;mTNMEMDL;mTNQND;mTNR`** | `[P] Engine-Speed-Indexed Zone Threshold Curve (0x0EC` |
| `0x0ED34` | `WO90273_FUEL` | `8x1` (8B) | `True` | `` | **`mTMKAVN;mTMKAVP;mTMKN;mTMKTP;mTNBLRC`** | `RAW_0x0ED34_2D_IMPL_uint8_8x1 [CONST]` |
| `0x0ED3C` | `WO90273_FUEL` | `8x1` (8B) | `True` | `` | **`mTMKAVN;mTMKAVP;mTMKN;mTMKTP;mTNBLRC`** | `RAW_0x0ED3C_2D_IMPL_uint8_8x1 [CONST]` |
| `0x0ED64` | `WO90272_SENSORS` | `16x1` (16B) | `False` | `` | **`mTMFPA1;mTMFPA3;mTMFPC1;mTMFPC2;mTMFPC3;mTMFPC4;mTNC;mTNMEMDH;mTNMEMDL;mTNQND;mTNR`** | `Coolant-Temperature Strict Plausibility Threshold Cu` |
| `0x0ED8C` | `MISC_UNRESOLVED_DOMAIN` | `16x1` (16B) | `False` | `` | **`mTMFPA1;mTMFPA3;mTMFPC1;mTMFPC2;mTMFPC3;mTMFPC4;mTNC;mTNMEMDH;mTNMEMDL;mTNQND;mTNR`** | `RAW_0x0ED8C_2D_IMPL_uint8_16x1 [EL13A-DIFF]` |
| `0x0EDA0` | `WO90272_SENSORS` | `16x1` (16B) | `False` | `` | **`mTMFPA1;mTMFPA3;mTMFPC1;mTMFPC2;mTMFPC3;mTMFPC4;mTNC;mTNMEMDH;mTNMEMDL;mTNQND;mTNR`** | `Coolant-Temperature Soft Plausibility Threshold Curv` |
| `0x0EDE8` | `WO90273_FUEL` | `8x1` (8B) | `False` | `` | **`mTMKAVN;mTMKAVP;mTMKN;mTMKTP;mTNBLRC`** | `RAW_0x0EDE8_2D_IMPL_uint8_8x1 [EL13A-DIFF]` |
| `0x0EDF0` | `MISC_UNRESOLVED_DOMAIN` | `16x1` (16B) | `True` | `` | **`mTMFPA1;mTMFPA3;mTMFPC1;mTMFPC2;mTMFPC3;mTMFPC4;mTNC;mTNMEMDH;mTNMEMDL;mTNQND;mTNR`** | `RAW_0x0EDF0_2D_IMPL_uint8_16x1 [RAW]` |
| `0x0EE08` | `WO90275_ETC_TORQUE_AIRFLOW_IVT` | `16x1` (16B) | `False` | `` | **`mTMFPA1;mTMFPA3;mTMFPC1;mTMFPC2;mTMFPC3;mTMFPC4;mTNC;mTNMEMDH;mTNMEMDL;mTNQND;mTNR`** | `Throttle Correction Rate Curve A [SH7058-CONSENSUS] ` |
| `0x0EE28` | `WO90275_ETC_TORQUE_AIRFLOW_IVT` | `16x1` (16B) | `True` | `` | **`mTMFPA1;mTMFPA3;mTMFPC1;mTMFPC2;mTMFPC3;mTMFPC4;mTNC;mTNMEMDH;mTNMEMDL;mTNQND;mTNR`** | `Throttle Correction Rate Curve B [SH7058-CONSENSUS] ` |
| `0x0EE48` | `MISC_UNRESOLVED_DOMAIN` | `16x1` (16B) | `False` | `` | **`mTMFPA1;mTMFPA3;mTMFPC1;mTMFPC2;mTMFPC3;mTMFPC4;mTNC;mTNMEMDH;mTNMEMDL;mTNQND;mTNR`** | `RAW_0x0EE48_2D_IMPL_uint8_16x1 [EL13A-DIFF]` |
| `0x0EE68` | `WO90272_SENSORS` | `16x1` (16B) | `False` | `` | **`mTMFPA1;mTMFPA3;mTMFPC1;mTMFPC2;mTMFPC3;mTMFPC4;mTNC;mTNMEMDH;mTNMEMDL;mTNQND;mTNR`** | `Companion Coolant-Temperature-Indexed Curve [SH7058-` |
| `0x0EF74` | `MISC_UNRESOLVED_DOMAIN` | `16x1` (16B) | `True` | `` | **`mTREC`** | `RAW_0x0EF74_2D_IMPL_uint8_16x1 [CONST]` |
| `0x0EF84` | `MISC_UNRESOLVED_DOMAIN` | `16x1` (16B) | `True` | `` | **`mTREC`** | `RAW_0x0EF84_2D_IMPL_uint8_16x1 [CONST]` |
| `0x0EF94` | `WO90273_FUEL` | `8x1` (8B) | `True` | `` | **`mTQFBIMIN;mTQTW;mTRCSOKTP;mTRMDHOS`** | `RAW_0x0EF94_2D_IMPL_uint8_8x1 [M4R-QUARANTINED:Ctp_i` |
| `0x0EF9C` | `WO90273_FUEL` | `8x1` (8B) | `True` | `` | **`mTQFBIMIN;mTQTW;mTRCSOKTP;mTRMDHOS`** | `RAW_0x0EF9C_2D_IMPL_uint8_8x1 [RAW]` |
| `0x0EFA4` | `MISC_UNRESOLVED_DOMAIN` | `16x1` (16B) | `True` | `` | **`mTREC`** | `Sequential QDSPT-Family Contribution Curve [SH7058-C` |
| `0x0EFC4` | `MISC_UNRESOLVED_DOMAIN` | `4x1` (4B) | `True` | `` | **`mTRLRC`** | `RAW_0x0EFC4_2D_IMPL_uint8_4x1 [CONST]` |
| `0x0EFDC` | `WO90275_ETC_TORQUE_AIRFLOW_IVT` | `8x1` (8B) | `True` | `` | **`mTQFBIMIN;mTQTW;mTRCSOKTP;mTRMDHOS`** | `RAW_0x0EFDC_2D_IMPL_uint8_8x1 [M4R-QUARANTINED:Ctp_a` |
| `0x0EFE4` | `WO90273_FUEL` | `8x1` (8B) | `True` | `` | **`mTQFBIMIN;mTQTW;mTRCSOKTP;mTRMDHOS`** | `RAW_0x0EFE4_2D_IMPL_uint8_8x1 [CONST]` |
| `0x0EFEC` | `WO90273_FUEL` | `8x1` (8B) | `True` | `` | **`mTQFBIMIN;mTQTW;mTRCSOKTP;mTRMDHOS`** | `RAW_0x0EFEC_2D_IMPL_uint8_8x1 [CONST]` |
| `0x0EFFC` | `WO90273_FUEL` | `8x1` (8B) | `True` | `` | **`mTQFBIMIN;mTQTW;mTRCSOKTP;mTRMDHOS`** | `RAW_0x0EFFC_2D_IMPL_uint8_8x1 [RAW]` |
| `0x0F004` | `WO90273_FUEL` | `8x1` (8B) | `True` | `0x41526` | **`mTQFBIMIN;mTQTW;mTRCSOKTP;mTRMDHOS`** | `RAW_0x0F004_2D_AXIS_uint8_8x1 [CONST]` |
| `0x0F014` | `WO90273_FUEL` | `8x1` (8B) | `True` | `0x4846A` | **`mTQFBIMIN;mTQTW;mTRCSOKTP;mTRMDHOS`** | `RAW_0x0F014_2D_AXIS_uint8_8x1 [CONST]` |
| `0x0F01C` | `WO90272_SENSORS` | `16x1` (16B) | `True` | `` | **`mTREC`** | `Coolant-Temperature-Indexed Curve [SH7058-CONSENSUS]` |
| `0x0F02C` | `WO90272_SENSORS` | `4x1` (4B) | `True` | `` | **`mTRLRC`** | `Coolant Plausibility Curve Lower-Floor by Bin [P] (0` |
| `0x0F0AA` | `WO90273_FUEL` | `8x1` (8B) | `True` | `0x588DE` | **`mTSATMP`** | `RAW_0x0F0AA_2D_AXIS_uint8_8x1 [CONST]` |
| `0x0F0BA` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (8B) | `True` | `` | **`mTSFSTT`** | `RAW_0x0F0BA_2D_IMPL_uint8_8x1 [CONST]` |
| `0x0F0C2` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (8B) | `False` | `0x40AE4` | **`mTSFSTT`** | `RAW_0x0F0C2_2D_AXIS_uint8_8x1 [EL13A-DIFF]` |
| `0x0F0E6` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (8B) | `True` | `` | **`mTSRTMP`** | `RAW_0x0F0E6_2D_IMPL_uint8_8x1 [RAW]` |
| `0x0F0F6` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (8B) | `True` | `0x588EC` | **`mTSRTMP`** | `RAW_0x0F0F6_2D_AXIS_uint8_8x1 [CONST]` |
| `0x0F0FE` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (8B) | `True` | `` | **`mTSRTMP`** | `RAW_0x0F0FE_2D_IMPL_uint8_8x1 [M4R-QUARANTINED:Ctp_i` |
| `0x0F136` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (8B) | `False` | `` | **`mTTATDN1;mTTATND1;mTTDRDSH0;mTTDRDSH1;mTTDRDSR0;mTTDRDSR1;mTTDRDSR2;mTTDRPRH1;mTTDRPRH2;mTTDRPRR1;mTTDRPRR2;mTTDRUSH1;mTTDRUSH2;mTTDRUSH3;mTTDRUSR1;mTTDRUSR2`** | `RAW_0x0F136_2D_IMPL_uint8_8x1 [EL13A-DIFF]` |
| `0x0F13E` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (8B) | `False` | `` | **`mTTATDN1;mTTATND1;mTTDRDSH0;mTTDRDSH1;mTTDRDSR0;mTTDRDSR1;mTTDRDSR2;mTTDRPRH1;mTTDRPRH2;mTTDRPRR1;mTTDRPRR2;mTTDRUSH1;mTTDRUSH2;mTTDRUSH3;mTTDRUSR1;mTTDRUSR2`** | `RAW_0x0F13E_2D_IMPL_uint8_8x1 [EL13A-DIFF]` |
| `0x0F146` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (8B) | `False` | `` | **`mTTATDN1;mTTATND1;mTTDRDSH0;mTTDRDSH1;mTTDRDSR0;mTTDRDSR1;mTTDRDSR2;mTTDRPRH1;mTTDRPRH2;mTTDRPRR1;mTTDRPRR2;mTTDRUSH1;mTTDRUSH2;mTTDRUSH3;mTTDRUSR1;mTTDRUSR2`** | `RAW_0x0F146_2D_IMPL_uint8_8x1 [EL13A-DIFF]` |
| `0x0F16E` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (8B) | `False` | `` | **`mTTATDN1;mTTATND1;mTTDRDSH0;mTTDRDSH1;mTTDRDSR0;mTTDRDSR1;mTTDRDSR2;mTTDRPRH1;mTTDRPRH2;mTTDRPRR1;mTTDRPRR2;mTTDRUSH1;mTTDRUSH2;mTTDRUSH3;mTTDRUSR1;mTTDRUSR2`** | `RAW_0x0F16E_2D_AXIS_uint8_8x1 [CONST; CONDITIONAL FA` |
| `0x0F176` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (8B) | `False` | `0x5AE88` | **`mTTATDN1;mTTATND1;mTTDRDSH0;mTTDRDSH1;mTTDRDSR0;mTTDRDSR1;mTTDRDSR2;mTTDRPRH1;mTTDRPRH2;mTTDRPRR1;mTTDRPRR2;mTTDRUSH1;mTTDRUSH2;mTTDRUSH3;mTTDRUSR1;mTTDRUSR2`** | `RAW_0x0F176_2D_AXIS_uint8_8x1 [CONST; CONDITIONAL RP` |
| `0x0F17E` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (8B) | `False` | `` | **`mTTATDN1;mTTATND1;mTTDRDSH0;mTTDRDSH1;mTTDRDSR0;mTTDRDSR1;mTTDRDSR2;mTTDRPRH1;mTTDRPRH2;mTTDRPRR1;mTTDRPRR2;mTTDRUSH1;mTTDRUSH2;mTTDRUSH3;mTTDRUSR1;mTTDRUSR2`** | `RAW_0x0F17E_2D_AXIS_uint8_8x1 [CONST; CONDITIONAL FA` |
| `0x0F18E` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (8B) | `False` | `` | **`mTTATDN1;mTTATND1;mTTDRDSH0;mTTDRDSH1;mTTDRDSR0;mTTDRDSR1;mTTDRDSR2;mTTDRPRH1;mTTDRPRH2;mTTDRPRR1;mTTDRPRR2;mTTDRUSH1;mTTDRUSH2;mTTDRUSH3;mTTDRUSR1;mTTDRUSR2`** | `RAW_0x0F18E_2D_AXIS_uint8_8x1 [CONST; CONDITIONAL FA` |
| `0x0F196` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (8B) | `False` | `` | **`mTTATDN1;mTTATND1;mTTDRDSH0;mTTDRDSH1;mTTDRDSR0;mTTDRDSR1;mTTDRDSR2;mTTDRPRH1;mTTDRPRH2;mTTDRPRR1;mTTDRPRR2;mTTDRUSH1;mTTDRUSH2;mTTDRUSH3;mTTDRUSR1;mTTDRUSR2`** | `RAW_0x0F196_2D_AXIS_uint8_8x1 [CONST; CONDITIONAL FA` |
| `0x0F19E` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (8B) | `False` | `` | **`mTTATDN1;mTTATND1;mTTDRDSH0;mTTDRDSH1;mTTDRDSR0;mTTDRDSR1;mTTDRDSR2;mTTDRPRH1;mTTDRPRH2;mTTDRPRR1;mTTDRPRR2;mTTDRUSH1;mTTDRUSH2;mTTDRUSH3;mTTDRUSR1;mTTDRUSR2`** | `RAW_0x0F19E_2D_AXIS_uint8_8x1 [CONST; CONDITIONAL FA` |
| `0x0F1CA` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (8B) | `False` | `` | **`mTTATDN1;mTTATND1;mTTDRDSH0;mTTDRDSH1;mTTDRDSR0;mTTDRDSR1;mTTDRDSR2;mTTDRPRH1;mTTDRPRH2;mTTDRPRR1;mTTDRPRR2;mTTDRUSH1;mTTDRUSH2;mTTDRUSH3;mTTDRUSR1;mTTDRUSR2`** | `[P] Raw UBYTE Step Vector (0x0F1CA)` |
| `0x0F1D2` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (8B) | `False` | `` | **`mTTATDN1;mTTATND1;mTTDRDSH0;mTTDRDSH1;mTTDRDSR0;mTTDRDSR1;mTTDRDSR2;mTTDRPRH1;mTTDRPRH2;mTTDRPRR1;mTTDRPRR2;mTTDRUSH1;mTTDRUSH2;mTTDRUSH3;mTTDRUSR1;mTTDRUSR2`** | `[P] Raw UBYTE Step Vector (0x0F1D2)` |
| `0x0F1DA` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (8B) | `False` | `` | **`mTTATDN1;mTTATND1;mTTDRDSH0;mTTDRDSH1;mTTDRDSR0;mTTDRDSR1;mTTDRDSR2;mTTDRPRH1;mTTDRPRH2;mTTDRPRR1;mTTDRPRR2;mTTDRUSH1;mTTDRUSH2;mTTDRUSH3;mTTDRUSR1;mTTDRUSR2`** | `[P] Raw UBYTE Step Vector (0x0F1DA)` |
| `0x0F1E2` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (8B) | `False` | `` | **`mTTATDN1;mTTATND1;mTTDRDSH0;mTTDRDSH1;mTTDRDSR0;mTTDRDSR1;mTTDRDSR2;mTTDRPRH1;mTTDRPRH2;mTTDRPRR1;mTTDRPRR2;mTTDRUSH1;mTTDRUSH2;mTTDRUSH3;mTTDRUSR1;mTTDRUSR2`** | `[P] Raw UBYTE Step Vector (0x0F1E2)` |
| `0x0F1EA` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (8B) | `False` | `` | **`mTTATDN1;mTTATND1;mTTDRDSH0;mTTDRDSH1;mTTDRDSR0;mTTDRDSR1;mTTDRDSR2;mTTDRPRH1;mTTDRPRH2;mTTDRPRR1;mTTDRPRR2;mTTDRUSH1;mTTDRUSH2;mTTDRUSH3;mTTDRUSR1;mTTDRUSR2`** | `[P] Raw UBYTE Step Vector (0x0F1EA)` |
| `0x0F1F2` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (8B) | `False` | `` | **`mTTATDN1;mTTATND1;mTTDRDSH0;mTTDRDSH1;mTTDRDSR0;mTTDRDSR1;mTTDRDSR2;mTTDRPRH1;mTTDRPRH2;mTTDRPRR1;mTTDRPRR2;mTTDRUSH1;mTTDRUSH2;mTTDRUSH3;mTTDRUSR1;mTTDRUSR2`** | `[P] Raw UBYTE Step Vector (0x0F1F2)` |
| `0x0F21E` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (8B) | `True` | `0xA3AF8` | **`mTTATDN1;mTTATND1;mTTDRDSH0;mTTDRDSH1;mTTDRDSR0;mTTDRDSR1;mTTDRDSR2;mTTDRPRH1;mTTDRPRH2;mTTDRPRR1;mTTDRPRR2;mTTDRUSH1;mTTDRUSH2;mTTDRUSH3;mTTDRUSR1;mTTDRUSR2`** | `RAW_0x0F21E_2D_AXIS_uint8_8x1 [M4R-QUARANTINED:Ctp_r` |
| `0x0F276` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (8B) | `False` | `0x40B60` | **`mTTISSL`** | `RAW_0x0F276_2D_AXIS_uint8_8x1 [EL13A-DIFF]` |
| `0x0F2DA` | `MISC_UNRESOLVED_DOMAIN` | `16x1` (16B) | `True` | `` | **`mTTTR`** | `RAW_0x0F2DA_2D_IMPL_uint8_16x1 [CONST]` |
| `0x0F322` | `MISC_UNRESOLVED_DOMAIN` | `4x1` (4B) | `False` | `` | **`mTTRADV1;mTTRADV2;mTTRADV22;mTTRADV3`** | `[P] Raw UBYTE Direct-Index Vector (0x0F322)` |
| `0x0F33E` | `WO90275_ETC_TORQUE_AIRFLOW_IVT` | `16x1` (16B) | `True` | `` | **`mTTTR`** | `Idle Decay Rate Curve 1 [SH7058-CONSENSUS] (0x0F33E)` |
| `0x0F38E` | `MISC_UNRESOLVED_DOMAIN` | `16x1` (16B) | `True` | `` | **`mTTTR`** | `RAW_0x0F38E_2D_IMPL_uint8_16x1 [M4R-QUARANTINED:ip_t` |
| `0x0F3A6` | `WO90275_ETC_TORQUE_AIRFLOW_IVT` | `16x1` (16B) | `True` | `` | **`mTTWISC`** | `RAW_0x0F3A6_2D_IMPL_uint8_16x1 [CONST]` |
| `0x0F3D6` | `WO90275_ETC_TORQUE_AIRFLOW_IVT` | `8x1` (8B) | `True` | `0x65848` | **`mTTVOULM;mTTVOULMS;mTTWHOS;mTTWMF1`** | `TVO Upper Limit Main - mTTVOULM [SH7058-TARGET] (0x0` |
| `0x0F3DE` | `WO90275_ETC_TORQUE_AIRFLOW_IVT` | `8x1` (8B) | `True` | `0x68238` | **`mTTVOULM;mTTVOULMS;mTTWHOS;mTTWMF1`** | `TVO Upper Limit Secondary - mTTVOULMS [SH7058-TARGET` |
| `0x0F3EE` | `WO90275_ETC_TORQUE_AIRFLOW_IVT` | `16x1` (16B) | `True` | `` | **`mTTWISC`** | `RAW_0x0F3EE_2D_IMPL_uint8_16x1 [CONST]` |
| `0x100BE` | `WO90275_ETC_TORQUE_AIRFLOW_IVT` | `16x1` (32B) | `True` | `` | **`mTAISMX`** | `RAW_0x100BE_2D_IMPL_uint16_16x1 [M4R-QUARANTINED:Ctp` |
| `0x100DE` | `WO90275_ETC_TORQUE_AIRFLOW_IVT` | `16x1` (32B) | `True` | `` | **`mTAISMX`** | `RAW_0x100DE_2D_IMPL_uint16_16x1 [RAW]` |
| `0x10186` | `WO90275_ETC_TORQUE_AIRFLOW_IVT` | `16x1` (32B) | `True` | `` | **`mTAISMX`** | `RAW_0x10186_2D_IMPL_uint16_16x1 [CONST]` |
| `0x102E6` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (16B) | `True` | `` | **`mTBLTSPH`** | `RAW_0x102E6_2D_IMPL_uint16_8x1 [CONST]` |
| `0x1037C` | `MISC_UNRESOLVED_DOMAIN` | `4x1` (8B) | `True` | `` | **`mTCREM`** | `RAW_0x1037C_2D_IMPL_uint16_4x1 [CONST]` |
| `0x103AC` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (16B) | `True` | `` | **`mTBLTSPH`** | `RAW_0x103AC_2D_IMPL_uint16_8x1 [CONST]` |
| `0x1040C` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (16B) | `True` | `0xA3AE0` | **`mTBLTSPH`** | `RAW_0x1040C_2D_AXIS_uint16_8x1 [RAW]` |
| `0x105FC` | `WO90273_FUEL` | `16x1` (32B) | `True` | `0x393E4` | **`mTFNCRADV`** | `RAW_0x105FC_2D_AXIS_uint16_16x1 [M4R-QUARANTINED:Ctp` |
| `0x1061C` | `WO90273_FUEL` | `16x1` (32B) | `True` | `0x623AA` | **`mTFNCRADV`** | `RAW_0x1061C_2D_AXIS_uint16_16x1 [RAW]` |
| `0x1063C` | `WO90273_FUEL` | `8x1` (16B) | `True` | `` | **`mTFNALMT`** | `RAW_0x1063C_2D_IMPL_uint16_8x1 [CONST]` |
| `0x1064C` | `WO90273_FUEL` | `16x1` (32B) | `True` | `` | **`mTFNCRADV`** | `RAW_0x1064C_2D_IMPL_uint16_16x1 [RAW]` |
| `0x10A34` | `WO90275_ETC_TORQUE_AIRFLOW_IVT` | `16x1` (32B) | `True` | `0x6F674` | **`mTQH0H`** | `RAW_0x10A34_2D_AXIS_uint16_16x1 [CONST]` |
| `0x10A84` | `WO90275_ETC_TORQUE_AIRFLOW_IVT` | `16x1` (32B) | `True` | `` | **`mTQH0H`** | `RAW_0x10A84_2D_IMPL_uint16_16x1 [RAW]` |
| `0x10AE4` | `WO90275_ETC_TORQUE_AIRFLOW_IVT` | `8x1` (16B) | `True` | `` | **`mTQH0VSP;mTQO2S;mTQO2S2`** | `RAW_0x10AE4_2D_IMPL_uint16_8x1 [CONST]` |
| `0x10AF4` | `WO90275_ETC_TORQUE_AIRFLOW_IVT` | `16x1` (32B) | `True` | `0x8E112` | **`mTQHOS;mTQHOS2;mTQZIKI`** | `RAW_0x10AF4_2D_AXIS_uint16_16x1 [M4R-QUARANTINED:Ctp` |
| `0x10B14` | `WO90275_ETC_TORQUE_AIRFLOW_IVT` | `16x1` (32B) | `True` | `0x8E17C` | **`mTQHOS;mTQHOS2;mTQZIKI`** | `RAW_0x10B14_2D_AXIS_uint16_16x1 [M4R-QUARANTINED:Ctp` |
| `0x10B34` | `WO90275_ETC_TORQUE_AIRFLOW_IVT` | `8x1` (16B) | `True` | `0x8CC28` | **`mTQH0VSP;mTQO2S;mTQO2S2`** | `RAW_0x10B34_2D_AXIS_uint16_8x1 [M4R-QUARANTINED:Ctp_` |
| `0x10B44` | `WO90275_ETC_TORQUE_AIRFLOW_IVT` | `8x1` (16B) | `True` | `0x8CC5C` | **`mTQH0VSP;mTQO2S;mTQO2S2`** | `RAW_0x10B44_2D_AXIS_uint16_8x1 [M4R-QUARANTINED:Ctp_` |
| `0x10B64` | `WO90275_ETC_TORQUE_AIRFLOW_IVT` | `16x1` (32B) | `True` | `` | **`mTQHOS;mTQHOS2;mTQZIKI`** | `RAW_0x10B64_2D_IMPL_uint16_16x1 [CONST]` |
| `0x10C08` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (16B) | `True` | `0x58910` | **`mTSROSC`** | `RAW_0x10C08_2D_AXIS_uint16_8x1 [CONST]` |
| `0x10C28` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (16B) | `True` | `` | **`mTSROSC`** | `RAW_0x10C28_2D_CONSTANT_ZERO_UWORD_8x1 [SH7058-TARGE` |
| `0x10C32` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (16B) | `True` | `` | **`mTSROSC`** | `RAW_0x10C32_2D_IMPL_uint16_8x1 [CONST]` |
| `0x10D02` | `MISC_UNRESOLVED_DOMAIN` | `8x1` (16B) | `True` | `0x58946` | **`mTSROSC`** | `RAW_0x10D02_2D_AXIS_uint16_8x1 [CONST]` |
| `0x10E6A` | `WO90275_ETC_TORQUE_AIRFLOW_IVT` | `8x1` (16B) | `True` | `` | **`mTTEFRIC`** | `Speed-Dependent Operating Correction Curve [SH7058-C` |
| `0x10E8A` | `WO90275_ETC_TORQUE_AIRFLOW_IVT` | `8x1` (16B) | `True` | `0x4E0C4` | **`mTTEFRIC`** | `RAW_0x10E8A_2D_AXIS_uint16_8x1 [CONST]` |
| `0x10F6A` | `WO90275_ETC_TORQUE_AIRFLOW_IVT` | `8x1` (16B) | `True` | `0x591E4` | **`mTTGTGIN;mTTGTGIN2`** | `RAW_0x10F6A_2D_AXIS_uint16_8x1 [RAW]` |
| `0x10FEA` | `WO90272_SENSORS` | `8x1` (16B) | `True` | `` | **`mTTPINT`** | `Coolant-Temperature Compensation Curve [SH7058-CONSE` |
| `0x10FFA` | `WO90275_ETC_TORQUE_AIRFLOW_IVT` | `8x1` (16B) | `True` | `` | **`mTTPINT`** | `RAW_0x10FFA_2D_IMPL_uint16_8x1 [RAW]` |

## 3. WO90272 — Sensor Conditioning & Linearization Targets (`3` High-Leverage Narrowed Raw/Uncovered Targets)
| `EL19A` EA | Size | `EL13A` | `MR20` | `EL19A` Callers/Queries | Primary Hypothesis (`Direct` / `1TV1B∩V6` / Tight `1TV1B` or `V6`) |
|---|---:|:---:|:---:|---|---|
| `0x0E8B0` | `8x1` (8B) | `True` | `0` | `` | `1TV1B∩V6:mTGNSTST2;mTGOVCLCH;mTGOVL;mTGZAS` |
| `0x0E9BC` | `8x1` (8B) | `True` | `6` | `` | `DIRECT:mTINWFT(EXACT_BYTES_UNIQUE,1.25X-200℃)` |
| `0x0FEE0` | `64x1` (128B) | `True` | `0` | `` | `DIRECT:mQTBL(PEARSON_0.999932,1倍) | V6[2]:mPAMBCOV (Atmospheric pressure unity change table); mQTBL (Inhalation air quanti` |

## 3. WO90273 — Fuel, IPW, O2 & Catalyst Targets (`44` High-Leverage Narrowed Raw/Uncovered Targets)
| `EL19A` EA | Size | `EL13A` | `MR20` | `EL19A` Callers/Queries | Primary Hypothesis (`Direct` / `1TV1B∩V6` / Tight `1TV1B` or `V6`) |
|---|---:|:---:|:---:|---|---|
| `0x0DF4C` | `8x1` (8B) | `UNCHECKED` | `6/6` | `` | `DIRECT:mFCPTN1(EXACT_BYTES_UNIQUE,1-)` |
| `0x0E654` | `4x1` (4B) | `True` | `0` | `` | `1TV1B∩V6:mTDATRETP;mTDRYDUTY | V6[2]:mTDATRETP (Before gear shift, at the time of the torque going down, torque going` |
| `0x0E730` | `16x1` (16B) | `True` | `0` | `` | `V6[2]:mTFCDCK (A cut-in delay (low rotation) for CVT); mTFCRD (Fuel cut retard delay t` |
| `0x0E748` | `8x1` (8B) | `True` | `1` | `` | `1TV1B∩V6:mTFCSOKTP;mTFLFA | V6[2]:mTFCSOKTP (A table for the catalyst protection fuel cut region judgement); mTFLF` |
| `0x0E788` | `16x1` (16B) | `True` | `0` | `` | `V6[2]:mTFCDCK (A cut-in delay (low rotation) for CVT); mTFCRD (Fuel cut retard delay t` |
| `0x0E7B8` | `8x1` (8B) | `True` | `0` | `0x4845C; axis1_address=0x0E27D` | `1TV1B∩V6:mTFCSOKTP;mTFLFA | V6[2]:mTFCSOKTP (A table for the catalyst protection fuel cut region judgement); mTFLF` |
| `0x0E7D8` | `8x1` (8B) | `True` | `4` | `` | `1TV1B∩V6:mTFLTW | V6[1]:mTFLTW (Coolant temperature compensation table)` |
| `0x0E828` | `8x1` (8B) | `True` | `0` | `` | `1TV1B∩V6:mTGNSTST2;mTGOVCLCH;mTGOVL;mTGZAS` |
| `0x0E830` | `8x1` (8B) | `True` | `0` | `` | `1TV1B∩V6:mTGNSTST2;mTGOVCLCH;mTGOVL;mTGZAS` |
| `0x0E838` | `8x1` (8B) | `True` | `0` | `` | `1TV1B∩V6:mTGNSTST2;mTGOVCLCH;mTGOVL;mTGZAS` |
| `0x0E840` | `8x1` (8B) | `False` | `0` | `` | `1TV1B∩V6:mTGNSTST2;mTGOVCLCH;mTGOVL;mTGZAS` |
| `0x0E848` | `8x1` (8B) | `False` | `0` | `` | `1TV1B∩V6:mTGNSTST2;mTGOVCLCH;mTGOVL;mTGZAS` |
| `0x0E850` | `8x1` (8B) | `True` | `0` | `` | `1TV1B∩V6:mTGNSTST2;mTGOVCLCH;mTGOVL;mTGZAS` |
| `0x0E858` | `8x1` (8B) | `False` | `0` | `` | `1TV1B∩V6:mTGNSTST2;mTGOVCLCH;mTGOVL;mTGZAS` |
| `0x0E898` | `8x1` (8B) | `True` | `3` | `` | `1TV1B∩V6:mTGNSTST2;mTGOVCLCH;mTGOVL;mTGZAS` |
| `0x0E8C0` | `8x1` (8B) | `True` | `0` | `0x58414; axis1_address=0x0F53E` | `1TV1B∩V6:mTGNSTST2;mTGOVCLCH;mTGOVL;mTGZAS` |
| `0x0E984` | `8x1` (8B) | `True` | `0` | `` | `V6[1]:mTINJTRT (At the time of the full increase, TITM table)` |
| `0x0E98C` | `8x1` (8B) | `True` | `0` | `` | `V6[1]:mTINJTRT (At the time of the full increase, TITM table)` |
| `0x0E9AC` | `16x1` (16B) | `True` | `0` | `0x56006; axis1_address=0x0F51E` | `1TV1B∩V6:mTIDELAY;mTINLDTE | V6[2]:mTIDELAY (CLOSE control switchover table); mTINLDTE (At the time of the start, C` |
| `0x0EB32` | `16x1` (16B) | `UNCHECKED` | `6/6` | `` | `DIRECT:mTKNL1200(EXACT_BYTES_UNIQUE,1count)` |
| `0x0EB78` | `16x1` (16B) | `True` | `0` | `0x5FBB4; axis1_address=0x1500C` | `1TV1B∩V6:mTKNST` |
| `0x0EBF8` | `8x1` (8B) | `UNCHECKED` | `2/6` | `` | `DIRECT:mTLBLRC(EXACT_BYTES_UNIQUE,1/8ms)` |
| `0x0EC08` | `8x1` (8B) | `True` | `1` | `0xA3D82; axis1_address=0x0F0CE` | `1TV1B∩V6:mTMKAVN;mTMKAVP;mTMKN;mTMKTP;mTNBLRC` |
| `0x0EC30` | `8x1` (8B) | `True` | `1` | `0xA3E56; axis1_address=0x0F0D6` | `1TV1B∩V6:mTMKAVN;mTMKAVP;mTMKN;mTMKTP;mTNBLRC` |
| `0x0ED34` | `8x1` (8B) | `True` | `0` | `` | `1TV1B∩V6:mTMKAVN;mTMKAVP;mTMKN;mTMKTP;mTNBLRC` |
| `0x0ED3C` | `8x1` (8B) | `True` | `0` | `` | `1TV1B∩V6:mTMKAVN;mTMKAVP;mTMKN;mTMKTP;mTNBLRC` |
| `0x0EDE8` | `8x1` (8B) | `False` | `0` | `` | `1TV1B∩V6:mTMKAVN;mTMKAVP;mTMKN;mTMKTP;mTNBLRC` |
| `0x0EF94` | `8x1` (8B) | `True` | `0` | `` | `1TV1B∩V6:mTQFBIMIN;mTQTW;mTRCSOKTP;mTRMDHOS` |
| `0x0EF9C` | `8x1` (8B) | `True` | `0` | `` | `1TV1B∩V6:mTQFBIMIN;mTQTW;mTRCSOKTP;mTRMDHOS` |
| `0x0EFE4` | `8x1` (8B) | `True` | `0` | `` | `1TV1B∩V6:mTQFBIMIN;mTQTW;mTRCSOKTP;mTRMDHOS` |
| `0x0EFEC` | `8x1` (8B) | `True` | `0` | `` | `1TV1B∩V6:mTQFBIMIN;mTQTW;mTRCSOKTP;mTRMDHOS` |
| `0x0EFFC` | `8x1` (8B) | `True` | `0` | `` | `1TV1B∩V6:mTQFBIMIN;mTQTW;mTRCSOKTP;mTRMDHOS` |
| `0x0F004` | `8x1` (8B) | `True` | `0` | `0x41526; axis1_address=0x0F00C` | `1TV1B∩V6:mTQFBIMIN;mTQTW;mTRCSOKTP;mTRMDHOS` |
| `0x0F014` | `8x1` (8B) | `True` | `0` | `0x4846A; axis1_address=0x0E285` | `1TV1B∩V6:mTQFBIMIN;mTQTW;mTRCSOKTP;mTRMDHOS` |
| `0x0F0AA` | `8x1` (8B) | `True` | `0` | `0x588DE; axis1_address=0x0F556` | `1TV1B∩V6:mTSATMP | 1TV1B[1]:mTSATMP(8x1,1/128-)` |

## 3. WO90274 — Spark Advance, Knock & Dwell Targets (`19` High-Leverage Narrowed Raw/Uncovered Targets)
| `EL19A` EA | Size | `EL13A` | `MR20` | `EL19A` Callers/Queries | Primary Hypothesis (`Direct` / `1TV1B∩V6` / Tight `1TV1B` or `V6`) |
|---|---:|:---:|:---:|---|---|
| `0x0E19C` | `3x3` (9B) | `UNCHECKED` | `2/6` | `` | `DIRECT:mMKLMRTH/mMKLMRTR(EXACT_BYTES_MULTI,1deg)` |
| `0x0E1B7` | `3x3` (9B) | `UNCHECKED` | `2/6` | `` | `DIRECT:mMKLMRTH/mMKLMRTR(EXACT_BYTES_MULTI,1deg) | 1TV1B[1]:mMKLMRTR(3x3,1deg)` |
| `0x0E2ED` | `16x1` (16B) | `True` | `4` | `0x5AB5A; axis1_address=0x0DE6E` | `DIRECT:mPIADVAT(PEARSON_0.996019,1/256倍) | 1TV1B[2]:mPIADVAT(16x1,1/256倍); mSPDCT0TM(16x1,10ms)` |
| `0x0E434` | `8x1` (8B) | `True` | `0` | `` | `1TV1B∩V6:mTA5TP | V6[2]:mSSRLID0 (SRLTBL distinction flag 01H-20H); mTA5TP (Intermadiate coolant tempera` |
| `0x0E43C` | `16x1` (16B) | `True` | `0` | `` | `1TV1B∩V6:mTADVC1` |
| `0x0E44C` | `16x1` (16B) | `True` | `0` | `` | `1TV1B∩V6:mTADVC1` |
| `0x0E45C` | `16x1` (16B) | `True` | `0` | `` | `1TV1B∩V6:mTADVC1` |
| `0x0E46C` | `16x1` (16B) | `True` | `0` | `` | `1TV1B∩V6:mTADVC1` |
| `0x0E47C` | `16x1` (16B) | `True` | `0` | `` | `1TV1B∩V6:mTADVC1` |
| `0x0E4CC` | `8x1` (8B) | `True` | `0` | `` | `1TV1B∩V6:mTA5TP | V6[2]:mSSRLID0 (SRLTBL distinction flag 01H-20H); mTA5TP (Intermadiate coolant tempera` |
| `0x0E520` | `8x1` (8B) | `True` | `3` | `0x6137A; axis1_address=0x0E032` | `1TV1B∩V6:mTAVCD1;mTAVCN1;mTAVCNL;mTCNGM;mTDATDPRE;mTDLMFD;mTDVDG` |
| `0x0E580` | `8x1` (8B) | `True` | `0` | `` | `1TV1B∩V6:mTAVCD1;mTAVCN1;mTAVCNL;mTCNGM;mTDATDPRE;mTDLMFD;mTDVDG` |
| `0x0E590` | `8x1` (8B) | `True` | `0` | `` | `1TV1B∩V6:mTAVCD1;mTAVCN1;mTAVCNL;mTCNGM;mTDATDPRE;mTDLMFD;mTDVDG` |
| `0x0E5C0` | `8x1` (8B) | `True` | `0` | `0x6F318; axis1_address=0x0DFB0` | `1TV1B∩V6:mTAVCD1;mTAVCN1;mTAVCNL;mTCNGM;mTDATDPRE;mTDLMFD;mTDVDG` |
| `0x0E5E8` | `8x1` (8B) | `False` | `0` | `` | `1TV1B∩V6:mTAVCD1;mTAVCN1;mTAVCNL;mTCNGM;mTDATDPRE;mTDLMFD;mTDVDG` |
| `0x0E64C` | `8x1` (8B) | `True` | `0` | `` | `1TV1B∩V6:mTAVCD1;mTAVCN1;mTAVCNL;mTCNGM;mTDATDPRE;mTDLMFD;mTDVDG` |
| `0x0E658` | `8x1` (8B) | `False` | `0` | `` | `1TV1B∩V6:mTAVCD1;mTAVCN1;mTAVCNL;mTCNGM;mTDATDPRE;mTDLMFD;mTDVDG` |
| `0x0E668` | `8x1` (8B) | `True` | `0` | `0x5FB80; axis1_address=0x0E03A` | `1TV1B∩V6:mTAVCD1;mTAVCN1;mTAVCNL;mTCNGM;mTDATDPRE;mTDLMFD;mTDVDG` |
| `0x0E6F8` | `8x1` (8B) | `True` | `0` | `` | `1TV1B∩V6:mTAVCD1;mTAVCN1;mTAVCNL;mTCNGM;mTDATDPRE;mTDLMFD;mTDVDG` |

## 3. WO90275 — ETC, Torque, Airflow & IVT Targets (`46` High-Leverage Narrowed Raw/Uncovered Targets)
| `EL19A` EA | Size | `EL13A` | `MR20` | `EL19A` Callers/Queries | Primary Hypothesis (`Direct` / `1TV1B∩V6` / Tight `1TV1B` or `V6`) |
|---|---:|:---:|:---:|---|---|
| `0x0E634` | `8x1` (8B) | `True` | `4` | `` | `1TV1B∩V6:mTAVCD1;mTAVCN1;mTAVCNL;mTCNGM;mTDATDPRE;mTDLMFD;mTDVDG` |
| `0x0E9C4` | `8x1` (8B) | `True` | `2` | `0x40F96; axis1_address=0x0E8DC` | `DIRECT:mTISCPAMB(EXACT_BYTES_UNIQUE,100/128%)` |
| `0x0E9DC` | `8x1` (8B) | `True` | `0` | `` | `1TV1B[4]:mTISCSS(8x1,2L/min); mTISCSSST(8x1,2L/min); mTISCST(8x1,2L/min); mTISCSTST(8x1,2` |
| `0x0E9E4` | `8x1` (8B) | `True` | `0` | `` | `1TV1B[4]:mTISCSS(8x1,2L/min); mTISCSSST(8x1,2L/min); mTISCST(8x1,2L/min); mTISCSTST(8x1,2` |
| `0x0E9EC` | `8x1` (8B) | `True` | `6` | `` | `DIRECT:mTISCTA(EXACT_BYTES_UNIQUE,100/128%)` |
| `0x0EFDC` | `8x1` (8B) | `True` | `5` | `` | `1TV1B∩V6:mTQFBIMIN;mTQTW;mTRCSOKTP;mTRMDHOS` |
| `0x0F2C2` | `8x1` (8B) | `True` | `0` | `` | `1TV1B[3]:mTTPFUELL(8x1,0.07808MPa); mTTRQPF(8x1,1/64-); mTTRSLP(8x1,2L/min) | V6[1]:mTTQGBPWM (Calibration for the Gain used to format the correction applied in the` |
| `0x0F326` | `8x1` (8B) | `False` | `0` | `0x40B88; axis1_address=0x0E2C1` | `1TV1B[3]:mTTPFUELL(8x1,0.07808MPa); mTTRQPF(8x1,1/64-); mTTRSLP(8x1,2L/min) | V6[1]:mTTQGBPWM (Calibration for the Gain used to format the correction applied in the` |
| `0x0F3A6` | `16x1` (16B) | `True` | `0` | `` | `1TV1B∩V6:mTTWISC | 1TV1B[2]:mTTVOFI(16x1,5mV); mTTWISC(16x1,100/128%) | V6[1]:mTTWISC (Coolant temperature compensation table)` |
| `0x0F3EE` | `16x1` (16B) | `True` | `0` | `` | `1TV1B∩V6:mTTWISC | 1TV1B[2]:mTTVOFI(16x1,5mV); mTTWISC(16x1,100/128%) | V6[1]:mTTWISC (Coolant temperature compensation table)` |
| `0x100BE` | `16x1` (32B) | `True` | `0` | `` | `1TV1B∩V6:mTAISMX | 1TV1B[3]:mTAISMX(16x1,0.0008cm**2); mTAISNH(16x1,0.0008cm**2); mTAPSCV1(16x1,0.11deg)` |
| `0x100DE` | `16x1` (32B) | `True` | `0` | `` | `1TV1B∩V6:mTAISMX | 1TV1B[3]:mTAISMX(16x1,0.0008cm**2); mTAISNH(16x1,0.0008cm**2); mTAPSCV1(16x1,0.11deg)` |
| `0x10146` | `8x1` (16B) | `False` | `0` | `` | `1TV1B[4]:mTAFSO2H(8x1,1/16384-); mTANHTI(8x1,1.6μs); mTAPOAC(8x1,0.11deg); mTAVEMH(8x1,1d` |
| `0x10186` | `16x1` (32B) | `True` | `0` | `` | `1TV1B∩V6:mTAISMX | 1TV1B[3]:mTAISMX(16x1,0.0008cm**2); mTAISNH(16x1,0.0008cm**2); mTAPSCV1(16x1,0.11deg)` |
| `0x10206` | `16x1` (32B) | `False` | `0` | `0x6F778; axis1_address=0x109B4` | `DIRECT:mTBASPDL1/mTSNWPDL1(EXACT_BYTES_MULTI,0.125%)` |
| `0x10266` | `16x1` (32B) | `True` | `0` | `` | `1TV1B[1]:mTBASREV(16x1,100/32768%)` |
| `0x104EC` | `8x1` (16B) | `True` | `6` | `0x703EE; axis1_address=0x0F932` | `DIRECT:mTENBRTH(EXACT_BYTES_MULTI,0.125%)` |
| `0x10954` | `16x1` (32B) | `True` | `4` | `0x6FC18; axis1_address=0x0F912` | `DIRECT:mTMAXPTQ(EXACT_BYTES_UNIQUE,0.1Nm)` |
| `0x10A34` | `16x1` (32B) | `True` | `0` | `0x6F674; axis1_address=0x109B4` | `1TV1B∩V6:mTQH0H` |
| `0x10A84` | `16x1` (32B) | `True` | `4` | `` | `DIRECT:mTQH0H(PEARSON_0.999939,1/65536-) | 1TV1B∩V6:mTQH0H` |
| `0x10AA4` | `16x1` (32B) | `UNCHECKED` | `4/6` | `` | `DIRECT:mTQH0L(EXACT_BYTES_UNIQUE,1/65536-)` |
| `0x10AC4` | `16x1` (32B) | `True` | `0` | `` | `1TV1B[4]:mTQH0LMT(16x1,100/256/256%); mTQHOS(16x1,1/128-); mTQHOS2(16x1,1/128-); mTQZIKI(` |
| `0x10AE4` | `8x1` (16B) | `True` | `0` | `` | `1TV1B∩V6:mTQH0VSP;mTQO2S;mTQO2S2` |
| `0x10AF4` | `16x1` (32B) | `True` | `0` | `0x8E112; axis1_address=0x0FC10` | `1TV1B∩V6:mTQHOS;mTQHOS2;mTQZIKI | 1TV1B[4]:mTQH0LMT(16x1,100/256/256%); mTQHOS(16x1,1/128-); mTQHOS2(16x1,1/128-); mTQZIKI(` |
| `0x10B14` | `16x1` (32B) | `True` | `0` | `0x8E17C; axis1_address=0x0FC10` | `1TV1B∩V6:mTQHOS;mTQHOS2;mTQZIKI | 1TV1B[4]:mTQH0LMT(16x1,100/256/256%); mTQHOS(16x1,1/128-); mTQHOS2(16x1,1/128-); mTQZIKI(` |
| `0x10B34` | `8x1` (16B) | `True` | `0` | `0x8CC28; axis1_address=0x0FC30` | `1TV1B∩V6:mTQH0VSP;mTQO2S;mTQO2S2` |
| `0x10B44` | `8x1` (16B) | `True` | `0` | `0x8CC5C; axis1_address=0x0FC30` | `1TV1B∩V6:mTQH0VSP;mTQO2S;mTQO2S2` |
| `0x10B64` | `16x1` (32B) | `True` | `0` | `` | `1TV1B∩V6:mTQHOS;mTQHOS2;mTQZIKI | 1TV1B[4]:mTQH0LMT(16x1,100/256/256%); mTQHOS(16x1,1/128-); mTQHOS2(16x1,1/128-); mTQZIKI(` |
| `0x10BA4` | `5x1` (10B) | `UNCHECKED` | `1/6` | `` | `DIRECT:mTRATIO(EXACT_BYTES_MULTI,1/1024-)` |
| `0x10BAE` | `8x1` (16B) | `False` | `0` | `` | `DIRECT:mTRATIOAT(EXACT_BYTES_UNIQUE,25/262144倍)` |
| `0x10CC2` | `16x1` (32B) | `False` | `0` | `0x6F6FE; axis1_address=0x109B4` | `DIRECT:mTBASPDL1/mTSNWPDL1(EXACT_BYTES_MULTI,0.125%) | V6[2]:mTRTFDMAX (Max force table for force => powertrain setpoint conversion); mTRTFDM` |
| `0x10E8A` | `8x1` (16B) | `True` | `0` | `0x4E0C4; axis1_address=0x0FAA2` | `1TV1B∩V6:mTTEFRIC` |
| `0x10EAA` | `16x1` (32B) | `True` | `6` | `0x7007C; axis1_address=0x105DC` | `DIRECT:mTTFDMAX(EXACT_BYTES_MULTI,1N)` |
| `0x10ECA` | `16x1` (32B) | `True` | `6` | `0x7006C; axis1_address=0x105DC` | `DIRECT:mTTFDMIN(EXACT_BYTES_MULTI,1N)` |
| `0x10F6A` | `8x1` (16B) | `True` | `0` | `0x591E4; axis1_address=0x112EA` | `1TV1B∩V6:mTTGTGIN;mTTGTGIN2` |

## 4. `0x08200–0x097FF` Scalar & Flag Linker Architecture (`1TV1B` Reference)
- Hitachi packs 1-byte scalars/flags ahead of the 2D/1D table rails (`1TV1B` `0x08200..0x09800`) in alphabetical module-prefix order.
- **Densest `1TV1B` scalar/flag module prefixes in `0x08200..0x097FF`:** `mfBP` (98), `mVTC` (78), `mVSP` (47), `mAFS` (42), `mADV` (39), `mVSC` (38), `mISC` (31), `mGAK` (30), `mSLV` (29), `mINJ` (28), `mRFT` (26), `mTAN` (25).
- **Actionable rule for ChatGPT (`WO90271–WO90275`):** Use `EL19A_JOINT_1TV1B_V6_RAIL_BRACKETS_V1.tsv` sorted by `el19a_ea` (remembering Hitachi emits `1TV1B` candidates in alphabetical `m*` order within every `[L..R]` bracket!) and verify each candidate directly at the listed `el19a_call_pcs` / `el19a_queries` in SH-2.
