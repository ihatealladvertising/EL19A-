# WO90331 — 0x0F38E / 0x0F092 against M4R temperature and air-load hypotheses

**Date:** 2026-12-18  
**Work order:** WO90331 — BOUNDED COMPLETE (RECORD_ONLY)  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH705822N / SH7058, big-endian, 1 MiB  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549` (`out/wo90063/el19a.lst`)

**Result in one line:** the M4R `ip_tia_mes` / `ip_tco_mes` labels and the M4R-712 `Ctp_eal_l_ti_i_cor_lpg` label are shape-only donor leads. Target input domain, reader structure and axis differ. No EL19A name, unit or axis is promoted.

## 1. Inputs used

| Role | Path | SHA-256 / anchor |
|---|---|---|
| Target ROM | `VERSA f501.bin` | `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` |
| Target listing | `out/wo90063/el19a.lst` | `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549` |
| M4R-746 A2L | `EVIDENCE/renault new/m4r/RD9A0200_INV.A2L` | `bc75cb58146b52508ddad08726b5007975713df193877a338553af391ce3833d` |
| M4R-746 HEX | `EVIDENCE/renault new/m4r/D9A0201653_DOSMOT.hex` | `b6b4b7964e655a3ec9267e4a0eceb0da1c657cfddc0d8c9ba0451e5d1ad8a9b5` |
| M4R-712 A2L | `EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L` | `46d3b72236c23df8b49da74d399d0c75e52abb7f9c4ae57e66d4073262dedb8c` |
| M4R-712 HEX | `EVIDENCE/renault new/m4r/m4r_2/D96C002553_B_ED_2.hex` | `fcdf6500274f610e11f67671118f51d82fb319cff7c9f02e1bcefdf211cf32d9` |

Reused target evidence: `EVIDENCE/EL19A_WO90228_VECTOR_TRACE_V4_0F38E.md` and `.tsv`. No target disassembly was repeated beyond spot-checks of the cited PCs and bytes.

Blue-sky generated sidecars named in the WO (`EL19A_research.exploratory.xml`, `EL19A_research.exploratory.hypotheses.json`) are **not present in the repository**. The reported similarity values are therefore treated as navigation anchors only, quoted from the WO text. Correlations below were independently recomputed from the pinned target ROM and the pinned M4R HEX files.

M4R is an engine-family semantic reference only. Every donor row has `is_target_proof=false` and `semantic_equivalence_asserted=false`.

## 2. Target contract (reused from WO90228)

### 2.1 First lookup — `0x0F38E`

- Extent: `0x0F38E–0x0F39D`, 16 × UBYTE. Bytes: `7D 7C 76 6E 66 60 5A 53 4D 46 40 3A 33 2D 26 20`.
- Reader: `sub_599AE` (annotated `calculate_and_update_1C01`, body block `0x599F0`); table base R4 loaded at `0x59A36`, helper `sub_22E10` called at `0x59A3A`.
- Query source and transform: `UBYTE[FFFF1CD1]` (`0x59A08`) minus `UBYTE[FFFF1CE2]` (`0x59A0C`), sign-extended at `0x59A10`, negative value floored to 0 at `0x59A12–0x59A16`, then multiplied by 4 (`shll2` at `0x59A22`) and saturated to `0xFF` at `0x59A26–0x59A2E`.
- Query width / axis: 8-bit unsigned query in `0x00..0xEF` (helper gate `sub_22E10` at `0x22E10`: `extu.b r5`, `cmp/hs 0xF0` → return 0 remainder, else `loc_2350C`).
- Helper structure: `loc_2350C` shifts the query right 4 times to form a table index and keeps the low nibble as fraction, then reads two adjacent bytes. This is an **implicit uniform 16-point byte axis** (step 16) with interpolation through `sub_231C8`. No physical unit is proven for the axis.
- Result / first consumer: return stored at `FFFF1C0D` (`0x59A44`, offset `0x27D`). Then multiplied by `UBYTE[FFFF19BF]`, scaled by `sub_223FC` (six arithmetic right shifts), clamped to `0x80`, stored at `FFFF1C1D` (`0x59A66`), and used to build the second lookup query.

### 2.2 Second lookup — `0x0F092`

- Extent: `0x0F092–0x0F0A1`, 16 × UBYTE. Bytes: `00 08 0C 0F 14 19 1E 23 28 2D 32 37 3C 41 46 4B`.
- Reader: same function `sub_599AE`; table base R4 loaded at `0x59A80`, helper `sub_22E10` called at `0x59A82`.
- Query: after the first result is multiplied by `UBYTE[FFFF19BF]`, right-shifted and clamped at `0x80`, the code computes `min(2 * (0x80 - clamp), 0xFF)` at `0x59A68–0x59A7E` and passes it to `sub_22E10`.
- Result: stored at `FFFF1C1E` (`0x59A8E`, offset `0x28E`). It then updates state bits `FFFF1E06.bit1` (`0x59ABC–0x59AC0`) and `FFFF1D81.bit0` (`0x59B18–0x59B44`), as recorded in WO90228.

## 3. M4R declarations verified

### 3.1 `ip_tia_mes` and `ip_tco_mes`

| Field | M4R-746 (RD9A0200_INV.A2L) | M4R-712 (RD96C000_INV.A2L) |
|---|---|---|
| `ip_tia_mes` | `CHARACTERISTIC`, CURVE, 16 × UBYTE, `0xA0024588`, `_REC_A1CUR_20_u1_u2`, COMPU `_CNV_A_R_LINEAR_____41_CM` (°C, `COEFFS 0 1.333333333333333 64. 0 0 1`), limits −48..142.5, `AXIS_DESCR` COM_AXIS `vp_tia[0]` 16 pts 0..4.99984741210938, `AXIS_PTS_REF ldpm_vp_tia_1_airt` (UWORD axis, `_CNV_A_R_LINEAR_____14_CM`, `0xA0023838`, `_REC_A2AXS_20_u2`) | same curve geometry; at `0xA002D10C`, COMPU `_CNV_A_R_LINEAR_____42_CM` (°C, same coefficients), axis `ldpm_vp_tia_1_airt` at `0xA002C33C`, axis COMPU `_CNV_A_R_LINEAR_____16_CM`; `_CNV_A_R_LINEAR_____42_CM` in this A2L carries the °C coefficients |
| `ip_tco_mes` | CURVE 16 × UBYTE `0xA0024578`, `_REC_A1CUR_20_u1_u2`, COMPU `_CNV_A_R_LINEAR_____41_CM`, axis `ldp_vp_tco_ip_tco_mes` at `0xA0023804` (`_CNV_A_R_LINEAR_____14_CM`, 0..4.99984741210938) | CURVE 16 × UBYTE `0xA002D0DC`, `_REC_A1CUR_20_u1_u2`, COMPU `_CNV_A_R_LINEAR_____42_CM`, axis `ldp_vp_tco_ip_tco_mes` at `0xA002C2FC` (`_CNV_A_R_LINEAR_____16_CM`, 0..4.99984741210938) |
| Function relation | `BiAsiIat` DEF_CHARACTERISTIC lists `ldpm_vp_tia_1_airt`, `ip_tia_mes`; OUT_MEASUREMENT includes `tia_mes[0]`, `vp_tia[0]`. `BiCliCoi` DEF_CHARACTERISTIC lists `ldp_vp_tco_ip_tco_mes`, `ip_tco_mes`; OUT_MEASUREMENT includes cooling-temperature signals | identical function membership in `BiAsiIat` and `BiCliCoi` |

Declarations state intake-air and coolant temperature sensor voltage linearization. The conversion-method names carry different numbers in the two A2Ls but the declared °C coefficients in the respective files are the same values.

Stored donor payloads read from the pinned HEX files:

- `ip_tia_mes`: `FE FA FA E6 CE B9 A4 90 7C 68 56 36 26 18 0B 00` (both variants; SHA-256 `633f2250ba5c70aaae1c3afcb4ef9345f9bf4f6dd0276391d7b2bdba6e563f79`).
- `ip_tco_mes` M4R-746: `FE F8 F3 E0 CC BA A6 93 7C 5F 48 37 26 16 0B 00`.
- `ip_tco_mes` M4R-712: `FE E2 D4 C3 B1 9F 8C 75 65 52 43 36 2A 1C 0F 00`.

Explicit UWORD axes decoded little-endian from the HEX files (after the 2-byte count `16`):

- `ldpm_vp_tia_1_airt` (same bytes in both): `401, 422, 422, 591, 908, 1373, 2070, 3168, 4815, 7202, 10116, 15502, 17762, 19240, 20254, 20824`.
- `ldp_vp_tco_ip_tco_mes` M4R-746: starts `1440, 1600, 1696, ... 32064`; M4R-712: starts `1312, 2176, 2816, ... 32128`.

### 3.2 `Ctp_eal_l_ti_i_cor_lpg`

| Field | M4R-746 | M4R-712 |
|---|---|---|
| Symbol | `NOT_FOUND` exact; near symbols `Ctp_eal_l_ti_i_cor` at `0xA0029248` and `Ctp_eal_l_ti_i_cor_lean` exist | `CHARACTERISTIC Ctp_eal_l_ti_i_cor_lpg` at `0xA00271C0`, CURVE 16 × UBYTE, `_REC_A1CUR_20_u1_u2`, COMPU `_CNV_A_R_LINEAR_____43_CM` ("-", `COEFFS 0 128. 0. 0 0 1`), limits 0..1.9921875, text "Corrective factor depending on engine air load for integral term. For exotic fuel" |
| Axis / input | same family: `AXIS_DESCR` COM_AXIS `Vxx_eal`, `AXIS_PTS_REF Ctb_eal`, 16 pts 0..3.99993896484375, `_CNV_A_R_LINEAR_____53_CM` | `Vxx_eal`, `AXIS_PTS_REF Ctb_eal` at `0xA002A6FC`, 16 UWORD, `_CNV_A_R_LINEAR_____53_CM`, range 0..3.99993896484375, ASCII "16 breakpoint table for Engine air load" |
| Function relation | `CbRicCtl_Ricclxx` lists `Ctp_eal_l_ti_i_cor` / `_lean` | `FUNCTION CbRicCtl_Ricclxx` DEF_CHARACTERISTIC includes `Ctp_eal_l_ti_i_cor_lpg` |
| Stored payload | not read (symbol not declared) | `1E 1E 24 2A 30 34 39 3F 47 4D 52 56 59 5B 5D 5F` |
| Stored axis `Ctb_eal` | — | `1024, 2048, 3072, ..., 16384` (16 UWORD) |

## 4. Comparison and adjudication

### 4.1 `0x0F38E` vs `ip_tia_mes` / `ip_tco_mes`

- Shape: both donor curves are 16-point descending UBYTE vectors, like the target. Pearson recomputed from raw bytes: target vs `ip_tia_mes` `0.99642` (both variants); target vs `ip_tco_mes` `0.995948` (M4R-746) and `0.995456` (M4R-712). These values are similar to the WO anchor values, but they are shape-only.
- Payload: no exact match. Target bytes differ from all donor payloads. Both M4R variants carry the same `ip_tia_mes` payload, so they are not independent votes.
- Axis and query domain: the target lookup uses an implicit uniform byte axis (query in `0x00..0xEF`, index `query>>4`) built from an anonymous state-byte difference multiplied by four. Both donor curves declare a COM_AXIS with an explicit 16-point UWORD voltage axis and a °C output conversion tied to a voltage measurement. There is no target evidence that `FFFF1CD1` / `FFFF1CE2` are voltages or that the target table maps voltage to temperature.
- Disposition: **WEAKENED** as a sensor-linearization hypothesis; retained only as a shape lead. The `difference × 4` query could mathematically be any internal variable; the target trace does not identify it as an ADC/sensor-linearization input. Physical identity of the source bytes and of the downstream state flags stays unresolved.

### 4.2 `0x0F092` vs `Ctp_eal_l_ti_i_cor_lpg`

- Shape: target table rises `00,08,0C,...,4B`; M4R-712 vector rises `1E,1E,24,...,5F`. Pearson recomputed `0.988082` (WO anchor ~0.988122). Shape-only.
- Payload / symbol: exact symbol exists only in M4R-712; absent from M4R-746 (where only near names `Ctp_eal_l_ti_i_cor` / `_lean` exist). No exact payload match to target.
- Axis and input: M4R-712 curve is indexed by explicit `Ctb_eal` engine-air-load UWORD breakpoints, unitless corrective factor for an integral term. Target `0x0F092` is queried by `min(2*(0x80 - first_result_clamped), 0xFF)`, a value derived from the first lookup's result and scaling byte `FFFF19BF`; the target axis is implicit uniform byte grid. There is no proven target engine-air-load quantity on this path.
- Disposition: **UNRESOLVED / WEAKENED** for M4R-712 (shape lead only, input domain incompatible); **REJECTED AS EXACT SYMBOL** for M4R-746 (symbol absent).

### 4.3 Competing hypotheses summary

| Hypothesis | Disposition | Reason |
|---|---|---|
| `0x0F38E` = M4R `ip_tia_mes` | WEAKENED (shape lead only) | descending 16×UBYTE shape; explicit voltage axis and °C conversion have no target proof; input is anonymous byte difference ×4 |
| `0x0F38E` = M4R `ip_tco_mes` | WEAKENED (shape lead only) | same; M4R-712 and M4R-746 payloads differ and are related variants |
| `0x0F38E` query is an ADC/sensor-linearization input | NOT SUPPORTED | query is `min(4*max(U8[FFFF1CD1]−U8[FFFF1CE2],0),0xFF)`; source bytes have no established sensor identity |
| `0x0F092` = M4R-712 `Ctp_eal_l_ti_i_cor_lpg` | UNRESOLVED / WEAKENED | rising 16×UBYTE shape only; donor axis is explicit engine-air-load `Ctb_eal`; target query is derived from first lookup result |
| `0x0F092` = M4R-746 `Ctp_eal_l_ti_i_cor_lpg` | REJECTED AS EXACT SYMBOL | exact symbol not declared in RD9A0200_INV.A2L |
| Physical meaning of EL19A source bytes and downstream flags | UNRESOLVED | outside the bounded A2L comparison; no target reader/consumer proof |

## 5. Bounded limits

- The blue-sky sidecar files named in the WO were not available in the repository; only the WO anchor values were available.
- The target trace (WO90228) ends at status/state boundaries; it does not establish the physical identity of `FFFF1CD1`, `FFFF1CE2`, `FFFF19BF`, `FFFF1E06` or `FFFF1D81`.
- No target XML, calibration object, unit or scale was changed or promoted.
- Donor A2L declarations are reported as declared; no donor implementation is transferred to EL19A.

## 6. Outputs

- `EVIDENCE/EL19A_BLUE_SKY_WO90331_0F38E_0F092_CROSSWALK_V1.md` (this file)
- `EVIDENCE/EL19A_BLUE_SKY_WO90331_0F38E_0F092_CROSSWALK_V1.tsv`
