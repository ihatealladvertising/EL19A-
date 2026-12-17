# WO90334 — 0x0EB40 target callsite and M4R sensor-linearization adjudication

**Disposition:** BOUNDED COMPLETE — RECORD_ONLY. The sensor-linearization family is a strong cross-architecture lead; exact EL19A sensor identity is not established.  
**Target ROM:** VERSA f501.bin / FID 8CMCKRN5 / SH705822N / SH7058 / big-endian / 1 MiB / SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Target listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst` / SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. EL19A callsite reconciliation

The pinned stage-16 listing contains one code reference to pointer literal `off_4FB70` and one `0x0EB40` reader call:

| Item | Verified target evidence |
|---|---|
| Table | `0x0EB40–0x0EB4F`, 16 bytes, 16×1 UBYTE |
| Bytes | `FF FF FF D2 B6 9C 8C 88 87 83 71 57 3D 1A 1A 00` |
| Payload SHA-256 | `d0e204062418270ab0bd374cdf9c16561530e76dd221c529737d86a27eed6174` |
| Data pointer | `0x4F908`: `mov.l off_4FB70,r4`; literal at `0x4FB70` contains `00 00 EB 40` |
| Reader call | `0x4F90C`: `jsr @r14` → `sub_22E10` |
| Routine context | Call is in the prologue/body beginning at `loc_4F8AC`; older query register calls the owner `sub_4F6DE`. Keep the function-ownership label discrepancy visible; there is no second 0xEB40 call. |
| Query source | `0x4F8F0`: `mov.w @(0x24,r13),r6`; at that point `r13=FFFF84D4`, so source is `UWORD[FFFF84F8]` |
| Transform | `r6=UWORD[FFFF84F8]`; form `2*r6`; compare against `0xFF`; retain `0xFF` if doubled value exceeds 255, otherwise copy doubled value to `r5`; delay-slot `extu.b r5,r5` at `0x4F90E`. Effective query is `R5=min(2×UWORD[FFFF84F8],255)`, an 8-bit query, not a direct UWORD query. |
| Axis/helper | `sub_22E10` 16-point fixed UBYTE grid `0,16,...,240`; query is UBYTE and values at/above `0xF0` select the last point. No physical axis units or explicit target axis points are declared. |
| First result use | Helper returns the selected byte in `r0`; `0x4F910` copies it to `r6`; `0x4F918` stores it at `FFFF1054+0x2B4 = FFFF1308`. The value then participates in the routine's correction/arbitration arithmetic: a signed delta is written at `FFFF1309` and added to the lookup result at `0x4F95C), followed by comparison/clamping against `U8[FFFF88A3]`. |
| Semantic sink | `FFFF1308/FFFF1309` remain untyped RAM fields in the listing; no named target measurement, physical unit, or final actuator endpoint is established here. |

**Resolution of the reported UWORD call:** WO90228's statement that a UWORD `FFFF84F8` directly indexes `0x0EB40` is a register-width/report misdescription. `FFFF84F8` is indeed read as UWORD, but it is transformed into a saturated UBYTE before the only `0x0EB40` call. The stage-16 listing has one `off_4FB70` use, one `0x0EB40` pointer load, and one `0x4F90C` call. No distinct UWORD-query callsite to `0x0EB40` was found.

## 2. M4R A2L and paired-image sensor curves

The pinned M4R definitions establish a concrete input/output pattern: a 16-point UBYTE curve is indexed by a 16-point UWORD voltage axis; the curve output is declared in degrees Celsius. This is useful comparative architecture evidence, not an EL19A address or code transfer.

### M4R-712 (RD96)

- A2L: `EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L`; SHA-256 `46d3b72236c23df8b49da74d399d0c75e52abb7f9c4ae57e66d4073262dedb8c`.
- Paired calibration: `D96C002553_B_ED_BMS.s19`; corpus/source image SHA-256 `112c4c296319eaed4feaf98ba242f04dd460b90819ee9bbf4fc4faaf0fe93e7d`.
- `ip_tia_mes` at `0xA002D10C`: `CURVE`, `_REC_A1CUR_20_u1_u2`, 16 UBYTE values `FE FA FA E6 CE B9 A4 90 7C 68 56 36 26 18 0B 00`; payload SHA-256 `633f2250ba5c70aaae1c3afcb4ef9345f9bf4f6dd0276391d7b2bdba6e563f79`. It references axis `ldpm_vp_tia_1_airt` at `0xA002C33C), with input measurement `vp_tia[0]`, 16-point UWORD axis `_REC_A2AXS_20_u2), axis COMPU_METHOD `_CNV_A_R_LINEAR_____16_CM` (unit V; declared range 0–4.999847 V). Output COMPU_METHOD `_CNV_A_R_LINEAR_____42_CM` (unit °C; declared coefficients `0 1.333333333333333 64. 0 0 1`). Function `BiAsiIat` declares the curve and exposes `tia_mes[0]`, `vp_tia[0]), `Vxx_raw_sens_mat`, and `Vxx_sens_mat_v` among its OUT_MEASUREMENT list.
- `ip_tco_mes` at `0xA002D0DC`: `CURVE`, same record layout, 16 UBYTE values `FE E2 D4 C3 B1 9F 8C 75 65 52 43 36 2A 1C 0F 00`; payload SHA-256 `adcbcbf0e315a5fdba35ec897b7cab7c60fb36f3d1eadd7ff8a2da0bfb25eb43`. It references `ldp_vp_tco_ip_tco_mes` at `0xA002C2FC), input measurement `vp_tco[0]`, 16-point UWORD voltage axis with the same declared 0–4.999847 V range. Output COMPU_METHOD is also `_CNV_A_R_LINEAR_____42_CM`, unit °C, with declared output limits −48 to 142.5. Function `BiCliCoi` declares the curve and exposes `Vxx_raw_sens_tco`, `Vxx_sens_tco_v), `Vxx_sfty_sens_tco_v), and `lv_err_tco`.

### M4R-746 (RD9A)

- A2L: `EVIDENCE/renault new/m4r/RD9A0200_INV.A2L`; SHA-256 `bc75cb58146b52508ddad08726b5007975713df193877a338553af391ce3833d`.
- Paired calibration: `D9A0201653_DOSMOT.S19`; corpus/source image SHA-256 `2283cc8efc3d290fdf85eca0f1b2c05ec7d5cd41cb5c4fe8bfc305f59a24fa22`.
- `ip_tia_mes` at `0xA0024588): same 16-byte payload and payload SHA-256 as M4R-712; axis `ldpm_vp_tia_1_airt` at `0xA0023838), input `vp_tia[0]`, UWORD voltage axis. Output COMPU_METHOD `_CNV_A_R_LINEAR_____41_CM` (unit °C; same declared coefficients); axis method `_CNV_A_R_LINEAR_____14_CM` (unit V; same declared coefficients/range). Function `BiAsiIat`.
- `ip_tco_mes` at `0xA0024578): 16 UBYTE values `FE F8 F3 E0 CC BA A6 93 7C 5F 48 37 26 16 0B 00`; payload SHA-256 `ba6763251f2475c5e6978587ac5541199f8fab892dfd103c5708b3de75537a21`. Axis `ldp_vp_tco_ip_tco_mes` at `0xA0023804), input `vp_tco[0]`; function `BiCliCoi`; output method `_CNV_A_R_LINEAR_____41_CM` (unit °C), axis method `_CNV_A_R_LINEAR_____14_CM` (unit V).
- The A2Ls use no COMPU_TAB for these four curves. Their record layout is `_REC_A1CUR_20_u1_u2`; the referenced axis record layout is `_REC_A2AXS_20_u2`.

The M4R-712 and M4R-746 IAT payloads are identical; their ECT payloads differ. These versions are related variants, not independent engine-family votes.

## 3. Shape comparisons and competing explanations

Target bytes are `FF FF FF D2 B6 9C 8C 88 87 83 71 57 3D 1A 1A 00`. The exploratory Blue-sky shape-only matcher records:
- M4R `ip_tia_mes`: Pearson field `0.978288` for both RD96 and RD9A (same donor payload).
- M4R-712 `ip_tco_mes`: `0.974871`.
- M4R-746 `ip_tco_mes`: `0.972187`.
- Secondary M4R `Ctp_sfty_sens_tco` coolant-sensor safety curves: `0.971638` (RD96) and `0.971570` (RD9A). These are different safety curves, with `NO_INPUT_QUANTITY` on the characteristic axis descriptor and `Ctb_sfty_sens_tco_v` as `AXIS_PTS_REF); they are only a secondary shape-family lead, not an input-voltage linearization identification.

An independent ordinary Pearson calculation over the literal 16-byte sequences extracted from the pinned S19 records gives `0.978709` (IAT), `0.975270` (RD96 ECT), and `0.972646` (RD9A ECT). Those values differ slightly from the stored Blue-sky matcher scores; the matcher's exact normalization/scoring step was not resolved in this WO. The ranking and high shape similarity are consistent, but preserve the score-method discrepancy for the Blue-sky tool audit.

A separate SH705x exemplar lead remains in the exploratory JSON: V4Y713 `mTDSHPTD` — “QDSPT basic value table (Drive)”, selected by an LCS/function-role match across one exemplar slot (function similarity 0.923077, domain similarity 0.5, score 0.817308; declared scaling units L/min, expression `x*2`, axes empty). It is not an exact target symbol match and does not supply a comparable voltage axis. Retain this as a weaker competing exemplar hypothesis, not as an identity.

**Adjudication:** `0x0EB40` is **SUPPORTED AS A SENSOR/TEMPERATURE-LINEARIZATION FAMILY LEAD** by multiple M4R shape matches and the transformed raw input domain. The stronger IAT score does not distinguish IAT from ECT: both M4R sensor curves are highly correlated and the safety curve is another nearby alternative. Exact sensor channel, physical units, output meaning and final target consumer remain **UNRESOLVED**. The existing V4Y `mTDSHPTD` SH705x exemplar lead remains a conflicting, weaker candidate.

## 4. Target residency and export status

The target ROM contains the 16-byte region `0x0EB40–0x0EB4F` with the payload hash above, and the target code loads that address and calls the reader. The exploratory hypothesis object identifies this candidate as `verified_in_bounds`, `eligible_raw_or_provisional`, and `xml_status=emitted_raw_only`; `xml_semantics_promoted=false`. The older strict 291-export query-register row retains `DEFERRED_SOURCE_ONLY_NOT_TARGET_EXPORT`. Reconcile these as follows: it is a real target-resident, code-referenced calibration candidate and is present in the exploratory raw-only path, but strict production/tuning XML membership is not established or authorized.

## 5. Boundaries, disposition and next investigation

- Direct producer traced: `UWORD[FFFF84F8]` → ×2 → saturation at 255 → UBYTE `R5`. The upstream physical sensor or ADC producer of `FFFF84F8` is not established.
- First consumer traced: result `R0` → `R6` → byte state `FFFF1308`; then it participates in a signed correction/arbitration path with state at `FFFF1309`. The named target measurement and subsequent semantic reader are not established.
- Target's fixed raw grid `0,16,...,240` differs structurally from M4R's explicit 16-point UWORD voltage axes. Similar curve geometry does not prove the same input scaling or output units.
- M4R A2L function-group relationships are declarations; no M4R instruction-level routine, ADC channel, sensor driver or executable consumer was traced here.
- No ROM, LST, A2L, ULP, S19 or tuning/production XML was changed. No target name, units, scaling or axis was promoted.

**Reusable next step:** trace the upstream writer/acquisition source of `FFFF84F8` and the first downstream reader of `FFFF1308/FFFF1309` to distinguish IAT, ECT, or another temperature/voltage-related state.

## Source anchors

- Target listing: Library file `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, exact stage-16 source used for the callsite trace.
- Target register: `EVIDENCE/EL19A_AXIS_COMPLETION/curve_reader_query_register_v1.tsv`; access path `EVIDENCE/EL19A_CALIBRATION_COVERAGE/access_path_register_v1.tsv`; `FINDINGS/records/FND-000035.md`.
- Earlier cross-reference report: `EVIDENCE/EL19A_WO90228_0F33E_ECT_QUERY_AND_STATE_SINK_FOLLOWTHROUGH_V1.md` (its UWORD wording is corrected above).
- M4R A2Ls and images: pinned RD96/RD9A artifacts and the existing `EVIDENCE/EMS3110_M4R_FUNCTION_SIGNAL_MAP_V1.tsv`.
- Blue-sky exploratory source: `EL19A_research.exploratory.hypotheses.json` (raw-only output; no target semantics promoted).
